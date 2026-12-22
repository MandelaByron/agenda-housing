"""API v1 router aggregation."""
# ruff: noqa: I001 - Imports structured for Jinja2 template conditionals

from fastapi import APIRouter

from app.api.routes.v1 import health
from app.api.routes.v1 import admin_users, auth, users
from app.api.routes.v1 import sessions
from app.api.routes.v1 import files
from app.api.routes.v1 import contact
from app.api.routes.v1 import admin_stats
from app.api.routes.v1 import ingestion

v1_router = APIRouter()

v1_router.include_router(health.router, tags=["health"])

v1_router.include_router(auth.router, prefix="/auth", tags=["auth"])
v1_router.include_router(users.router, prefix="/users", tags=["users"])

v1_router.include_router(sessions.router, prefix="/sessions", tags=["sessions"])

v1_router.include_router(files.router, tags=["files"])

v1_router.include_router(admin_users.router, prefix="/admin/users", tags=["admin:users"])
v1_router.include_router(contact.router, tags=["contact"])
v1_router.include_router(admin_stats.router, prefix="/admin", tags=["admin:stats"])
v1_router.include_router(ingestion.router, prefix="/ingestion", tags=["ingestion"])
