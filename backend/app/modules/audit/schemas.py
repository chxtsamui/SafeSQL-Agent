from datetime import datetime

from pydantic import BaseModel


class AuditLogItem(BaseModel):
    task_id: str
    username: str
    role: str
    question: str | None
    generated_sql: str
    risk_level: str
    allowed: bool
    need_approval: bool
    approved_by: str | None
    reject_reason: str | None
    llm_calls: int
    tool_calls: int
    estimated_tokens: int
    execution_time_ms: int
    created_at: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogItem]
