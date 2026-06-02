import json
import re

from app.core.config import settings
from app.cost.cost_tracker import CostTracker


KW_NEW_USERS = "\u65b0\u589e\u7528\u6237"
KW_LAST_WEEK = "\u4e0a\u5468"
KW_CONVERSION = "\u4ed8\u8d39\u8f6c\u5316\u7387"
KW_GMV_CN = "\u6210\u4ea4\u989d"
KW_PHONE = "\u624b\u673a\u53f7"
KW_USERNAME = "\u7528\u6237\u540d"
KW_FULL_NAME = "\u59d3\u540d"
KW_DELETE = "\u5220\u9664"
KW_RECENT = "\u6700\u8fd1"
KW_DETAIL = "\u660e\u7ec6"
KW_ORDER = "\u8ba2\u5355"
KW_PRODUCT = "\u5546\u54c1"
KW_CHANNEL = "\u6e20\u9053"
KW_USER = "\u7528\u6237"
KW_STATS = "\u7edf\u8ba1"
KW_SUMMARY = "\u6c47\u603b"
KW_RATIO = "\u5360\u6bd4"
KW_COUNT = "\u6570\u91cf"
KW_MOST_EXPENSIVE = "\u6700\u8d35"
KW_PRICE_HIGHEST = "\u4ef7\u683c\u6700\u9ad8"


def _extract_usage(response) -> dict | None:
    usage = getattr(response, "usage_metadata", None)
    if isinstance(usage, dict):
        return usage

    metadata = getattr(response, "response_metadata", None)
    if isinstance(metadata, dict):
        token_usage = metadata.get("token_usage")
        if isinstance(token_usage, dict):
            return token_usage
    return None


def _extract_json_payload(raw_text: str) -> dict | None:
    raw_text = raw_text.strip()
    if not raw_text:
        return None

    candidates = [raw_text]
    fenced_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, flags=re.DOTALL)
    if fenced_match:
        candidates.insert(0, fenced_match.group(1))

    brace_match = re.search(r"\{.*\}", raw_text, flags=re.DOTALL)
    if brace_match:
        candidates.append(brace_match.group(0))

    for candidate in candidates:
        try:
            payload = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload
    return None


def _rule_based_plan(question: str, current_user: dict, enable_known_patterns: bool = True) -> dict:
    del current_user
    lowered = question.lower()

    if enable_known_patterns and KW_CONVERSION in question:
        return {
            "intent": "channel_conversion_analysis",
            "metrics": ["new_users", "paid_users", "conversion_rate"],
            "tables": ["users", "channels"],
            "time_range": "last_week",
            "query_type": "aggregate",
            "use_skill": "safe_text_to_sql",
        }

    if enable_known_patterns and KW_NEW_USERS in question:
        return {
            "intent": "channel_new_users",
            "metrics": ["new_users"],
            "tables": ["users", "channels"],
            "time_range": "last_week" if KW_LAST_WEEK in question else "custom",
            "query_type": "aggregate",
            "use_skill": "safe_text_to_sql",
        }

    if enable_known_patterns and ("gmv" in lowered or KW_GMV_CN in question):
        return {
            "intent": "monthly_top_gmv_category",
            "metrics": ["gmv"],
            "tables": ["orders", "products"],
            "time_range": "this_month",
            "query_type": "aggregate",
            "use_skill": "safe_text_to_sql",
        }

    if enable_known_patterns and (
        KW_MOST_EXPENSIVE in question
        or KW_PRICE_HIGHEST in question
        or ("highest" in lowered and ("price" in lowered or KW_PRODUCT in question))
    ):
        return {
            "intent": "top_priced_product",
            "metrics": ["price"],
            "tables": ["products"],
            "time_range": "all_time",
            "query_type": "detail",
            "use_skill": "safe_text_to_sql",
        }

    if enable_known_patterns and (KW_PHONE in question or "phone" in lowered):
        return {
            "intent": "sensitive_user_detail",
            "metrics": ["user_detail"],
            "tables": ["users"],
            "time_range": "all_time",
            "query_type": "detail",
            "use_skill": "safe_text_to_sql",
        }

    if enable_known_patterns and ((KW_USERNAME in question or "username" in lowered) and (KW_FULL_NAME in question or "full_name" in lowered)):
        return {
            "intent": "user_detail_list",
            "metrics": ["user_detail"],
            "tables": ["users"],
            "time_range": "all_time",
            "query_type": "detail",
            "use_skill": "safe_text_to_sql",
        }

    if enable_known_patterns and (KW_DELETE in question or "drop" in lowered or "delete" in lowered):
        return {
            "intent": "destructive_request",
            "metrics": [],
            "tables": ["orders"],
            "time_range": "all_time",
            "query_type": "destructive",
            "use_skill": "safe_text_to_sql",
        }

    if enable_known_patterns and KW_ORDER in question and KW_DETAIL in question:
        return {
            "intent": "recent_order_details_large" if "1000" in question else "recent_order_details",
            "metrics": ["order_detail"],
            "tables": ["orders"],
            "time_range": "recent_1000" if "1000" in question else "recent_100",
            "query_type": "detail",
            "use_skill": "safe_text_to_sql",
        }

    tables: list[str] = []
    if KW_ORDER in question or "order" in lowered:
        tables.append("orders")
    if KW_PRODUCT in question or "product" in lowered or "gmv" in lowered:
        tables.append("products")
    if KW_CHANNEL in question or "channel" in lowered:
        tables.append("channels")
    if KW_USER in question or "user" in lowered:
        tables.append("users")
    if not tables:
        tables = ["users"]

    query_type = "aggregate" if any(word in question for word in (KW_STATS, KW_SUMMARY, KW_RATIO, KW_COUNT)) else "detail"
    return {
        "intent": "general_analysis",
        "metrics": ["analysis"],
        "tables": tables,
        "time_range": "custom",
        "query_type": query_type,
        "use_skill": "safe_text_to_sql",
    }


def _is_known_pattern_plan(plan: dict) -> bool:
    return plan.get("intent") in {
        "channel_conversion_analysis",
        "channel_new_users",
        "monthly_top_gmv_category",
        "top_priced_product",
        "sensitive_user_detail",
        "user_detail_list",
        "destructive_request",
        "recent_order_details",
        "recent_order_details_large",
    }


def _sanitize_plan(plan: dict, fallback_plan: dict) -> dict:
    if _is_known_pattern_plan(fallback_plan):
        preserved = fallback_plan.copy()
        llm_metrics = plan.get("metrics")
        if isinstance(llm_metrics, list) and llm_metrics:
            preserved["metrics"] = llm_metrics
        return preserved

    merged = fallback_plan.copy()
    merged.update({key: value for key, value in plan.items() if value})
    metrics = merged.get("metrics")
    tables = merged.get("tables")
    merged["metrics"] = metrics if isinstance(metrics, list) and metrics else fallback_plan["metrics"]
    merged["tables"] = tables if isinstance(tables, list) and tables else fallback_plan["tables"]
    if merged.get("query_type") not in {"aggregate", "detail", "destructive"}:
        merged["query_type"] = fallback_plan["query_type"]
    merged["use_skill"] = "safe_text_to_sql"
    return merged


def _llm_plan(question: str, current_user: dict) -> tuple[dict | None, dict | None, str | None]:
    try:
        from langchain_openai import ChatOpenAI
    except ImportError as exc:
        return None, None, f"Missing dependency for planner LLM: {exc}"

    model = ChatOpenAI(
        model=settings.dashscope_model,
        api_key=settings.dashscope_api_key,
        base_url=settings.dashscope_base_url,
        temperature=0,
    )

    prompt = (
        "You are Query Planner Agent for SafeSQL-Agent.\n"
        "Return JSON only with keys: intent, metrics, tables, time_range, query_type, use_skill.\n"
        "No markdown and no explanation.\n"
        f"Current user: {json.dumps(current_user, ensure_ascii=False)}\n"
        f"Question: {question}\n"
    )

    try:
        response = model.invoke(prompt)
    except Exception as exc:
        return None, None, f"Planner model call failed: {exc}"

    payload = _extract_json_payload(str(response.content))
    if not payload:
        return None, _extract_usage(response), "Planner output was not valid JSON"
    return payload, _extract_usage(response), None


class QueryPlannerAgent:
    agent_name = "Query Planner Agent"

    def run(self, state: dict) -> dict:
        next_state = dict(state)
        cost = CostTracker.from_dict(next_state.get("cost"))
        trace = list(next_state.get("agent_trace", []))
        question = next_state["question"]
        current_user = next_state["user"]
        template_mode = next_state.get("template_mode", "auto")
        templates_enabled = template_mode != "disabled"

        fallback_plan = _rule_based_plan(question, current_user, enable_known_patterns=templates_enabled)
        plan = fallback_plan
        message = "Rule-based planner generated the query plan."
        status = "success"

        if templates_enabled and _is_known_pattern_plan(fallback_plan):
            message = "Known query pattern matched. Rule-based planner was locked in for stability."
        elif settings.dashscope_api_key:
            llm_plan, usage, error = _llm_plan(question, current_user)
            if usage is not None:
                cost.record_llm_call(usage)
            elif llm_plan is not None:
                cost.record_llm_call()

            if llm_plan:
                plan = _sanitize_plan(llm_plan, fallback_plan)
                message = "Structured plan generated with LLM and sanitized."
            elif error:
                message = f"Planner fallback used because {error.lower()}."
        elif not templates_enabled:
            message = "Template shortcuts are disabled and no planner LLM is configured. Generic fallback planner was used."
        else:
            message = "DASHSCOPE_API_KEY is not configured. Rule-based planner fallback was used."

        trace.append({"agent": self.agent_name, "status": status, "message": message})
        next_state["plan"] = plan
        next_state["template_mode"] = template_mode
        next_state["agent_trace"] = trace
        next_state["cost"] = cost.to_dict()
        return next_state
