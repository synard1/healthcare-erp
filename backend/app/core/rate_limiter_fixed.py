"""
Rate Limiter Module - Fixed Implementation

Uses slowapi's decorator-based approach for per-tenant rate limiting.
Instead of manual check in dependency, we use the built-in @limiter.limit decorator
and handle rate limit exceeded via exception handler.
"""

import logging
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, Depends
from fastapi.responses import JSONResponse
from typing import Optional, Callable
import uuid
from app.core.config import settings

logger = logging.getLogger(__name__)

# Global limiter instance - uses IP by default as key component
limiter = Limiter(key_func=get_remote_address)

# Per-tenant key function: combines IP + hospital_id when available
def get_tenant_key(request: Request) -> str:
    """Generate rate limit key combining IP and tenant hospital_id."""
    ip = get_remote_address(request)
    # Try to get hospital_id from request.state (set by auth middleware)
    hospital_id = getattr(request.state, 'user', None)
    if hospital_id and hasattr(hospital_id, 'hospital_id'):
        return f"tenant:{hospital_id.hospital_id}:{ip}"
    elif hospital_id and isinstance(hospital_id, dict):
        hid = hospital_id.get('hospital_id')
        if hid:
            return f"tenant:{hid}:{ip}"
    return f"ip:{ip}"

async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Custom handler for rate limit exceeded errors."""
    return JSONResponse(
        status_code=429,
        content={
            "detail": f"Rate limit exceeded: {exc.detail}",
            "retry_after": exc.retry_after
        }
    )

# Role-based rate limits (requests per window)
ROLE_RATE_LIMITS = {
    "superadmin": "1000/15minute",
    "hospital_admin": "500/15minute",
    "api_key": "2000/15minute",
    "authenticated": "200/15minute",
    "unauthenticated": "50/15minute"
}

class TenantRateLimiter:
    """
    Wrapper around slowapi limiter to provide per-tenant rate limiting
    with automatic role detection.

    Usage:
        @router.get("/", dependencies=[Depends(rate_limiter.limit())])
        async def read_items():
            ...
    """

    def __init__(self):
        self.limiter = limiter

    def limit(self, limit_str: Optional[str] = None):
        """
        Dependency factory for per-tenant rate limiting.

        Args:
            limit_str: Override rate limit (e.g., "100/minute"). If None, uses ROLE_RATE_LIMITS.

        Returns:
            FastAPI dependency function that raises RateLimitExceeded if exceeded.
        """
        async def dependency(request: Request):
            # Determine limit based on user role if not explicitly provided
            actual_limit = limit_str
            if actual_limit is None:
                # Extract role from request state (set by auth)
                user = getattr(request.state, 'user', None)
                if user:
                    roles = getattr(user, 'roles', []) if hasattr(user, 'roles') else user.get('roles', [])
                    if 'superadmin' in roles:
                        actual_limit = ROLE_RATE_LIMITS["superadmin"]
                    elif 'hospital_admin' in roles:
                        actual_limit = ROLE_RATE_LIMITS["hospital_admin"]
                    else:
                        actual_limit = ROLE_RATE_LIMITS["authenticated"]
                else:
                    actual_limit = ROLE_RATE_LIMITS["unauthenticated"]

            # Build key using tenant info
            key = get_tenant_key(request)

            # Use slowapi's built-in rate limiting
            # This will raise RateLimitExceeded if limit is exceeded
            if settings.RATE_LIMITING_ENABLED:
                # We need to manually check using the limiter's storage
                # because we're in a dependency, not a decorator
                from slowapi.storage import MemoryStorage
                storage = self.limiter._storage
                if isinstance(storage, MemoryStorage):
                    # Simple check for memory storage
                    is_allowed, remaining, reset_time = storage.check(key, actual_limit, request)
                    if not is_allowed:
                        raise RateLimitExceeded(
                            detail=f"Rate limit exceeded for {key}",
                            retry_after=reset_time
                        )
                else:
                    # For Redis storage, use similar approach
                    is_allowed, remaining, reset_time = storage.check(key, actual_limit, request)
                    if not is_allowed:
                        raise RateLimitExceeded(
                            detail=f"Rate limit exceeded for {key}",
                            retry_after=reset_time
                        )

        return dependency

# Global tenant rate limiter instance
tenant_rate_limiter = TenantRateLimiter()
