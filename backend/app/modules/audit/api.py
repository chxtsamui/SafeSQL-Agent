from fastapi import APIRouter, Depends

from app.core.auth import get_current_user
from app.db.mysql import fetch_all
from app.modules.audit.schemas import AuditLogItem, AuditLogListResponse


router = APIRouter()


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(current_user: dict = Depends(get_current_user)) -> AuditLogListResponse:
    base_query = """
        SELECT
            task_id,
            username,
            role,
            question,
            generated_sql,
            risk_level,
            allowed,
            need_approval,
            approved_by,
            reject_reason,
            llm_calls,
            tool_calls,
            estimated_tokens,
            execution_time_ms,
            created_at
        FROM audit_logs
    """

    params: dict = {}
    if current_user["role"] == "data_admin":
        query = base_query + " ORDER BY created_at DESC"
    else:
        query = base_query + " WHERE username = :username ORDER BY created_at DESC"
        params["username"] = current_user["username"]

    rows = fetch_all(query, params)
    items = [AuditLogItem(**row) for row in rows]
    return AuditLogListResponse(items=items)
