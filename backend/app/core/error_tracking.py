"""
Error tracking middleware for comprehensive error logging and monitoring.
Captures unhandled exceptions, validation errors, and custom exceptions.
"""

import logging
import traceback
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from collections import defaultdict
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
from fastapi.exceptions import RequestValidationError

logger = logging.getLogger(__name__)


class ErrorTracker:
    """In-memory error tracker for monitoring and debugging."""
    
    def __init__(self, max_errors: int = 500):
        self._max_errors = max_errors
        self._errors: List[Dict[str, Any]] = []
        self._error_counts: Dict[str, int] = defaultdict(int)
        self._error_by_endpoint: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    
    def record_error(
        self,
        error_type: str,
        message: str,
        path: str,
        method: str,
        status_code: int,
        stack_trace: Optional[str] = None,
        request_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> None:
        """Record an error occurrence."""
        entry = {
            "error_type": error_type,
            "message": message[:500],  # Truncate long messages
            "path": path,
            "method": method,
            "status_code": status_code,
            "stack_trace": stack_trace[:2000] if stack_trace else None,
            "request_id": request_id,
            "user_id": user_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        
        self._errors.append(entry)
        if len(self._errors) > self._max_errors:
            self._errors = self._errors[-self._max_errors:]
        
        self._error_counts[error_type] += 1
        
        # Track per-endpoint errors
        endpoint_key = f"{method} {path}"
        self._error_by_endpoint[endpoint_key].append(entry)
        if len(self._error_by_endpoint[endpoint_key]) > 50:
            self._error_by_endpoint[endpoint_key] = self._error_by_endpoint[endpoint_key][-50:]
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get error summary statistics."""
        return {
            "total_errors": len(self._errors),
            "error_types": dict(self._error_counts),
            "top_error_endpoints": self._get_top_error_endpoints(10),
            "recent_errors": self._errors[-10:],
        }
    
    def _get_top_error_endpoints(self, limit: int) -> List[Dict[str, Any]]:
        """Get endpoints with the most errors."""
        endpoints = [
            {"endpoint": ep, "error_count": len(errors)}
            for ep, errors in self._error_by_endpoint.items()
        ]
        return sorted(endpoints, key=lambda x: x["error_count"], reverse=True)[:limit]
    
    def get_errors_by_type(self, error_type: str) -> List[Dict[str, Any]]:
        """Get all errors of a specific type."""
        return [e for e in self._errors if e["error_type"] == error_type]
    
    def clear(self) -> None:
        """Clear all tracked errors."""
        self._errors.clear()
        self._error_counts.clear()
        self._error_by_endpoint.clear()


# Global error tracker instance
error_tracker = ErrorTracker()


class ErrorTrackingMiddleware(BaseHTTPMiddleware):
    """
    Middleware that captures and tracks all API errors.
    Logs structured error information for monitoring.
    """
    
    async def dispatch(self, request: Request, call_next) -> Response:
        try:
            response = await call_next(request)
            
            # Track 4xx/5xx responses
            if response.status_code >= 400:
                error_type = "client_error" if response.status_code < 500 else "server_error"
                error_tracker.record_error(
                    error_type=error_type,
                    message=f"HTTP {response.status_code}",
                    path=request.url.path,
                    method=request.method,
                    status_code=response.status_code,
                    request_id=response.headers.get("X-Request-ID"),
                )
            
            return response
            
        except RequestValidationError as e:
            # Track validation errors
            error_tracker.record_error(
                error_type="validation_error",
                message=str(e),
                path=request.url.path,
                method=request.method,
                status_code=422,
                stack_trace=traceback.format_exc(),
            )
            raise
            
        except Exception as e:
            # Track unhandled exceptions
            error_tracker.record_error(
                error_type=type(e).__name__,
                message=str(e),
                path=request.url.path,
                method=request.method,
                status_code=500,
                stack_trace=traceback.format_exc(),
            )
            
            logger.error(
                f"Unhandled exception in {request.method} {request.url.path}: {e}",
                exc_info=True,
            )
            raise
