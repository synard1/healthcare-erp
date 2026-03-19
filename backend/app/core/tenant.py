"""
Tenant Context Management using contextvars.

Provides thread-safe (actually context-safe) storage of the current tenant ID
for the duration of a single request. All database operations can query
TenantContext.get_current_tenant() to enforce multi-tenant isolation.
"""
import contextvars
from typing import Optional
from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import logging

logger = logging.getLogger(__name__)

# contextvars provide isolation across async tasks and threads
# Default is None - no tenant set
_tenant_context: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("tenant_id", default=None)


class TenantContext:
    """
    Manages the current tenant (hospital) context for the request lifecycle.

    Uses contextvars for proper isolation in async FastAPI applications.
    All database queries should filter by the current tenant ID.
    """

    @staticmethod
    def set(tenant_id: str) -> None:
        """
        Set the current tenant ID for this context.

        Args:
            tenant_id: UUID string of the hospital/tenant
        """
        _tenant_context.set(tenant_id)
        logger.debug(f"TenantContext: Set tenant_id={tenant_id}")

    @staticmethod
    def get() -> str:
        """
        Get the current tenant ID.

        Returns:
            The tenant ID as a string

        Raises:
            HTTPException: 401 if no tenant has been set (unauthenticated or missing context)
        """
        tenant_id = _tenant_context.get()
        if tenant_id is None:
            logger.warning("TenantContext: Attempted to get tenant_id but none is set")
            raise HTTPException(
                status_code=401,
                detail="Tenant context required. Please authenticate."
            )
        return tenant_id

    @staticmethod
    def get_optional() -> Optional[str]:
        """
        Get the current tenant ID if set, otherwise return None.

        Returns:
            The tenant ID as a string, or None if not set
        """
        return _tenant_context.get()

    @staticmethod
    def clear() -> None:
        """Clear the tenant context (useful for testing or request cleanup)."""
        _tenant_context.set(None)
        logger.debug("TenantContext: Cleared tenant_id")


def get_current_tenant() -> str:
    """
    Convenience function to retrieve current tenant ID.

    Used by database event listeners and other infrastructure code
    to enforce tenant isolation.

    Returns:
        Current tenant ID string

    Raises:
        HTTPException: 401 if tenant not set
    """
    return TenantContext.get()
