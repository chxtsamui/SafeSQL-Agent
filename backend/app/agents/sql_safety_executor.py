from uuid import uuid4

from app.cost.cost_tracker import CostTracker
from app.db.mysql import execute_select, execute_write, format_schema_text, get_schema_snapshot
from app.mcp_clients.audit_skill_client import AuditSkillMCPClient
from app.mcp_clients.database_client import DatabaseMCPClient
from app.security.sql_guard import check_forbidden_keywords, check_select_only, classify_risk
from app.services import audit_skill_service
from app.skills.registry import get_skill


FALLBACK_SCHEMA = {
    "users": ["id", "username", "full_name", "channel_id", "is_paid", "created_at"],
    "orders": ["id", "order_no", "user_id", "product_id", "channel_id", "quantity", "amount", "order_status", "paid_at", "created_at"],
    "channels": ["id", "channel_name", "channel_code", "created_at"],
    "products": ["id", "product_name", "category_name", "price", "created_at"],
}


class SQLSafetyExecutorAgent:
    agent_name = "SQL Safety Executor Agent"

    def run(self, state: dict) -> dict:
        next_state = dict(state)
        cost = CostTracker.from_dict(next_state.get("cost"))
        trace = list(next_state.get("agent_trace", []))
        plan = next_state["plan"]
        current_user = next_state["user"]
        mcp_status = dict(next_state.get("mcp_status", {}))
        database_client = DatabaseMCPClient()
        audit_client = AuditSkillMCPClient()

        tables = plan.get("tables") or ["users"]
        schema_text = format_schema_text(FALLBACK_SCHEMA)
        schema_message = "Used built-in fallback schema."

        try:
            mcp_schema_result = database_client.get_schema(tables)
            if mcp_schema_result.get("ok"):
                cost.add_tool_call()
                schema_snapshot = mcp_schema_result["data"]["schema"]
                schema_text = format_schema_text(schema_snapshot)
                schema_message = "Loaded schema snapshot from Database MCP."
                mcp_status["database_mcp"] = "used"
            else:
                schema_snapshot = get_schema_snapshot(tables)
                cost.add_tool_call()
                schema_text = format_schema_text(schema_snapshot)
                schema_message = (
                    "MCP unavailable, fallback to local database access. "
                    f"Loaded schema snapshot from MySQL: {mcp_schema_result.get('error')}"
                )
                mcp_status["database_mcp"] = "fallback"
        except Exception as exc:
            cost.add_tool_call()
            schema_message = f"Schema lookup failed and fallback schema was used: {exc}"
            mcp_status["database_mcp"] = "fallback"

        try:
            skill = get_skill(plan.get("use_skill", "safe_text_to_sql"))
            skill_result = skill["runner"](
                question=next_state["question"],
                plan=plan,
                schema_text=schema_text,
                current_user=current_user,
                template_mode=next_state.get("template_mode", "auto"),
            )
        except Exception as exc:
            trace.append({"agent": self.agent_name, "status": "failed", "message": f"Skill execution failed: {exc}"})
            next_state.update(
                {
                    "status": "failed",
                    "error": str(exc),
                    "query_result": [],
                    "agent_trace": trace,
                    "cost": cost.to_dict(),
                    "mcp_status": mcp_status,
                }
            )
            return next_state

        if skill_result.get("used_llm"):
            cost.record_llm_call(skill_result.get("llm_usage"))

        if skill_result.get("error") or not skill_result.get("sql"):
            trace.append(
                {
                    "agent": self.agent_name,
                    "status": "failed",
                    "message": skill_result.get("error") or "No SQL was generated.",
                }
            )
            next_state.update(
                {
                    "generated_sql": None,
                    "final_sql": None,
                    "status": "failed",
                    "error": skill_result.get("error") or "No SQL was generated.",
                    "query_result": [],
                    "agent_trace": trace,
                    "cost": cost.to_dict(),
                    "mcp_status": mcp_status,
                }
            )
            return next_state

        generated_sql = skill_result["sql"].strip()
        safety_result = classify_risk(generated_sql, current_user["role"])
        if (
            current_user.get("role") == "data_admin"
            and safety_result.get("allowed")
            and safety_result.get("risk_level") == "medium"
            and safety_result.get("need_approval")
        ):
            safety_result = {
                **safety_result,
                "need_approval": False,
                "reason": "Detail query detected. data_admin can execute medium-risk read-only SQL directly.",
                "suggestion": "Keep the query scoped to necessary columns and row count.",
            }
        risk_level = safety_result["risk_level"]
        final_sql = safety_result.get("final_sql")

        next_state["generated_sql"] = generated_sql
        next_state["final_sql"] = final_sql
        next_state["safety_result"] = safety_result
        next_state["risk_level"] = risk_level
        next_state["query_result"] = []

        if not safety_result["allowed"]:
            trace.append(
                {
                    "agent": self.agent_name,
                    "status": "rejected",
                    "message": f"{schema_message} SQL Guard rejected the draft: {safety_result['reason']}",
                }
            )
            next_state.update(
                {
                    "status": "rejected",
                    "error": safety_result["reason"],
                    "agent_trace": trace,
                    "cost": cost.to_dict(),
                    "mcp_status": mcp_status,
                }
            )
            return next_state

        is_select_only, select_reason = check_select_only(final_sql or "")
        is_keyword_safe, keyword_reason = check_forbidden_keywords(final_sql or "")
        if not is_select_only or not is_keyword_safe:
            reason = select_reason or keyword_reason or "Final SQL failed the execution safety gate"
            trace.append({"agent": self.agent_name, "status": "rejected", "message": reason})
            next_state.update(
                {
                    "status": "rejected",
                    "error": reason,
                    "agent_trace": trace,
                    "cost": cost.to_dict(),
                    "mcp_status": mcp_status,
                }
            )
            return next_state

        if safety_result["need_approval"]:
            request_no = f"APR-{uuid4().hex[:8].upper()}"
            try:
                create_result = audit_client.create_pending_approval(
                    task_id=next_state["task_id"],
                    request_no=request_no,
                    requester_username=current_user["username"],
                    requester_role=current_user["role"],
                    approver_username="admin",
                    question=next_state["question"],
                    generated_sql=final_sql,
                    risk_level=risk_level,
                    reason=safety_result["reason"],
                    approval_status="pending",
                )
                if create_result.get("ok"):
                    cost.add_tool_call()
                    mcp_status["audit_skill_mcp"] = "used"
                    approval_message = f"SQL requires approval and was written to pending_approvals through AuditSkill MCP as {request_no}."
                else:
                    audit_skill_service.create_pending_approval(
                        task_id=next_state["task_id"],
                        request_no=request_no,
                        requester_username=current_user["username"],
                        requester_role=current_user["role"],
                        approver_username="admin",
                        question=next_state["question"],
                        generated_sql=final_sql,
                        risk_level=risk_level,
                        reason=safety_result["reason"],
                        approval_status="pending",
                    )
                    cost.add_tool_call()
                    mcp_status["audit_skill_mcp"] = "fallback"
                    approval_message = (
                        "MCP unavailable, fallback to local database access. "
                        f"SQL requires approval and was written to pending_approvals as {request_no}."
                    )
            except Exception as exc:
                trace.append(
                    {
                        "agent": self.agent_name,
                        "status": "failed",
                        "message": f"Failed to create pending approval: {exc}",
                    }
                )
                next_state.update(
                    {
                        "status": "failed",
                        "error": str(exc),
                        "query_result": [],
                        "agent_trace": trace,
                        "cost": cost.to_dict(),
                        "mcp_status": mcp_status,
                    }
                )
                return next_state
            trace.append(
                {
                    "agent": self.agent_name,
                    "status": "success",
                    "message": f"{schema_message} {approval_message}",
                }
            )
            next_state.update(
                {
                    "status": "pending_approval",
                    "approval_request_no": request_no,
                    "query_result": [],
                    "error": None,
                    "agent_trace": trace,
                    "cost": cost.to_dict(),
                    "mcp_status": mcp_status,
                }
            )
            return next_state

        try:
            dry_run_result = database_client.dry_run_sql(final_sql or "")
            if dry_run_result.get("ok"):
                cost.add_tool_call()
                mcp_status["database_mcp"] = "used"
            else:
                mcp_status["database_mcp"] = "fallback"
                schema_message += f" MCP unavailable, fallback to local database access ({dry_run_result.get('error')})."

            execute_result = database_client.execute_readonly_sql(final_sql or "")
            if execute_result.get("ok"):
                cost.add_tool_call()
                query_result = execute_result["data"]["rows"]
                mcp_status["database_mcp"] = "used"
                if risk_level == "medium" and current_user.get("role") == "data_admin":
                    execution_message = "Medium-risk read-only SQL executed directly for data_admin through Database MCP."
                else:
                    execution_message = "Low-risk SQL executed successfully through Database MCP."
            else:
                query_result = execute_select(final_sql or "")
                cost.add_tool_call()
                mcp_status["database_mcp"] = "fallback"
                if risk_level == "medium" and current_user.get("role") == "data_admin":
                    execution_message = (
                        "MCP unavailable, fallback to local database access. "
                        f"Medium-risk read-only SQL executed locally for data_admin: {execute_result.get('error')}"
                    )
                else:
                    execution_message = (
                        "MCP unavailable, fallback to local database access. "
                        f"Low-risk SQL executed locally: {execute_result.get('error')}"
                    )
        except Exception as exc:
            trace.append({"agent": self.agent_name, "status": "failed", "message": f"SQL execution failed: {exc}"})
            next_state.update(
                {
                    "status": "failed",
                    "error": str(exc),
                    "query_result": [],
                    "agent_trace": trace,
                    "cost": cost.to_dict(),
                    "mcp_status": mcp_status,
                }
            )
            return next_state

        trace.append(
            {
                "agent": self.agent_name,
                "status": "success",
                "message": f"{schema_message} {execution_message}",
            }
        )
        next_state.update(
            {
                "status": "success",
                "query_result": query_result,
                "error": None,
                "agent_trace": trace,
                "cost": cost.to_dict(),
                "mcp_status": mcp_status,
            }
        )
        return next_state
