import re

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.security.sql_guard import check_forbidden_keywords, check_select_only


engine = create_engine(
    settings.mysql_url,
    pool_pre_ping=True,
    future=True,
)


def check_mysql_connection() -> tuple[bool, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "MySQL connection ok"
    except SQLAlchemyError as exc:
        return False, str(exc)


def fetch_all(query: str, params: dict | None = None) -> list[dict]:
    with engine.connect() as connection:
        result = connection.execute(text(query), params or {})
        return [dict(row) for row in result.mappings().all()]


def fetch_one(query: str, params: dict | None = None) -> dict | None:
    with engine.connect() as connection:
        result = connection.execute(text(query), params or {})
        row = result.mappings().first()
        return dict(row) if row else None


def execute_write(query: str, params: dict | None = None) -> None:
    with engine.begin() as connection:
        connection.execute(text(query), params or {})


def execute_select(query: str, params: dict | None = None) -> list[dict]:
    is_select_only, select_reason = check_select_only(query)
    if not is_select_only:
        raise ValueError(select_reason or "Only SELECT statements are allowed")

    is_keyword_safe, keyword_reason = check_forbidden_keywords(query)
    if not is_keyword_safe:
        raise ValueError(keyword_reason or "Forbidden keyword detected")

    return fetch_all(query, params)


def get_table_columns(table_name: str) -> list[str]:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table_name):
        raise ValueError(f"Unsafe table name: {table_name}")

    rows = fetch_all(f"SHOW COLUMNS FROM {table_name}")
    return [row["Field"] for row in rows]


def get_schema_snapshot(table_names: list[str]) -> dict[str, list[str]]:
    return {table_name: get_table_columns(table_name) for table_name in table_names}


def format_schema_text(schema_snapshot: dict[str, list[str]]) -> str:
    lines: list[str] = []
    for table_name, columns in schema_snapshot.items():
        lines.append(f"{table_name}({', '.join(columns)})")
    return "\n".join(lines)
