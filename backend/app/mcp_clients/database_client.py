import json
from urllib import error, request

from app.core.config import settings


class DatabaseMCPClient:
    def __init__(self) -> None:
        self.base_url = settings.database_mcp_url.rstrip("/")
        self.timeout = settings.mcp_timeout_seconds

    def _call_tool(self, tool_name: str, arguments: dict) -> dict:
        url = f"{self.base_url}/tool/{tool_name}"
        payload = json.dumps({"arguments": arguments}).encode("utf-8")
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

    def get_schema(self, table_names: list[str]) -> dict:
        return self._call_tool("get_schema", {"tables": table_names})

    def dry_run_sql(self, sql: str) -> dict:
        return self._call_tool("dry_run_sql", {"sql": sql})

    def execute_readonly_sql(self, sql: str) -> dict:
        return self._call_tool("execute_readonly_sql", {"sql": sql})

    def explain_sql(self, sql: str) -> dict:
        return self._call_tool("explain_sql", {"sql": sql})
