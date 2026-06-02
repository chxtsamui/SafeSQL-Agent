from pydantic import BaseModel


class SQLCheckRequest(BaseModel):
    sql: str
    question: str | None = None


class SQLCheckResponse(BaseModel):
    allowed: bool
    risk_level: str
    need_approval: bool
    reason: str
    suggestion: str
    final_sql: str | None
