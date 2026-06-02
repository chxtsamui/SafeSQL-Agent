from fastapi import APIRouter, Depends

from app.core.auth import get_current_user
from app.mcp_clients.audit_skill_client import AuditSkillMCPClient
from app.services import audit_skill_service


router = APIRouter()


@router.get("")
def list_skills(current_user: dict = Depends(get_current_user)) -> dict:
    client = AuditSkillMCPClient()
    mcp_result = client.list_skills()
    if mcp_result.get("ok"):
        return mcp_result.get("data", {"items": []})
    return audit_skill_service.list_skills()
