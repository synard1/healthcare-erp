"""
Routers Package - API router aggregation

This package exposes routers from various domains as thin wrappers.
This allows domain routers to stay in their domain packages while
being importable via app.routers structure.
"""

from app.routers.auth import router as auth_router
from app.routers.database_health import router as database_health_router

__all__ = [
    "auth_router",
    "database_health_router",
]
