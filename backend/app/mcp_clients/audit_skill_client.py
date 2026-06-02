import json
from urllib import error, request

from app.core.config import settings


class AuditSkillMCPClient:
    def __init__(self) -> None:
        self.base_url = settings.audit_skill_mcp_url.rstrip("/")
        self.timeout = settings.mcp_timeout_seconds

    def _call_tool(self, tool_name: str, arguments: dict | None = None) -> dict:
        url = f"{self.base_url}/tool/{tool_name}"
        payload = json.dumps({"arguments": arguments or {}}).encode("utf-8")
        http_request = request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with request.urlopen(http_request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except (error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            return {"ok": False, "error": str(exc), "transport_error": True}

        try:
            result = json.loads(body)
        except json.JSONDecodeError as exc:
            return {"ok": False, "error": f"Invalid MCP response: {exc}", "transport_error": True}

        result["transport_error"] = False
        return result

    def log_task(self, **kwargs) -> dict:
        return self._call_tool("log_task", kwargs)

    def log_sql(self, **kwargs) -> dict:
        return self._call_tool("log_sql", kwargs)

    def log_cost(self, **kwargs) -> dict:
        return self._call_tool("log_cost", kwargs)

    def query_audit_logs(self, **kwargs) -> dict:
        return self._call_tool("query_audit_logs", kwargs)

    def save_skill_template(self, **kwargs) -> dict:
        return self._call_tool("save_skill_template", kwargs)

    def list_skills(self) -> dict:
        return self._call_tool("list_skills", {})

    def get_audit_log(self, **kwargs) -> dict:
        return self._call_tool("get_audit_log", kwargs)

    def create_pending_approval(self, **kwargs) -> dict:
        return self._call_tool("create_pending_approval", kwargs)

    def query_pending_approvals(self, **kwargs) -> dict:
        return self._call_tool("query_pending_approvals", kwargs)

    def get_pending_approval(self, **kwargs) -> dict:
        return self._call_tool("get_pending_approval", kwargs)

    def update_pending_approval(self, **kwargs) -> dict:
        return self._call_tool("update_pending_approval", kwargs)
