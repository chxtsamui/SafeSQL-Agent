from time import perf_counter

from app.cost.cost_tracker import CostTracker
from app.mcp_clients.audit_skill_client import AuditSkillMCPClient
from app.services import audit_skill_service
from app.skills.registry import get_skill


def _build_skill_suggestion(state: dict) -> dict | None:
    plan = state.get("plan", {})
    intent = plan.get("intent")
    final_sql = state.get("final_sql") or state.get("generated_sql")

    suggestions = {
        "channel_conversion_analysis": {
            "skill_name": "channel_conversion_analysis_template",
            "skill_description": "渠道付费转化率分析建议模板。",
        },
        "channel_new_users": {
            "skill_name": "channel_new_users_template",
            "skill_description": "按渠道统计上周新增用户数的建议模板。",
        },
        "monthly_top_gmv_category": {
            "skill_name": "monthly_top_gmv_category_template",
            "skill_description": "本月 GMV 最高商品类别分析建议模板。",
        },
    }

    if intent not in suggestions or not final_sql:
        return None

    suggestion = suggestions[intent].copy()
    suggestion["sql_template"] = final_sql
    suggestion["risk_level"] = state.get("risk_level", "low")
    return suggestion


class ReportSkillMemoryAgent:
    agent_name = "Report & Skill Memory Agent"

    def run(self, state: dict) -> dict:
        next_state = dict(state)
        cost = CostTracker.from_dict(next_state.get("cost"))
        trace = list(next_state.get("agent_trace", []))
        status = next_state.get("status", "failed")
        mcp_status = dict(next_state.get("mcp_status", {}))
        audit_client = AuditSkillMCPClient()

        report_runner = get_skill("business_report")["runner"]
        report_result = report_runner(
            question=next_state["question"],
            sql=next_state.get("final_sql") or next_state.get("generated_sql"),
            plan=next_state.get("plan", {}),
            query_result=next_state.get("query_result", []),
            status=status,
        )

        if report_result.get("used_llm"):
            cost.record_llm_call(report_result.get("llm_usage"))

        next_state["report"] = report_result["report"]
        next_state["result"] = next_state.get("query_result", [])

        started_at = next_state.get("started_at")
        if started_at is not None:
            cost.set_execution_time_ms(int((perf_counter() - started_at) * 1000))

        skill_message = "No skill template suggestion was stored."
        try:
            suggestion = _build_skill_suggestion(next_state)
            if suggestion:
                mcp_result = audit_client.save_skill_template(
                    skill_name=suggestion["skill_name"],
                    skill_description=suggestion["skill_description"],
                    sql_template=suggestion["sql_template"],
                    risk_level=suggestion["risk_level"],
                    usage_increment=1,
                )
                if mcp_result.get("ok"):
                    cost.add_tool_call()
                    mcp_status["audit_skill_mcp"] = "used"
                    skill_message = f"Skill template suggestion stored through AuditSkill MCP for {suggestion['skill_name']}."
                else:
                    audit_skill_service.save_skill_template(
                        skill_name=suggestion["skill_name"],
                        skill_description=suggestion["skill_description"],
                        sql_template=suggestion["sql_template"],
                        risk_level=suggestion["risk_level"],
                        usage_increment=1,
                    )
                    cost.add_tool_call()
                    mcp_status["audit_skill_mcp"] = "fallback"
                    skill_message = (
                        "MCP unavailable, fallback to local database access. "
                        f"Skill template suggestion stored for {suggestion['skill_name']}."
                    )
        except Exception as exc:
            skill_message = f"Skill template suggestion skipped: {exc}"
            mcp_status.setdefault("audit_skill_mcp", "fallback")

        audit_message = "Audit log written."
        try:
            task_args = {
                "task_id": next_state["task_id"],
                "task_name": "query_workflow",
                "run_status": status,
                "input_text": next_state["question"],
                "output_text": next_state["report"],
            }
            sql_args = {
                "task_id": next_state["task_id"],
                "username": next_state["user"]["username"],
                "role": next_state["user"]["role"],
                "question": next_state["question"],
                "generated_sql": next_state.get("final_sql") or next_state.get("generated_sql") or "N/A",
                "risk_level": next_state.get("risk_level", "unknown"),
                "allowed": status in {"success", "pending_approval"},
                "need_approval": status == "pending_approval",
                "approved_by": None,
                "reject_reason": next_state.get("error"),
                "llm_calls": cost.llm_calls,
                "tool_calls": cost.tool_calls,
                "estimated_tokens": cost.estimated_tokens,
                "execution_time_ms": cost.execution_time_ms,
            }
            cost_args = {
                "task_id": next_state["task_id"],
                "llm_calls": cost.llm_calls,
                "tool_calls": cost.tool_calls,
                "estimated_tokens": cost.estimated_tokens,
                "execution_time_ms": cost.execution_time_ms,
            }

            log_task_result = audit_client.log_task(**task_args)
            log_sql_result = audit_client.log_sql(**sql_args)
            log_cost_result = audit_client.log_cost(**cost_args)
            if log_task_result.get("ok") and log_sql_result.get("ok") and log_cost_result.get("ok"):
                cost.add_tool_call(3)
                mcp_status["audit_skill_mcp"] = "used"
                audit_message = "Audit and task records written through AuditSkill MCP."
            else:
                audit_skill_service.log_task(**task_args)
                audit_skill_service.log_sql(**sql_args)
                audit_skill_service.log_cost(**cost_args)
                cost.add_tool_call(3)
                mcp_status["audit_skill_mcp"] = "fallback"
                audit_message = "MCP unavailable, fallback to local database access for audit and task records."
        except Exception as exc:
            audit_message = f"Audit log write skipped: {exc}"
            mcp_status.setdefault("audit_skill_mcp", "fallback")

        trace.append(
            {
                "agent": self.agent_name,
                "status": "success",
                "message": f"Report generated. {skill_message} {audit_message}",
            }
        )

        next_state["agent_trace"] = trace
        next_state["cost"] = cost.to_dict()
        next_state["mcp_status"] = mcp_status
        return next_state
