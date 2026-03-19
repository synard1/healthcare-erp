"""
Request ID Middleware
Generates and propagates X-Request-ID header for request tracing.
"""

import uuid
from typing import Callable
from fastapi import Request, Response

try:
    from fastapi.middleware.base import BaseHTTPMiddleware
except ImportError:
    from starlette.middleware.base import BaseHTTPMiddleware


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware that ensures every request has a unique request ID.
    If X-Request-ID header is present, uses it; otherwise generates a new UUID.
    The request ID is added to response headers and available for logging.
    """

    async def dispatch(
        self, request: Request, call_next: Callable
    ) -> Response:
        # Get or generate request ID
        request_id = request.headers.get("x-request-id")
        if not request_id:
            request_id = str(uuid.uuid4())

        # Add to request state for downstream access
        request.state.request_id = request_id

        # Process the request
        response = await call_next(request)

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        return response
