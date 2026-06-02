import json
from numbers import Number

from app.core.config import settings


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


def _json_safe(value):
    if isinstance(value, Number):
        return float(value)
    return str(value)


def _build_summary(rows: list[dict]) -> dict:
    summary = {
        "row_count": len(rows),
        "columns": list(rows[0].keys()) if rows else [],
        "numeric_summary": {},
        "preview": [],
    }

    if not rows:
        return summary

    preview_rows = rows[:3]
    summary["preview"] = [
        {key: _json_safe(value) for key, value in row.items()}
        for row in preview_rows
    ]

    numeric_columns: dict[str, list[float]] = {}
    for row in rows:
        for key, value in row.items():
            if isinstance(value, Number):
                numeric_columns.setdefault(key, []).append(float(value))

    for key, values in numeric_columns.items():
        if not values:
            continue
        summary["numeric_summary"][key] = {
            "min": min(values),
            "max": max(values),
            "sum": round(sum(values), 4),
        }

    return summary


def _fallback_report(question: str, sql: str | None, summary: dict, status: str) -> str:
    if status == "pending_approval":
        return "SQL 草稿已通过基础安全检查，但在执行前仍需要管理员审批。"
    if status == "rejected":
        return "该请求被 SQL Guard 拒绝，因为它违反了当前的只读策略或数据敏感性规则。"
    if status == "failed":
        return "本次工作流未能完成请求，请检查错误信息后重试。"
    if summary["row_count"] == 0:
        return f"问题“{question}”本次没有返回任何数据。SQL：{sql or 'N/A'}。"

    top_line = ""
    if summary["preview"]:
        top_line = f" 示例首行数据：{json.dumps(summary['preview'][0], ensure_ascii=False)}。"

    return f"本次查询共返回 {summary['row_count']} 行数据，字段包括 {summary['columns']}。{top_line}"


def _llm_report(question: str, sql: str | None, plan: dict, summary: dict, rows: list[dict]) -> tuple[str | None, dict | None, str | None]:
    try:
        from langchain_openai import ChatOpenAI
    except ImportError as exc:
        return None, None, f"Missing dependency for report generation: {exc}"

    model = ChatOpenAI(
        model=settings.dashscope_model,
        api_key=settings.dashscope_api_key,
        base_url=settings.dashscope_base_url,
        temperature=0.2,
    )

    prompt = (
        "你是 SafeSQL-Agent 的 Business Report Skill。\n"
        "请基于提供的 SQL 查询结果，生成一段简洁、专业、适合业务人员阅读的中文报告。\n"
        "要求：\n"
        "1. 全文使用简体中文。\n"
        "2. 优先总结关键指标、排序结果、异常点和业务含义。\n"
        "3. 如果数据为空，请明确说明暂无结果。\n"
        "4. 不要输出 Markdown 标题，只输出自然语言正文。\n"
        f"问题：{question}\n"
        f"计划：{json.dumps(plan, ensure_ascii=False)}\n"
        f"SQL：{sql or 'N/A'}\n"
        f"摘要：{json.dumps(summary, ensure_ascii=False)}\n"
        f"结果样本：{json.dumps([{k: _json_safe(v) for k, v in row.items()} for row in rows[:10]], ensure_ascii=False)}\n"
    )

    try:
        response = model.invoke(prompt)
    except Exception as exc:
        return None, None, f"Report model call failed: {exc}"

    return str(response.content).strip(), _extract_usage(response), None


def run_skill(question: str, sql: str | None, plan: dict, query_result: list[dict], status: str) -> dict:
    summary = _build_summary(query_result)

    if status != "success":
        return {
            "report": _fallback_report(question, sql, summary, status),
            "summary": summary,
            "llm_usage": None,
            "used_llm": False,
            "error": None,
        }

    if not settings.dashscope_api_key:
        return {
            "report": _fallback_report(question, sql, summary, status),
            "summary": summary,
            "llm_usage": None,
            "used_llm": False,
            "error": None,
        }

    report_text, usage, error = _llm_report(question, sql, plan, summary, query_result)
    if error or not report_text:
        return {
            "report": _fallback_report(question, sql, summary, status),
            "summary": summary,
            "llm_usage": usage,
            "used_llm": bool(usage),
            "error": error,
        }

    return {
        "report": report_text,
        "summary": summary,
        "llm_usage": usage,
        "used_llm": True,
        "error": None,
    }
