"""
Activity Logging Middleware
Logs authenticated user actions to the activity_logs table.
"""

import time
from typing import Callable, Optional
from fastapi import Request, Response, Depends
try:
    from fastapi.middleware.base import BaseHTTPMiddleware
except ImportError:
    from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domain.users.models import ActivityLog as ActivityLogModel
from app.core.middleware.request_id import RequestIDMiddleware


class ActivityLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware that logs user activity to the database.
    Skips logging for health check endpoints and static files.
    Requires authentication via get_current_user dependency.
    """

    # Paths that should not be logged
    SKIPPED_PATHS = {
        "/health/live",
        "/health/ready",
        "/health",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/favicon.ico",
    }

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(
        self, request: Request, call_next: Callable
    ) -> Response:
        # Skip logging for certain paths
        if request.url.path in self.SKIPPED_PATHS:
            return await call_next(request)

        # Start timing
        start_time = time.time()

        # Process request and capture response
        response = await call_next(request)

        # Calculate request duration
        duration_ms = round((time.time() - start_time) * 1000, 2)

        # Attempt to log activity (don't let logging failures break the request)
        try:
            # Try to get user from request state (set by auth middleware)
            user = getattr(request.state, "user", None)
            request_id = getattr(request.state, "request_id", None)

            if user and hasattr(user, "id"):
                # Get database session
                db_gen = get_db()
                db = await db_gen.__anext__()

                try:
                    # Determine action from method and path
                    action = self._determine_action(request.method, request.url.path)

                    # Build details
                    details = f"{request.method} {request.url.path} - {response.status_code} ({duration_ms}ms)"

                    # Create activity log entry
                    activity_log = ActivityLogModel(
                        user_id=user.id,
                        hospital_id=getattr(user, 'hospital_id', None),
                        action=action,
                        details=details,
                        ip_address=request.client.host if request.client else None,
                    )
                    db.add(activity_log)
                    await db.commit()
                finally:
                    await db.close()
        except Exception:
            # Logging failure should not impact the response
            pass

        return response

    def _determine_action(self, method: str, path: str) -> str:
        """
        Determine a concise action name from HTTP method and path.
        Examples:
        - POST /api/v1/users/ -> "user.create"
        - GET /api/v1/users/123 -> "user.read"
        - PATCH /api/v1/users/123 -> "user.update"
        - DELETE /api/v1/users/123 -> "user.delete"
        """
        # Remove query parameters
        path_without_query = path.split("?")[0]

        # Extract resource from path
        parts = [p for p in path_without_query.split("/") if p]
        if len(parts) >= 2 and parts[0] == "api" and parts[1] == "v1":
            if len(parts) >= 3:
                resource = parts[2]  # e.g., 'users', 'tenants'
                # Determine action based on method and whether ID is present
                if method == "GET":
                    if len(parts) >= 4:
                        return f"{resource}.read"
                    else:
                        return f"{resource}.list"
                elif method == "POST":
                    return f"{resource}.create"
                elif method == "PATCH" or method == "PUT":
                    return f"{resource}.update"
                elif method == "DELETE":
                    return f"{resource}.delete"

        # Fallback
        return f"api.{method.lower()}.{path_without_query.replace('/', '.')}"[:100]
