"""API v1 router aggregation."""
# ruff: noqa: I001 - Imports structured for Jinja2 template conditionals

from fastapi import APIRouter

from app.api.routes.v1 import health
from app.api.routes.v1 import ingestion
from app.api.routes.v1 import keywords
from app.api.routes.v1 import sources
from app.api.routes.v1 import agenda_documents

v1_router = APIRouter()

v1_router.include_router(health.router, tags=["health"])
v1_router.include_router(ingestion.router, prefix="/ingestion", tags=["ingestion"])
v1_router.include_router(keywords.router, prefix="/keywords", tags=["keywords"])
v1_router.include_router(sources.router, prefix="/sources", tags=["sources"])
v1_router.include_router(agenda_documents.router, prefix="/agenda-documents", tags=["agenda-documents"])
