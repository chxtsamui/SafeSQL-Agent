from datetime import datetime

from pydantic import BaseModel


class PendingApprovalItem(BaseModel):
    task_id: str | None
    username: str
    role: str | None
    question: str | None
    generated_sql: str
    risk_level: str | None
    reason: str | None
    status: str
    created_at: datetime


class PendingApprovalListResponse(BaseModel):
    items: list[PendingApprovalItem]


class ApprovalActionRequest(BaseModel):
    approved: bool
    comment: str | None = None


class ApprovalActionResponse(BaseModel):
    task_id: str
    status: str
    approved: bool
    approved_by: str
    sql: str | None = None
    result: list[dict] | None = None
    report: str | None = None
    mcp_status: dict | None = None
    cost: dict | None = None
    comment: str | None = None
    message: str


class ApprovalStatusResponse(BaseModel):
    task_id: str
    status: str
    question: str | None = None
    sql: str | None = None
    risk_level: str | None = None
    approved_by: str | None = None
    comment: str | None = None
    result: list[dict] | None = None
    report: str | None = None
    mcp_status: dict | None = None
    cost: dict | None = None
    message: str | None = None
