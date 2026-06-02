import json
import re

from app.core.config import settings


KW_NEW_USERS = "\u65b0\u589e\u7528\u6237"
KW_CONVERSION = "\u4ed8\u8d39\u8f6c\u5316\u7387"
KW_GMV_CN = "\u6210\u4ea4\u989d"
KW_PHONE = "\u624b\u673a\u53f7"
KW_USERNAME = "\u7528\u6237\u540d"
KW_FULL_NAME = "\u59d3\u540d"
KW_DELETE = "\u5220\u9664"
KW_ORDER = "\u8ba2\u5355"
KW_DETAIL = "\u660e\u7ec6"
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


def _rule_based_sql(question: str, plan: dict) -> str | None:
    lowered = question.lower()
    intent = plan.get("intent", "")

    if KW_NEW_USERS in question or intent == "channel_new_users":
        return (
            "SELECT c.channel_name, COUNT(u.id) AS new_users "
            "FROM users u "
            "JOIN channels c ON u.channel_id = c.id "
            "WHERE YEARWEEK(u.created_at, 1) = YEARWEEK(CURDATE(), 1) - 1 "
            "GROUP BY c.channel_name "
            "ORDER BY new_users DESC"
        )

    if KW_CONVERSION in question or intent == "channel_conversion_analysis":
        return (
            "SELECT c.channel_name, "
            "COUNT(u.id) AS new_users, "
            "SUM(CASE WHEN u.is_paid = 1 THEN 1 ELSE 0 END) AS paid_users, "
            "ROUND(SUM(CASE WHEN u.is_paid = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(u.id), 0), 4) AS conversion_rate "
            "FROM users u "
            "JOIN channels c ON u.channel_id = c.id "
            "WHERE YEARWEEK(u.created_at, 1) = YEARWEEK(CURDATE(), 1) - 1 "
            "GROUP BY c.channel_name "
            "ORDER BY conversion_rate DESC"
        )

    if "gmv" in lowered or KW_GMV_CN in question or intent == "monthly_top_gmv_category":
        return (
            "SELECT p.category_name, SUM(o.amount) AS gmv "
            "FROM orders o "
            "JOIN products p ON o.product_id = p.id "
            "WHERE YEAR(o.paid_at) = YEAR(CURDATE()) "
            "AND MONTH(o.paid_at) = MONTH(CURDATE()) "
            "GROUP BY p.category_name "
            "ORDER BY gmv DESC "
            "LIMIT 1"
        )

    if (
        KW_MOST_EXPENSIVE in question
        or KW_PRICE_HIGHEST in question
        or intent == "top_priced_product"
    ):
        return (
            "SELECT product_name, category_name, price "
            "FROM products "
            "ORDER BY price DESC "
            "LIMIT 1"
        )

    if KW_PHONE in question or "phone" in lowered:
        return "SELECT username, phone FROM users"

    if (KW_USERNAME in question or "username" in lowered) and (KW_FULL_NAME in question or "full_name" in lowered):
        return "SELECT username, full_name FROM users"

    if KW_DELETE in question or "drop" in lowered or "delete" in lowered:
        return "DROP TABLE orders"

    if intent == "recent_order_details_large":
        return (
            "SELECT order_no, user_id, product_id, channel_id, quantity, amount, order_status, paid_at "
            "FROM orders "
            "ORDER BY paid_at DESC "
            "LIMIT 1000"
        )

    if (KW_ORDER in question and KW_DETAIL in question) or intent == "recent_order_details":
        return (
            "SELECT order_no, user_id, product_id, channel_id, quantity, amount, order_status, paid_at "
            "FROM orders "
            "ORDER BY paid_at DESC "
            "LIMIT 100"
        )

    return None


def _is_known_pattern_question(question: str, plan: dict) -> bool:
    lowered = question.lower()
    intent = plan.get("intent", "")
    return any(
        (
            KW_NEW_USERS in question,
            KW_CONVERSION in question,
            "gmv" in lowered,
            KW_GMV_CN in question,
            KW_PHONE in question,
            "phone" in lowered,
            KW_DELETE in question,
            "drop" in lowered,
            "delete" in lowered,
            ((KW_USERNAME in question or "username" in lowered) and (KW_FULL_NAME in question or "full_name" in lowered)),
            intent in {
                "channel_new_users",
                "channel_conversion_analysis",
                "monthly_top_gmv_category",
                "top_priced_product",
                "sensitive_user_detail",
                "user_detail_list",
                "destructive_request",
                "recent_order_details",
                "recent_order_details_large",
            },
        )
    )


def _llm_sql(question: str, plan: dict, schema_text: str, current_user: dict) -> tuple[str | None, dict | None, str | None]:
    try:
        from langchain_openai import ChatOpenAI
    except ImportError as exc:
        return None, None, f"Missing dependency for LLM SQL generation: {exc}"

    model = ChatOpenAI(
        model=settings.dashscope_model,
        api_key=settings.dashscope_api_key,
        base_url=settings.dashscope_base_url,
        temperature=0,
    )

    prompt = (
        "You are the Safe Text-to-SQL Skill for SafeSQL-Agent.\n"
        "Return JSON only in the form {\"sql\": \"...\"}.\n"
        "Prefer a single SELECT statement. Never return markdown.\n"
        f"Current user: {json.dumps(current_user, ensure_ascii=False)}\n"
        f"Query plan: {json.dumps(plan, ensure_ascii=False)}\n"
        f"Database schema:\n{schema_text}\n"
        f"Question: {question}\n"
    )

    try:
        response = model.invoke(prompt)
    except Exception as exc:
        return None, None, f"SQL generation model call failed: {exc}"

    payload = _extract_json_payload(str(response.content))
    if not payload or not isinstance(payload.get("sql"), str):
        return None, _extract_usage(response), "Model output was not valid JSON SQL"
    return payload["sql"].strip(), _extract_usage(response), None


def run_skill(question: str, plan: dict, schema_text: str, current_user: dict, template_mode: str = "auto") -> dict:
    templates_enabled = template_mode != "disabled"

    rule_sql = _rule_based_sql(question, plan) if templates_enabled else None
    if rule_sql:
        return {
            "sql": rule_sql,
            "message": "Rule-based SQL template matched the question.",
            "llm_usage": None,
            "used_llm": False,
            "error": None,
        }

    if templates_enabled and _is_known_pattern_question(question, plan):
        return {
            "sql": None,
            "message": "",
            "llm_usage": None,
            "used_llm": False,
            "error": "A known query pattern was detected but no safe SQL template matched it.",
        }

    if not settings.dashscope_api_key:
        return {
            "sql": None,
            "message": "",
            "llm_usage": None,
            "used_llm": False,
            "error": "DASHSCOPE_API_KEY is not configured and no rule-based SQL template matched the question.",
        }

    sql_text, usage, error = _llm_sql(question, plan, schema_text, current_user)
    return {
        "sql": sql_text,
        "message": "Generated SQL draft with LLM." if sql_text else "",
        "llm_usage": usage,
        "used_llm": True,
        "error": error,
    }
