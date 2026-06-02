import json
from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import get_current_user
from app.cost.cost_tracker import CostTracker
from app.db.mysql import execute_select, fetch_one
from app.mcp_clients.audit_skill_client import AuditSkillMCPClient
from app.mcp_clients.database_client import DatabaseMCPClient
from app.modules.approval.schemas import (
    ApprovalActionRequest,
    ApprovalActionResponse,
    ApprovalStatusResponse,
    PendingApprovalItem,
    PendingApprovalListResponse,
)
from app.security.sql_guard import check_forbidden_keywords, check_select_only, classify_risk
from app.services import audit_skill_service
from app.skills.registry import get_skill


router = APIRouter()


def _require_admin(current_user: dict) -> None:
    if current_user.get("role") != "data_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin approval is required")


def _require_admin_or_owner(current_user: dict, owner_username: str | None) -> None:
    if current_user.get("role") == "data_admin":
        return
    if owner_username and current_user.get("username") == owner_username:
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have access to this approval task")


def _get_pending_approval(task_id: str, client: AuditSkillMCPClient) -> tuple[dict | None, str]:
    mcp_result = client.get_pending_approval(task_id=task_id)
    if mcp_result.get("ok"):
        return mcp_result.get("data"), "used"
    return audit_skill_service.get_pending_approval(task_id), "fallback"


def _update_pending_approval(
    client: AuditSkillMCPClient,
    *,
    task_id: str,
    approval_status: str,
    approver_username: str,
    approval_comment: str | None,
    execution_result: str | None,
) -> str:
    mcp_result = client.update_pending_approval(
        task_id=task_id,
        approval_status=approval_status,
        approver_username=approver_username,
        approval_comment=approval_comment,
        execution_result=execution_result,
    )
    if mcp_result.get("ok"):
        return "used"
    audit_skill_service.update_pending_approval(
        task_id=task_id,
        approval_status=approval_status,
        approver_username=approver_username,
        approval_comment=approval_comment,
        execution_result=execution_result,
    )
    return "fallback"


def _get_audit_log(task_id: str, client: AuditSkillMCPClient) -> dict | None:
    mcp_result = client.get_audit_log(task_id=task_id)
    if mcp_result.get("ok"):
        return mcp_result.get("data")
    return audit_skill_service.get_audit_log(task_id)


def _safe_json_loads(raw_text: str | None) -> dict | list | None:
    if not raw_text:
        return None
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        return None


def _get_task_report(task_id: str) -> str | None:
    row = fetch_one(
        """
        SELECT output_text
        FROM task_runs
        WHERE task_name LIKE :task_name
        ORDER BY id DESC
        LIMIT 1
        """,
        {"task_name": f"query:{task_id}:%"},
    )
    return row["output_text"] if row and row.get("output_text") else None


def _log_sql_and_task(
    client: AuditSkillMCPClient,
    *,
    task_id: str,
    username: str,
    role: str,
    question: str | None,
    generated_sql: str,
    risk_level: str,
    allowed: bool,
    need_approval: bool,
    approved_by: str | None,
    approval_comment: str | None,
    reject_reason: str | None,
    execution_result: str | None,
    mcp_status_text: str,
    cost: CostTracker,
    task_name: str,
    run_status: str,
    output_text: str | None,
) -> str:
    task_args = {
        "task_id": task_id,
        "task_name": task_name,
        "run_status": run_status,
        "input_text": question,
        "output_text": output_text,
    }
    sql_args = {
        "task_id": task_id,
        "username": username,
        "role": role,
        "question": question,
        "generated_sql": generated_sql,
        "risk_level": risk_level,
        "allowed": allowed,
        "need_approval": need_approval,
        "approved_by": approved_by,
        "approval_comment": approval_comment,
        "reject_reason": reject_reason,
        "execution_result": execution_result,
        "mcp_status_text": mcp_status_text,
        "llm_calls": cost.llm_calls,
        "tool_calls": cost.tool_calls,
        "estimated_tokens": cost.estimated_tokens,
        "execution_time_ms": cost.execution_time_ms,
    }
    cost_args = {
        "task_id": task_id,
        "llm_calls": cost.llm_calls,
        "tool_calls": cost.tool_calls,
        "estimated_tokens": cost.estimated_tokens,
        "execution_time_ms": cost.execution_time_ms,
    }

    task_result = client.log_task(**task_args)
    sql_result = client.log_sql(**sql_args)
    cost_result = client.log_cost(**cost_args)
    if task_result.get("ok") and sql_result.get("ok") and cost_result.get("ok"):
        cost.add_tool_call(3)
        return "used"

    audit_skill_service.log_task(**task_args)
    audit_skill_service.log_sql(**sql_args)
    audit_skill_service.log_cost(**cost_args)
    cost.add_tool_call(3)
    return "fallback"


@router.get("/approvals", response_model=PendingApprovalListResponse)
def list_pending_approvals(current_user: dict = Depends(get_current_user)) -> PendingApprovalListResponse:
    _require_admin(current_user)
    client = AuditSkillMCPClient()
    mcp_result = client.query_pending_approvals(status="pending")
    if mcp_result.get("ok"):
        items = mcp_result["data"]["items"]
    else:
        items = audit_skill_service.query_pending_approvals(status="pending")["items"]
    return PendingApprovalListResponse(items=[PendingApprovalItem(**item) for item in items if item.get("task_id")])


@router.get("/approval/{task_id}", response_model=ApprovalStatusResponse)
def get_approval_status(task_id: str, current_user: dict = Depends(get_current_user)) -> ApprovalStatusResponse:
    audit_client = AuditSkillMCPClient()
    pending, _ = _get_pending_approval(task_id, audit_client)
    audit_log = _get_audit_log(task_id, audit_client) or {}

    owner_username = (pending or {}).get("username") or audit_log.get("username")
    _require_admin_or_owner(current_user, owner_username)

    if not pending and not audit_log:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval task not found")

    execution_payload = _safe_json_loads((pending or {}).get("execution_result") or audit_log.get("execution_result"))
    mcp_status = _safe_json_loads(audit_log.get("mcp_status_text"))
    report_text = _get_task_report(task_id)
    preview_rows = execution_payload.get("preview") if isinstance(execution_payload, dict) else None

    status_value = (pending or {}).get("status") or ("executed" if audit_log.get("allowed") else "pending")
    comment_value = (pending or {}).get("approval_comment") or audit_log.get("approval_comment")
    message_value = None
    if status_value == "pending":
        message_value = "This query requires admin approval."
    elif status_value == "executed":
        message_value = "Approval granted. SQL executed successfully."
    elif status_value == "rejected":
        message_value = "Approval rejected. SQL was not executed."

    return ApprovalStatusResponse(
        task_id=task_id,
        status=status_value,
        question=(pending or {}).get("question") or audit_log.get("question"),
        sql=(pending or {}).get("generated_sql") or audit_log.get("generated_sql"),
        risk_level=(pending or {}).get("risk_level") or audit_log.get("risk_level"),
        approved_by=(pending or {}).get("approved_by") or audit_log.get("approved_by"),
        comment=comment_value,
        result=preview_rows if isinstance(preview_rows, list) else None,
        report=report_text,
        mcp_status=mcp_status if isinstance(mcp_status, dict) else None,
        cost={
            "llm_calls": int(audit_log.get("llm_calls", 0) or 0),
            "tool_calls": int(audit_log.get("tool_calls", 0) or 0),
            "estimated_tokens": int(audit_log.get("estimated_tokens", 0) or 0),
            "execution_time_ms": int(audit_log.get("execution_time_ms", 0) or 0),
        },
        message=message_value,
    )


@router.post("/approval/{task_id}", response_model=ApprovalActionResponse)
def handle_approval(
    task_id: str,
    payload: ApprovalActionRequest,
    current_user: dict = Depends(get_current_user),
) -> ApprovalActionResponse:
    _require_admin(current_user)
    started_at = perf_counter()
    audit_client = AuditSkillMCPClient()
    database_client = DatabaseMCPClient()
    mcp_status = {"database_mcp": "unavailable", "audit_skill_mcp": "unavailable"}

    pending, pending_status = _get_pending_approval(task_id, audit_client)
    mcp_status["audit_skill_mcp"] = pending_status
    if not pending or not pending.get("task_id"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pending approval task not found")
    if pending.get("status") != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This approval task is not pending")

    audit_log = _get_audit_log(task_id, audit_client) or {}
    requester_role = pending.get("role") or audit_log.get("role") or "business_analyst"
    question = pending.get("question") or audit_log.get("question")
    generated_sql = pending.get("generated_sql") or audit_log.get("generated_sql") or ""
    risk_level = pending.get("risk_level") or audit_log.get("risk_level") or "medium"

    cost = CostTracker.from_dict(
        {
            "llm_calls": int(audit_log.get("llm_calls", 0) or 0),
            "tool_calls": int(audit_log.get("tool_calls", 0) or 0),
            "estimated_tokens": int(audit_log.get("estimated_tokens", 0) or 0),
            "execution_time_ms": 0,
        }
    )

    if not payload.approved:
        update_status = _update_pending_approval(
            audit_client,
            task_id=task_id,
            approval_status="rejected",
            approver_username=current_user["username"],
            approval_comment=payload.comment,
            execution_result=None,
        )
        mcp_status["audit_skill_mcp"] = update_status
        cost.set_execution_time_ms(int((perf_counter() - started_at) * 1000))
        log_status = _log_sql_and_task(
            audit_client,
            task_id=task_id,
            username=pending["username"],
            role=requester_role,
            question=question,
            generated_sql=generated_sql,
            risk_level=risk_level,
            allowed=False,
            need_approval=False,
            approved_by=current_user["username"],
            approval_comment=payload.comment,
            reject_reason=payload.comment,
            execution_result=None,
            mcp_status_text=json.dumps(mcp_status),
            cost=cost,
            task_name="approval_rejected",
            run_status="rejected",
            output_text="Approval rejected. SQL was not executed.",
        )
        mcp_status["audit_skill_mcp"] = log_status
        return ApprovalActionResponse(
            task_id=task_id,
            status="rejected",
            approved=False,
            approved_by=current_user["username"],
            comment=payload.comment,
            message="Approval rejected. SQL was not executed.",
            mcp_status=mcp_status,
            cost=cost.to_dict(),
        )

    safety_result = classify_risk(generated_sql, requester_role)
    final_sql = safety_result.get("final_sql") or generated_sql
    if not safety_result["allowed"] or safety_result["risk_level"] == "high":
        update_status = _update_pending_approval(
            audit_client,
            task_id=task_id,
            approval_status="rejected",
            approver_username=current_user["username"],
            approval_comment=payload.comment,
            execution_result=None,
        )
        mcp_status["audit_skill_mcp"] = update_status
        cost.set_execution_time_ms(int((perf_counter() - started_at) * 1000))
        log_status = _log_sql_and_task(
            audit_client,
            task_id=task_id,
            username=pending["username"],
            role=requester_role,
            question=question,
            generated_sql=generated_sql,
            risk_level=safety_result["risk_level"],
            allowed=False,
            need_approval=False,
            approved_by=current_user["username"],
            approval_comment=payload.comment,
            reject_reason=safety_result["reason"],
            execution_result=None,
            mcp_status_text=json.dumps(mcp_status),
            cost=cost,
            task_name="approval_rejected",
            run_status="rejected",
            output_text=safety_result["reason"],
        )
        mcp_status["audit_skill_mcp"] = log_status
        return ApprovalActionResponse(
            task_id=task_id,
            status="rejected",
            approved=False,
            approved_by=current_user["username"],
            comment=payload.comment,
            message=safety_result["reason"],
            mcp_status=mcp_status,
            cost=cost.to_dict(),
        )

    is_select_only, select_reason = check_select_only(final_sql)
    is_keyword_safe, keyword_reason = check_forbidden_keywords(final_sql)
    if not is_select_only or not is_keyword_safe:
        reason = select_reason or keyword_reason or "Final SQL failed the approval execution safety gate"
        update_status = _update_pending_approval(
            audit_client,
            task_id=task_id,
            approval_status="rejected",
            approver_username=current_user["username"],
            approval_comment=payload.comment,
            execution_result=None,
        )
        mcp_status["audit_skill_mcp"] = update_status
        cost.set_execution_time_ms(int((perf_counter() - started_at) * 1000))
        log_status = _log_sql_and_task(
            audit_client,
            task_id=task_id,
            username=pending["username"],
            role=requester_role,
            question=question,
            generated_sql=generated_sql,
            risk_level="high",
            allowed=False,
            need_approval=False,
            approved_by=current_user["username"],
            approval_comment=payload.comment,
            reject_reason=reason,
            execution_result=None,
            mcp_status_text=json.dumps(mcp_status),
            cost=cost,
            task_name="approval_rejected",
            run_status="rejected",
            output_text=reason,
        )
        mcp_status["audit_skill_mcp"] = log_status
        return ApprovalActionResponse(
            task_id=task_id,
            status="rejected",
            approved=False,
            approved_by=current_user["username"],
            comment=payload.comment,
            message=reason,
            mcp_status=mcp_status,
            cost=cost.to_dict(),
        )

    try:
        dry_run_result = database_client.dry_run_sql(final_sql)
        if dry_run_result.get("ok"):
            cost.add_tool_call()
            mcp_status["database_mcp"] = "used"
        else:
            mcp_status["database_mcp"] = "fallback"

        execute_result = database_client.execute_readonly_sql(final_sql)
        if execute_result.get("ok"):
            result_rows = execute_result["data"]["rows"]
            cost.add_tool_call()
            mcp_status["database_mcp"] = "used"
        else:
            result_rows = execute_select(final_sql)
            cost.add_tool_call()
            mcp_status["database_mcp"] = "fallback"
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Approval execution failed: {exc}") from exc

    report_runner = get_skill("business_report")["runner"]
    report_result = report_runner(
        question=question or "",
        sql=final_sql,
        plan={"intent": "approved_query_execution", "query_type": "detail"},
        query_result=result_rows,
        status="success",
    )
    if report_result.get("used_llm"):
        cost.record_llm_call(report_result.get("llm_usage"))

    execution_result_text = json.dumps({"row_count": len(result_rows), "preview": result_rows[:10]}, ensure_ascii=False)
    pending_update_status = _update_pending_approval(
        audit_client,
        task_id=task_id,
        approval_status="executed",
        approver_username=current_user["username"],
        approval_comment=payload.comment,
        execution_result=execution_result_text,
    )
    mcp_status["audit_skill_mcp"] = pending_update_status
    cost.set_execution_time_ms(int((perf_counter() - started_at) * 1000))

    log_status = _log_sql_and_task(
        audit_client,
        task_id=task_id,
        username=pending["username"],
        role=requester_role,
        question=question,
        generated_sql=final_sql,
        risk_level=safety_result["risk_level"],
        allowed=True,
        need_approval=False,
        approved_by=current_user["username"],
        approval_comment=payload.comment,
        reject_reason=None,
        execution_result=execution_result_text,
        mcp_status_text=json.dumps(mcp_status),
        cost=cost,
        task_name="approval_executed",
        run_status="executed",
        output_text=report_result["report"],
    )
    mcp_status["audit_skill_mcp"] = log_status

    return ApprovalActionResponse(
        task_id=task_id,
        status="executed",
        approved=True,
        approved_by=current_user["username"],
        sql=final_sql,
        result=result_rows,
        report=report_result["report"],
        mcp_status=mcp_status,
        cost=cost.to_dict(),
        comment=payload.comment,
        message="Approval granted. SQL executed successfully.",
    )
