from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.modules.approval.api import router as approval_router
from app.modules.audit.api import router as audit_router
from app.modules.auth.api import router as auth_router
from app.modules.health.api import router as health_router
from app.modules.query.api import router as query_router
from app.modules.skills.api import router as skills_router
from app.modules.sql_check.api import router as sql_check_router


app = FastAPI(
    title="SafeSQL-Agent Backend",
    version="0.1.0",
    description="Stage 1 backend skeleton for SafeSQL-Agent.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(health_router, prefix="/api", tags=["health"])
app.include_router(approval_router, prefix="/api", tags=["approval"])
app.include_router(query_router, prefix="/api/query", tags=["query"])
app.include_router(skills_router, prefix="/api/skills", tags=["skills"])
app.include_router(sql_check_router, prefix="/api/sql", tags=["sql"])
app.include_router(audit_router, prefix="/api/audit", tags=["audit"])


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": "SafeSQL-Agent",
        "status": "ok",
        "environment": settings.app_env,
    }
