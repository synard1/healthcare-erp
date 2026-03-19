"""
Rate Limiting Dependencies
Provides global tenant-aware rate limiting that integrates with authentication.
"""
import logging
from fastapi import Request, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from typing import Optional, Tuple
import uuid

from app.core.config import settings
from app.core.rate_limiter import tenant_rate_limiter, ROLE_RATE_LIMITS
from app.core.dependencies import get_current_user_payload
from app.core.exceptions import InvalidCredentialsException

logger = logging.getLogger(__name__)


async def get_current_user_payload_optional(
    request: Request
) -> Optional[dict]:
    """
    Optional version of get_current_user_payload.

    Returns None if no valid authentication token present.
    Does not raise exceptions for missing/invalid tokens.
    """
    # Extract Authorization header
    authorization = request.headers.get("Authorization")
    if not authorization or not authorization.startswith("Bearer "):
        return None

    token = authorization.split(" ", 1)[1].strip()
    if not token:
        return None

    try:
        # Reuse existing logic from get_current_user_payload
        # We'll call it but catch any errors
        # Note: get_current_user_payload expects token as direct argument, not Depends
        # So we need to import and call it carefully
        from app.core.dependencies import get_current_user_payload as get_payload
        return await get_payload(token)
    except Exception as e:
        # Invalid token - treat as unauthenticated
        logger.debug(f"Optional auth failed: {e}")
        return None


async def global_rate_limit_dependency(
    request: Request,
    user_payload: Optional[dict] = Depends(get_current_user_payload_optional)
):
    """
    Global rate limiting dependency that applies tenant-aware limits.

    Combines authentication context with rate limiting:
    - Sets request.state.user from JWT payload if present
    - Delegates to TenantRateLimiter.limit() which extracts hospital_id/role
    - Handles rate limit checks and sets headers info

    Args:
        request: FastAPI request
        user_payload: Optional decoded JWT payload

    Raises:
        HTTPException 429 if rate limit exceeded
    """
    # Set user on request.state for TenantRateLimiter to find
    # This is needed because we're using get_current_user_payload_optional which returns
    # the payload but doesn't set request.state.user (unlike the main auth middleware)
    if user_payload:
        request.state.user = user_payload

    # Use the TenantRateLimiter's built-in dependency
    rate_limit_dependency = tenant_rate_limiter.limit()
    await rate_limit_dependency(request)
