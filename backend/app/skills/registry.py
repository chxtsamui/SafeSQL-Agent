from app.skills.business_report.run import run_skill as run_business_report_skill
from app.skills.safe_text_to_sql.run import run_skill as run_safe_text_to_sql_skill


SKILL_REGISTRY = {
    "safe_text_to_sql": {
        "name": "Safe Text-to-SQL Skill",
        "description": "Generate a SQL draft from a business question and query plan.",
        "runner": run_safe_text_to_sql_skill,
    },
    "business_report": {
        "name": "Business Report Skill",
        "description": "Generate a business-facing report from query results.",
        "runner": run_business_report_skill,
    },
}


def get_skill(skill_name: str) -> dict:
    if skill_name not in SKILL_REGISTRY:
        raise KeyError(f"Skill not found: {skill_name}")
    return SKILL_REGISTRY[skill_name]


def list_skills() -> list[dict]:
    return list(SKILL_REGISTRY.values())
