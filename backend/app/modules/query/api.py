from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.auth import get_current_user


router = APIRouter()

QUESTION_KEYWORDS = (
    "\u65b0\u589e\u7528\u6237",
    "\u4e0a\u5468",
    "\u4ed8\u8d39\u8f6c\u5316\u7387",
    "\u6210\u4ea4\u989d",
    "\u624b\u673a\u53f7",
    "\u7528\u6237\u540d",
    "\u59d3\u540d",
    "\u5220\u9664",
    "\u8ba2\u5355",
    "\u5546\u54c1",
    "\u6e20\u9053",
    "\u7528\u6237",
    "\u7edf\u8ba1",
    "\u6c47\u603b",
    "\u5360\u6bd4",
    "\u6570\u91cf",
    "gmv",
    "phone",
    "username",
    "full_name",
    "delete",
    "drop",
)


class QueryRequest(BaseModel):
    question: str
    template_mode: str = "auto"


def _keyword_score(text: str) -> int:
    lowered = text.lower()
    return sum(1 for keyword in QUESTION_KEYWORDS if keyword.lower() in lowered)


def _normalize_question_text(question: str) -> str:
    candidates = [question]

    for encoding in ("gb18030", "gbk", "cp936", "big5", "latin1"):
        try:
            repaired = question.encode(encoding).decode("utf-8")
        except Exception:
            continue
        if repaired and repaired not in candidates:
            candidates.append(repaired)

    best_candidate = max(candidates, key=_keyword_score)
    return best_candidate


def _failed_response(task_id: str, message: str) -> dict:
    return {
        "task_id": task_id,
        "status": "failed",
        "agent_trace": [
            {
                "agent": "Query Workflow",
                "status": "failed",
                "message": message,
            }
        ],
        "plan": {},
        "sql": None,
        "risk_level": "unknown",
        "result": [],
        "report": message,
        "cost": {
            "llm_calls": 0,
            "tool_calls": 0,
            "estimated_tokens": 0,
            "execution_time_ms": 0,
        },
        "mcp_status": {
            "database_mcp": "fallback",
            "audit_skill_mcp": "fallback",
        },
        "error": message,
    }


@router.post("")
def query(payload: QueryRequest, current_user: dict = Depends(get_current_user)) -> dict:
    task_id = f"task_{uuid4().hex[:12]}"
    started_at = perf_counter()
    normalized_question = _normalize_question_text(payload.question)
    template_mode = payload.template_mode if payload.template_mode in {"auto", "disabled"} else "auto"

    try:
        from app.graph.workflow import run_query_workflow
    except ImportError as exc:
        return _failed_response(task_id, f"Query workflow dependencies are missing: {exc}")

    try:
        workflow_state = run_query_workflow(
            {
                "task_id": task_id,
                "question": normalized_question,
                "template_mode": template_mode,
                "user": current_user,
                "started_at": started_at,
                "agent_trace": [],
                "cost": {
                    "llm_calls": 0,
                    "tool_calls": 0,
                    "estimated_tokens": 0,
                    "execution_time_ms": 0,
                },
                "mcp_status": {
                    "database_mcp": "unavailable",
                    "audit_skill_mcp": "unavailable",
                },
            }
        )
    except Exception as exc:
        response = _failed_response(task_id, f"Query workflow failed: {exc}")
        response["cost"]["execution_time_ms"] = int((perf_counter() - started_at) * 1000)
        return response

    return {
        "task_id": workflow_state.get("task_id", task_id),
        "status": workflow_state.get("status", "failed"),
        "agent_trace": workflow_state.get("agent_trace", []),
        "plan": workflow_state.get("plan", {}),
        "sql": workflow_state.get("final_sql") or workflow_state.get("generated_sql"),
        "risk_level": workflow_state.get("risk_level"),
        "need_approval": workflow_state.get("safety_result", {}).get("need_approval", False),
        "result": workflow_state.get("result", workflow_state.get("query_result", [])),
        "report": workflow_state.get("report", ""),
        "cost": workflow_state.get("cost", {}),
        "mcp_status": workflow_state.get(
            "mcp_status",
            {
                "database_mcp": "unavailable",
                "audit_skill_mcp": "unavailable",
            },
        ),
        "error": workflow_state.get("error"),
        "approval_request_no": workflow_state.get("approval_request_no"),
        "template_mode": workflow_state.get("template_mode", template_mode),
        "message": (
            "This query requires admin approval."
            if workflow_state.get("status") == "pending_approval"
            else workflow_state.get("error")
        ),
    }
