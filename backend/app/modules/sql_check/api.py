from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, Depends

from app.core.auth import get_current_user
from app.db.mysql import execute_write
from app.modules.sql_check.schemas import SQLCheckRequest, SQLCheckResponse
from app.security.sql_guard import classify_risk


router = APIRouter()


@router.post("/check", response_model=SQLCheckResponse)
def sql_check(payload: SQLCheckRequest, current_user: dict = Depends(get_current_user)) -> SQLCheckResponse:
    started_at = perf_counter()
    result = classify_risk(payload.sql, current_user["role"])
    elapsed_ms = int((perf_counter() - started_at) * 1000)

    execute_write(
        """
        INSERT INTO audit_logs (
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
            execution_time_ms
        ) VALUES (
            :task_id,
            :username,
            :role,
            :question,
            :generated_sql,
            :risk_level,
            :allowed,
            :need_approval,
            :approved_by,
            :reject_reason,
            :llm_calls,
            :tool_calls,
            :estimated_tokens,
            :execution_time_ms
        )
        """,
        {
            "task_id": f"task_{uuid4().hex[:12]}",
            "username": current_user["username"],
            "role": current_user["role"],
            "question": payload.question,
            "generated_sql": result["final_sql"] or payload.sql.strip(),
            "risk_level": result["risk_level"],
            "allowed": 1 if result["allowed"] else 0,
            "need_approval": 1 if result["need_approval"] else 0,
            "approved_by": None,
            "reject_reason": None if result["allowed"] else result["reason"],
            "llm_calls": 0,
            "tool_calls": 1,
            "estimated_tokens": 0,
            "execution_time_ms": elapsed_ms,
        },
    )

    return SQLCheckResponse(**result)
