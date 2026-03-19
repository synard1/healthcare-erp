import logging
import logging
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from fastapi.responses import JSONResponse
from typing import Optional, Callable, Annotated, Tuple
import uuid
from app.core.config import settings

logger = logging.getLogger(__name__)

logger = logging.getLogger(__name__)


limiter = Limiter(key_func=get_remote_address)


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Custom handler for rate limit exceeded errors."""
    return JSONResponse(
        status_code=429,
        content={
            "detail": f"Rate limit exceeded: {exc.detail}",
            "retry_after": exc.retry_after
        }
    )


def get_client_ip(request: Request) -> str:
    """Get client IP address from request."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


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
    Rate limiter that combines IP + tenant_id (hospital_id) for fair usage across tenants.

    Provides different limits based on user role or access type:
    - superadmin: 1000 req/15min
    - hospital_admin: 500 req/15min
    - external_api: 2000 req/15min (for system integrations)

    Keys are formatted as:
    - "tenant:{hospital_id}:{ip}" for authenticated requests
    - "ip:{ip}" for unauthenticated requests
    """

    def __init__(self):
        self.limiter = limiter

    def _get_tenant_key(self, hospital_id: Optional[uuid.UUID] = None, request: Request = None) -> str:
        """
        Generate rate limit key combining IP and tenant.

        Args:
            hospital_id: Tenant identifier (hospital UUID)
            request: FastAPI request object (used to extract IP)

        Returns:
            Rate limit key string
        """
        ip = get_client_ip(request) if request else "unknown"
        if hospital_id:
            return f"tenant:{hospital_id}:{ip}"
        return f"ip:{ip}"

    def _extract_hospital_id_and_role(self, request: Request) -> Tuple[Optional[uuid.UUID], str]:
        """
        Extract hospital_id and user role from request state.

        This function inspects request.state for authentication context:
        - If JWT authenticated: request.state.user contains user dict with hospital_id and roles
        - If API key authenticated: request.state.api_key contains APIKey instance
        - If unauthenticated: returns (None, "unauthenticated")

        Returns:
            Tuple of (hospital_id, role_type)
            role_type: "superadmin", "hospital_admin", "api_key", "authenticated", "unauthenticated"
        """
        # Check for API key authentication first (integration endpoints)
        if hasattr(request.state, 'api_key'):
            api_key = request.state.api_key
            if api_key and hasattr(api_key, 'hospital_id'):
                return api_key.hospital_id, "api_key"
            return None, "api_key"

        # Check for JWT authenticated user
        if hasattr(request.state, 'user'):
            user = request.state.user
            if not user:
                return None, "unauthenticated"

            # Extract hospital_id
            hospital_id = user.get('hospital_id') if isinstance(user, dict) else getattr(user, 'hospital_id', None)
            if hospital_id:
                try:
                    hospital_id = uuid.UUID(str(hospital_id))
                except (ValueError, TypeError):
                    hospital_id = None

            # Determine role type
            roles = user.get('roles', []) if isinstance(user, dict) else getattr(user, 'roles', [])
            if 'superadmin' in roles:
                return hospital_id, "superadmin"
            elif 'hospital_admin' in roles:
                return hospital_id, "hospital_admin"
            else:
                return hospital_id, "authenticated"

        return None, "unauthenticated"

    def limit(self, limit_str: Optional[str] = None, role_based: bool = True):
        """
        Dependency factory for per-tenant rate limiting with automatic role detection.

        Args:
            limit_str: Rate limit string (e.g., "100/minute", "1000/15minute")
                      If None and role_based=True, uses ROLE_RATE_LIMITS based on user role.
            role_based: If True, automatically determines limit based on user role.

        Returns:
            FastAPI dependency function

        Usage:
            @router.get("/", dependencies=[Depends(rate_limiter.limit())])
            @router.post("/", dependencies=[Depends(rate_limiter.limit("10/minute"))])
        """
        # Capture parameters in closure to avoid variable assignment issues in nested function
        provided_limit = limit_str
        role_based_mode = role_based

        async def dependency(request: Request):
            # Determine the actual limit string to use
            limit_to_use = provided_limit
            if role_based_mode and limit_to_use is None:
                hospital_id, role_type = self._extract_hospital_id_and_role(request)
                limit_to_use = ROLE_RATE_LIMITS.get(role_type, ROLE_RATE_LIMITS["unauthenticated"])
            if limit_to_use is None:
                limit_to_use = settings.RATE_LIMIT_AUTHENTICATED

            # Generate key (hospital_id extracted later or already provided)
            hospital_id, role_type = self._extract_hospital_id_and_role(request)
            key = self._get_tenant_key(hospital_id, request)

            # Check rate limit
            if settings.RATE_LIMITING_ENABLED:
                try:
                    from limits import parse
                    from slowapi.errors import RateLimitExceeded

                    # Parse the limit string (e.g., "200/15minute") to get limit amount and expiry
                    rate_item = parse(limit_to_use)
                    limit_amount = rate_item.amount
                    expiry_seconds = rate_item.get_expiry()

                    # Use storage.acquire_entry() - this is the correct method for limits 5.x
                    # Returns True if allowed, False if limit exceeded
                    is_allowed = self.limiter._storage.acquire_entry(
                        key, limit_amount, expiry_seconds
                    )

                    if not is_allowed:
                        import time
                        from fastapi import HTTPException
                        reset_time = int(time.time()) + expiry_seconds
                        raise HTTPException(
                            status_code=429,
                            detail=f"Rate limit exceeded for key: {key}",
                            headers={"Retry-After": str(expiry_seconds)}
                        )

                    # Get remaining count (current usage)
                    current_usage = self.limiter._storage.get(key)
                    remaining = max(0, limit_amount - current_usage)

                    # Calculate reset time based on earliest entry
                    window_start, _ = self.limiter._storage.get_moving_window(
                        key, limit_amount, expiry_seconds
                    )
                    import time
                    reset_time = int(window_start + expiry_seconds)

                    # Store rate limit info for headers middleware
                    if not hasattr(request.state, 'rate_limit'):
                        request.state.rate_limit = {}
                    request.state.rate_limit['limit'] = str(limit_amount)
                    request.state.rate_limit['remaining'] = remaining
                    request.state.rate_limit['reset'] = reset_time

                except Exception as e:
                    import traceback
                    logger.error(f"Rate limiter error: {e}\n{traceback.format_exc()}")
                    # If rate limiting fails, allow the request to proceed
                    # to avoid blocking all traffic due to storage issues

        return dependency



# Global tenant rate limiter instance
tenant_rate_limiter = TenantRateLimiter()

