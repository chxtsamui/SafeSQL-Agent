from pathlib import Path
import sys

from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.services import database_service


class ToolPayload(BaseModel):
    arguments: dict = {}


app = FastAPI(title="SafeSQL-Agent Database MCP Server")


def _tool_response(ok: bool, data=None, error: str | None = None) -> dict:
    return {"ok": ok, "data": data, "error": error}


@app.post("/tool/get_schema")
def get_schema(payload: ToolPayload) -> dict:
    try:
        data = database_service.get_schema(payload.arguments.get("tables"))
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/dry_run_sql")
def dry_run_sql(payload: ToolPayload) -> dict:
    try:
        data = database_service.dry_run_sql(payload.arguments["sql"])
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/execute_readonly_sql")
def execute_readonly_sql(payload: ToolPayload) -> dict:
    try:
        data = database_service.execute_readonly_sql(payload.arguments["sql"])
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


@app.post("/tool/explain_sql")
def explain_sql(payload: ToolPayload) -> dict:
    try:
        data = database_service.explain_sql(payload.arguments["sql"])
        return _tool_response(True, data=data)
    except Exception as exc:
        return _tool_response(False, error=str(exc))


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=settings.database_mcp_port)
