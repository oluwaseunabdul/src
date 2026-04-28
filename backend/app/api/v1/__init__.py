"""
API v1 Router - Aggregates all v1 API endpoints.
"""

from fastapi import APIRouter

# Import route modules (to be implemented)
# from app.api.v1 import search, trends, pico, workspaces, export, auth

api_router = APIRouter()

# Placeholder routes to prevent import errors during scaffolding
@api_router.get("/health")
async def api_health():
    """API health check."""
    return {"status": "ok", "version": "v1"}

# Include route modules when implemented
# api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
# api_router.include_router(search.router, prefix="/search", tags=["Search"])
# api_router.include_router(trends.router, prefix="/trends", tags=["Trend Analysis"])
# api_router.include_router(pico.router, prefix="/pico", tags=["PICO Builder"])
# api_router.include_router(workspaces.router, prefix="/workspaces", tags=["Workspaces"])
# api_router.include_router(export.router, prefix="/export", tags=["Export"])
