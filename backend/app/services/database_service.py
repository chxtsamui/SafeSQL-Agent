from app.db.mysql import execute_select, fetch_all, get_table_columns
from app.security.sql_guard import check_forbidden_keywords, check_select_only, check_select_star


def _extract_table_name(row: dict) -> str:
    if not row:
        return ""
    return str(next(iter(row.values())))


def _validate_readonly_sql(sql: str) -> tuple[bool, str | None]:
    is_select_only, select_reason = check_select_only(sql)
    if not is_select_only:
        return False, select_reason

    is_keyword_safe, keyword_reason = check_forbidden_keywords(sql)
    if not is_keyword_safe:
        return False, keyword_reason

    is_star_safe, star_reason = check_select_star(sql)
    if not is_star_safe:
        return False, star_reason

    return True, None


def get_schema(table_names: list[str] | None = None) -> dict:
    if table_names:
        schema = {}
        for table_name in table_names:
            schema[table_name] = get_table_columns(table_name)
        return {"schema": schema}

    tables = [_extract_table_name(row) for row in fetch_all("SHOW TABLES")]
    schema = {}
    for table_name in tables:
        schema[table_name] = get_table_columns(table_name)
    return {"schema": schema}


def explain_sql(sql: str) -> dict:
    is_valid, error = _validate_readonly_sql(sql)
    if not is_valid:
        raise ValueError(error or "SQL is not allowed")

    explain_rows = fetch_all(f"EXPLAIN {sql}")
    return {"explain": explain_rows}


def dry_run_sql(sql: str) -> dict:
    is_valid, error = _validate_readonly_sql(sql)
    if not is_valid:
        raise ValueError(error or "SQL is not allowed")

    explain_rows = fetch_all(f"EXPLAIN {sql}")
    return {
        "valid": True,
        "message": "Dry run passed for read-only SQL.",
        "explain": explain_rows,
    }


def execute_readonly_sql(sql: str) -> dict:
    is_valid, error = _validate_readonly_sql(sql)
    if not is_valid:
        raise ValueError(error or "SQL is not allowed")

    rows = execute_select(sql)
    return {
        "rows": rows,
        "row_count": len(rows),
    }
