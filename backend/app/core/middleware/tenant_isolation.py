"""
FastAPI Middleware for Tenant Isolation.

This middleware extracts hospital_id from authenticated user's JWT token,
sets the TenantContext for the request, and enforces that tenant-scoped
endpoints have a valid tenant context.
"""
import logging
from typing import Callable
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from app.core.tenant import TenantContext

logger = logging.getLogger(__name__)


class TenantIsolationMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware that enforces tenant isolation.

    On each request:
    1. Extracts the authenticated user (if any)
    2. For tenant-scoped endpoints, extracts hospital_id from user's JWT claims
    3. Sets TenantContext for the request lifecycle
    4. Raises 403 Forbidden if tenant is required but missing

    Superadmin operations can skip tenant isolation via explicit flag (audited).
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        # Skip middleware for non-tenant-scoped endpoints
        if self._should_skip_middleware(request):
            return await call_next(request)

        # Extract JWT token from Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            # No token - let the auth endpoint handle it (likely login/health)
            return await call_next(request)

        token = auth_header.replace("Bearer ", "").strip()

        try:
            # Decode token to get payload
            from jose import jwt as jose_jwt
            from app.core.config import settings

            # Supabase auth uses HS256 with SUPABASE_JWT_SECRET
            # Or can use JWKS for asymmetric keys. We'll try both.
            secret = settings.SUPABASE_JWT_SECRET
            algorithm = "HS256"

            try:
                payload = jose_jwt.decode(
                    token,
                    secret,
                    algorithms=[algorithm],
                    options={"verify_aud": False}
                )
            except Exception:
                # Try with JWKS if secret fails (asymmetric)
                try:
                    import urllib.request, json
                    jwks_url = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/.well-known/jwks.json"
                    with urllib.request.urlopen(jwks_url, timeout=2) as resp:
                        jwks = json.loads(resp.read())
                    # Get kid from header
                    unverified_header = jose_jwt.get_unverified_header(token)
                    kid = unverified_header.get("kid")
                    if kid:
                        key = None
                        for jwk in jwks.get('keys', []):
                            if jwk.get('kid') == kid:
                                key = jwk
                                break
                        if key:
                            payload = jose_jwt.decode(
                                token,
                                key,
                                algorithms=["RS256", "ES256"],
                                options={"verify_aud": False}
                            )
                        else:
                            raise ValueError("Could not find matching JWK")
                    else:
                        raise ValueError("No kid in token header")
                except Exception as e:
                    logger.warning(f"TenantIsolation: Failed to decode JWT: {e}")
                    # Cannot determine tenant - allow request to proceed (auth will fail later if invalid)
                    return await call_next(request)

            # Extract hospital_id and roles from payload
            hospital_id = payload.get("hospital_id")
            roles = payload.get("roles", [])
            # Also check app_metadata and user_metadata for roles (Supabase pattern)
            if not roles:
                app_metadata = payload.get("app_metadata", {})
                roles = app_metadata.get("roles", [])
            if not roles:
                user_metadata = payload.get("user_metadata", {})
                roles = user_metadata.get("role_names", user_metadata.get("roles", []))

            # Check for superadmin role
            is_superadmin = any(role == "superadmin" for role in roles)
            user_identifier = payload.get("email") or payload.get("sub") or "unknown"

            if is_superadmin:
                # Superadmin can skip tenant isolation - log for audit trail
                logger.info(
                    f"Superadmin access granted (bypassing tenant isolation)",
                    extra={
                        "user": user_identifier,
                        "roles": roles,
                        "path": request.url.path,
                        "method": request.method
                    }
                )
                return await call_next(request)

            if not hospital_id:
                # Non-superadmin user must have hospital_id
                logger.warning(
                    f"Tenant isolation violation: user lacks hospital_id",
                    extra={
                        "user": user_identifier,
                        "roles": roles,
                        "path": request.url.path,
                        "method": request.method
                    }
                )
                raise HTTPException(
                    status_code=403,
                    detail="Tenant isolation required: user not associated with a hospital"
                )

            # Set tenant context
            TenantContext.set(str(hospital_id))
            request.state.tenant_id = str(hospital_id)

            logger.debug(
                f"Tenant context established",
                extra={
                    "user": user_identifier,
                    "hospital_id": hospital_id,
                    "path": request.url.path,
                    "method": request.method
                }
            )

            try:
                return await call_next(request)
            finally:
                TenantContext.clear()

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"TenantIsolation error: {e}")
            # Let request continue - might be handled by auth
            return await call_next(request)

    def _should_skip_middleware(self, request: Request) -> bool:
        """
        Determine if this request should skip tenant isolation middleware.
        Skip for auth endpoints, health checks, docs, etc.
        """
        skip_paths = [
            "/api/v1/auth/login",
            "/api/v1/auth/refresh",
            "/api/v1/auth/logout",
            "/api/v1/auth/request-reset",
            "/api/v1/auth/confirm-reset",
            "/api/health",
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/favicon.ico",
        ]

        path = request.url.path
        return any(path.startswith(skip_path) for skip_path in skip_paths)

    # Note: Superadmin detection logic is now inline in dispatch method
    # This avoids dead code and keeps logic centralized


def tenant_isolation_middleware():
    """
    Factory function that returns a callable middleware dispatcher.
    Useful for mounting as a dependency if needed.
    """
    def middleware_dispatch(request: Request, call_next):
        # Reuse the same logic as TenantIsolationMiddleware
        return TenantIsolationMiddleware(app=None).dispatch(request, call_next)

    return middleware_dispatch
