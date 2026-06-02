from pathlib import Path
import sys

from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.services import audit_skill_service


class ToolPayload(BaseModel):
    arguments: dict = {}


app = FastAPI(title="SafeSQL-Agent Audit Skill MCP Server")


def _tool_response(ok: bool, data=None, error: str | None = None) -> dict:
    return {"ok": ok, "data": data, "error": error}


@app.post("/tool/log_task")
def log_task(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.log_task(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/log_sql")
def log_sql(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.log_sql(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/log_cost")
def log_cost(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.log_cost(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/query_audit_logs")
def query_audit_logs(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.query_audit_logs(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/save_skill_template")
def save_skill_template(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.save_skill_template(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/list_skills")
def list_skills(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.list_skills()
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/get_audit_log")
def get_audit_log(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.get_audit_log(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/create_pending_approval")
def create_pending_approval(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.create_pending_approval(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/query_pending_approvals")
def query_pending_approvals(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.query_pending_approvals(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/get_pending_approval")
def get_pending_approval(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.get_pending_approval(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/update_pending_approval")
def update_pending_approval(payload: ToolPayload) -> dict:
    try:
        data = audit_skill_service.update_pending_approval(**payload.arguments)
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=settings.audit_skill_mcp_port)
