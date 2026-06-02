import re

from app.security.policy import (
    AGGREGATE_FUNCTIONS,
    DETAIL_FIELDS,
    FORBIDDEN_KEYWORDS,
    IDENTITY_FIELDS,
    LOW_RISK_DETAIL_FIELDS,
    LOW_RISK_DETAIL_TABLES,
    SENSITIVE_FIELDS,
)


def _normalize_sql(sql: str) -> str:
    return re.sub(r"\s+", " ", sql.strip()).strip()


def _strip_trailing_semicolon(sql: str) -> str:
    return sql.strip().rstrip(";").strip()


def _extract_select_clause(sql: str) -> str:
    match = re.search(r"select\s+(.*?)\s+from\s", sql, flags=re.IGNORECASE | re.DOTALL)
    return match.group(1) if match else ""


def _extract_table_names(sql: str) -> set[str]:
    matches = re.findall(r"\b(?:from|join)\s+([a-zA-Z_][\w]*)", sql, flags=re.IGNORECASE)
    return {match.lower() for match in matches}


def _extract_limit_value(sql: str) -> int | None:
    match = re.search(r"\blimit\s+(\d+)\b", sql, flags=re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1))


def _split_select_columns(select_clause: str) -> list[str]:
    columns: list[str] = []
    current: list[str] = []
    depth = 0

    for char in select_clause:
        if char == "(":
            depth += 1
        elif char == ")" and depth > 0:
            depth -= 1

        if char == "," and depth == 0:
            column = "".join(current).strip()
            if column:
                columns.append(column)
            current = []
            continue

        current.append(char)

    final_column = "".join(current).strip()
    if final_column:
        columns.append(final_column)
    return columns


def _normalize_column_name(column_expression: str) -> str | None:
    expr = column_expression.strip()
    expr = re.sub(r"\s+as\s+\w+$", "", expr, flags=re.IGNORECASE)

    if "." in expr:
        expr = expr.split(".")[-1]

    expr = expr.strip("`\" ")
    if re.fullmatch(r"[a-zA-Z_][\w]*", expr):
        return expr.lower()
    return None


def _extract_selected_fields(sql: str) -> set[str]:
    select_clause = _extract_select_clause(sql)
    if not select_clause:
        return set()

    fields: set[str] = set()
    for column in _split_select_columns(select_clause):
        normalized = _normalize_column_name(column)
        if normalized:
            fields.add(normalized)
    return fields


def _is_aggregate_query(sql: str) -> bool:
    lowered = sql.lower()
    return " group by " in lowered or any(func in lowered for func in AGGREGATE_FUNCTIONS)


def _is_detail_query(sql: str) -> bool:
    select_clause = _extract_select_clause(sql).lower()
    if not _is_aggregate_query(sql):
        return True
    return any(re.search(rf"\b{field}\b", select_clause) for field in DETAIL_FIELDS)


def _is_low_risk_detail_query(sql: str, role: str) -> bool:
    if role not in {"business_analyst", "data_admin"}:
        return False

    tables = _extract_table_names(sql)
    if not tables or not tables.issubset(LOW_RISK_DETAIL_TABLES):
        return False

    if len(tables) > 1:
        return False

    selected_fields = _extract_selected_fields(sql)
    if not selected_fields:
        return False

    if any(field in IDENTITY_FIELDS for field in selected_fields):
        return False

    if not selected_fields.issubset(LOW_RISK_DETAIL_FIELDS):
        return False

    limit_value = _extract_limit_value(sql)
    if limit_value is None or limit_value > 100:
        return False

    return True


def _build_medium_detail_reason(sql: str) -> str:
    selected_fields = _extract_selected_fields(sql)
    tables = _extract_table_names(sql)
    limit_value = _extract_limit_value(sql)

    if any(field in IDENTITY_FIELDS for field in selected_fields):
        return "Identity-bearing detail query detected. Approval is required before execution."
    if limit_value is None:
        return "Detail query has no LIMIT. Approval is required before execution."
    if limit_value > 100:
        return "Large-range detail query detected. Approval is required before execution."
    if len(tables) > 1:
        return "Multi-table detail query detected. Approval is required before execution."
    return "Detail query detected. Approval is required before execution."


def check_forbidden_keywords(sql: str) -> tuple[bool, str | None]:
    lowered = _normalize_sql(sql).lower()
    for keyword in FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{keyword}\b", lowered):
            return False, f"Forbidden keyword detected: {keyword.upper()}"
    return True, None


def check_select_only(sql: str) -> tuple[bool, str | None]:
    normalized = _normalize_sql(sql)
    stripped = _strip_trailing_semicolon(normalized)
    if ";" in stripped:
        return False, "Multiple SQL statements are not allowed"
    if not re.match(r"^select\b", stripped, flags=re.IGNORECASE):
        return False, "Only SELECT statements are allowed"
    return True, None


def check_select_star(sql: str) -> tuple[bool, str | None]:
    normalized = _normalize_sql(sql)
    if re.search(r"select\s+\*", normalized, flags=re.IGNORECASE):
        return False, "SELECT * is not allowed"
    if re.search(r",\s*\*", normalized, flags=re.IGNORECASE):
        return False, "Wildcard column selection is not allowed"
    return True, None


def check_sensitive_fields(sql: str, role: str) -> tuple[bool, list[str], str | None]:
    del role
    lowered = _normalize_sql(sql).lower()
    matched_fields = [field for field in SENSITIVE_FIELDS if re.search(rf"\b{field}\b", lowered)]
    if matched_fields:
        return False, matched_fields, f"Sensitive fields are not allowed: {', '.join(matched_fields)}"
    return True, [], None


def check_limit(sql: str) -> bool:
    lowered = _normalize_sql(sql).lower()
    return bool(re.search(r"\blimit\s+\d+\b", lowered))


def auto_add_limit(sql: str) -> str:
    normalized = _strip_trailing_semicolon(_normalize_sql(sql))
    if check_limit(normalized):
        return normalized
    return f"{normalized} LIMIT 100"


def check_aggregate_only(sql: str, role: str) -> tuple[bool, str | None]:
    if role != "intern":
        return True, None
    if _is_detail_query(sql):
        return False, "intern users can only query aggregate data"
    return True, None


def classify_risk(sql: str, role: str) -> dict:
    normalized_sql = _strip_trailing_semicolon(_normalize_sql(sql))

    is_select_only, select_only_reason = check_select_only(normalized_sql)
    if not is_select_only:
        return {
            "allowed": False,
            "risk_level": "high",
            "need_approval": False,
            "reason": select_only_reason,
            "suggestion": "Rewrite the SQL as a single read-only SELECT statement.",
            "final_sql": None,
        }

    is_keyword_safe, keyword_reason = check_forbidden_keywords(normalized_sql)
    if not is_keyword_safe:
        return {
            "allowed": False,
            "risk_level": "high",
            "need_approval": False,
            "reason": keyword_reason,
            "suggestion": "Remove all write or destructive keywords from the SQL.",
            "final_sql": None,
        }

    is_star_safe, star_reason = check_select_star(normalized_sql)
    if not is_star_safe:
        return {
            "allowed": False,
            "risk_level": "high",
            "need_approval": False,
            "reason": star_reason,
            "suggestion": "List explicit columns instead of using SELECT *.",
            "final_sql": None,
        }

    is_sensitive_safe, matched_fields, sensitive_reason = check_sensitive_fields(normalized_sql, role)
    if not is_sensitive_safe:
        return {
            "allowed": False,
            "risk_level": "high",
            "need_approval": False,
            "reason": sensitive_reason,
            "suggestion": f"Remove sensitive fields from the query: {', '.join(matched_fields)}.",
            "final_sql": None,
        }

    is_role_safe, role_reason = check_aggregate_only(normalized_sql, role)
    if not is_role_safe:
        return {
            "allowed": False,
            "risk_level": "high",
            "need_approval": False,
            "reason": role_reason,
            "suggestion": "Use aggregate functions such as COUNT, SUM, AVG with grouped results.",
            "final_sql": None,
        }

    if _is_detail_query(normalized_sql):
        final_sql = auto_add_limit(normalized_sql)
        limit_added = final_sql != normalized_sql
        if _is_low_risk_detail_query(final_sql, role):
            return {
                "allowed": True,
                "risk_level": "low",
                "need_approval": False,
                "reason": "Controlled detail query passed low-risk checks.",
                "suggestion": "The query can proceed because it is a scoped read-only detail query.",
                "final_sql": final_sql,
            }
        return {
            "allowed": True,
            "risk_level": "medium",
            "need_approval": True,
            "reason": _build_medium_detail_reason(normalized_sql),
            "suggestion": (
                "Keep the query scoped to necessary columns and row count."
                if not limit_added
                else "A default LIMIT 100 was added to reduce the row scope."
            ),
            "final_sql": final_sql,
        }

    return {
        "allowed": True,
        "risk_level": "low",
        "need_approval": False,
        "reason": "Aggregate read-only query passed all SQL Guard checks.",
        "suggestion": "The query can proceed as a low-risk read-only SQL.",
        "final_sql": normalized_sql,
    }
