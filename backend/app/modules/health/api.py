from fastapi import APIRouter

from app.core.config import settings
from app.db.mysql import check_mysql_connection


router = APIRouter()


@router.get("/health")
def health() -> dict:
    db_ok, db_message = check_mysql_connection()
    return {
        "status": "ok",
        "service": settings.app_name,
        "database": {
            "configured_database": settings.mysql_database,
            "connected": db_ok,
            "message": db_message,
        },
    }
