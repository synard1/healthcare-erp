"""
Rate Limit Headers Middleware
Adds X-RateLimit-* headers to responses for client visibility.
"""
import logging
from fastapi import Request
from fastapi.responses import Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from slowapi import Limiter
from slowapi.util import get_remote_address

logger = logging.getLogger(__name__)


class RateLimitHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds rate limit headers to responses.

    Reads the rate limit state from the request (set by slowapi's Limiter)
    and adds:
    - X-RateLimit-Limit: requests allowed in window
    - X-RateLimit-Remaining: requests remaining
    - X-RateLimit-Reset: seconds until window resets
    """

    def __init__(self, app: ASGIApp, limiter: Limiter = None):
        super().__init__(app)
        self.limiter = limiter

    async def dispatch(self, request: Request, call_next):
        # Process request
        response = await call_next(request)

        # Try to get rate limit info from request state
        # slowapi stores rate limit info on request.state in the route decorator
        try:
            # Check if rate limit info is available
            if hasattr(request.state, 'rate_limit'):
                rate_limit_info = request.state.rate_limit
                limit = rate_limit_info.get('limit', '')
                remaining = rate_limit_info.get('remaining', '')
                reset = rate_limit_info.get('reset', '')

                if limit:
                    response.headers['X-RateLimit-Limit'] = str(limit)
                if remaining is not None:
                    response.headers['X-RateLimit-Remaining'] = str(remaining)
                if reset:
                    response.headers['X-RateLimit-Reset'] = str(reset)
        except Exception as e:
            logger.debug(f"Could not extract rate limit info: {e}")

        return response


def rate_limit_headers_middleware(limiter_instance: Limiter):
    """
    Factory function to create RateLimitHeadersMiddleware with limiter instance.

    Args:
        limiter_instance: The slowapi Limiter instance from app.state.limiter

    Returns:
        Callable that can be used as middleware
    """
    async def middleware_dispatch(request: Request, call_next):
        return await RateLimitHeadersMiddleware(app=None, limiter=limiter_instance).dispatch(request, call_next)

    return middleware_dispatch
