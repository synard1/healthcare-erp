"""
Performance monitoring middleware for API response tracking.
Tracks request duration, cache hit/miss ratios, and error rates.
"""

import time
import logging
import uuid
from typing import Dict, Any, Optional
from collections import defaultdict
from datetime import datetime, timezone
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger(__name__)


class MetricsCollector:
    """In-memory metrics collector for API performance monitoring."""
    
    def __init__(self, max_history: int = 10000):
        self._max_history = max_history
        self._requests: list[Dict[str, Any]] = []
        self._endpoint_stats: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {
                "count": 0,
                "total_time_ms": 0.0,
                "min_time_ms": float("inf"),
                "max_time_ms": 0.0,
                "errors": 0,
                "status_codes": defaultdict(int),
            }
        )
        self._error_log: list[Dict[str, Any]] = []
        self._global_stats = {
            "total_requests": 0,
            "total_errors": 0,
            "start_time": datetime.now(timezone.utc).isoformat(),
        }
    
    def record_request(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        request_id: str,
        error: Optional[str] = None,
    ) -> None:
        """Record a single API request for metrics."""
        entry = {
            "request_id": request_id,
            "method": method,
            "path": path,
            "status_code": status_code,
            "duration_ms": round(duration_ms, 2),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": error,
        }
        
        # Maintain bounded history
        self._requests.append(entry)
        if len(self._requests) > self._max_history:
            self._requests = self._requests[-self._max_history:]
        
        # Update endpoint stats
        endpoint_key = f"{method} {path}"
        stats = self._endpoint_stats[endpoint_key]
        stats["count"] += 1
        stats["total_time_ms"] += duration_ms
        stats["min_time_ms"] = min(stats["min_time_ms"], duration_ms)
        stats["max_time_ms"] = max(stats["max_time_ms"], duration_ms)
        stats["status_codes"][str(status_code)] += 1
        
        # Update global stats
        self._global_stats["total_requests"] += 1
        
        if status_code >= 400:
            stats["errors"] += 1
            self._global_stats["total_errors"] += 1
            
            if error or status_code >= 500:
                self._error_log.append(entry)
                if len(self._error_log) > 1000:
                    self._error_log = self._error_log[-1000:]
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary metrics for all endpoints."""
        endpoint_summaries = {}
        for endpoint, stats in self._endpoint_stats.items():
            avg_time = stats["total_time_ms"] / stats["count"] if stats["count"] > 0 else 0
            error_rate = (stats["errors"] / stats["count"] * 100) if stats["count"] > 0 else 0
            
            endpoint_summaries[endpoint] = {
                "total_requests": stats["count"],
                "avg_response_ms": round(avg_time, 2),
                "min_response_ms": round(stats["min_time_ms"], 2) if stats["min_time_ms"] != float("inf") else 0,
                "max_response_ms": round(stats["max_time_ms"], 2),
                "error_rate_percent": round(error_rate, 2),
                "errors": stats["errors"],
                "status_codes": dict(stats["status_codes"]),
            }
        
        return {
            "global": {
                **self._global_stats,
                "error_rate_percent": round(
                    (self._global_stats["total_errors"] / self._global_stats["total_requests"] * 100)
                    if self._global_stats["total_requests"] > 0 else 0,
                    2
                ),
                "uptime_since": self._global_stats["start_time"],
            },
            "endpoints": endpoint_summaries,
        }
    
    def get_slow_endpoints(self, threshold_ms: float = 500.0) -> list[Dict[str, Any]]:
        """Get endpoints with average response time above threshold."""
        slow = []
        for endpoint, stats in self._endpoint_stats.items():
            avg_time = stats["total_time_ms"] / stats["count"] if stats["count"] > 0 else 0
            if avg_time > threshold_ms:
                slow.append({
                    "endpoint": endpoint,
                    "avg_response_ms": round(avg_time, 2),
                    "max_response_ms": round(stats["max_time_ms"], 2),
                    "total_requests": stats["count"],
                })
        return sorted(slow, key=lambda x: x["avg_response_ms"], reverse=True)
    
    def get_recent_errors(self, limit: int = 50) -> list[Dict[str, Any]]:
        """Get recent error entries."""
        return self._error_log[-limit:]
    
    def get_recent_requests(self, limit: int = 100) -> list[Dict[str, Any]]:
        """Get recent request entries."""
        return self._requests[-limit:]
    
    def reset(self) -> None:
        """Reset all collected metrics."""
        self._requests.clear()
        self._endpoint_stats.clear()
        self._error_log.clear()
        self._global_stats = {
            "total_requests": 0,
            "total_errors": 0,
            "start_time": datetime.now(timezone.utc).isoformat(),
        }


# Global metrics collector instance
metrics_collector = MetricsCollector()


class PerformanceMonitoringMiddleware(BaseHTTPMiddleware):
    """
    Middleware that tracks API response times and error rates.
    Adds X-Request-ID and X-Response-Time headers to all responses.
    """
    
    # Paths to skip monitoring (health checks, docs, static)
    SKIP_PATHS = {"/health", "/docs", "/redoc", "/openapi.json", "/favicon.ico"}
    
    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip monitoring for certain paths
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)
        
        # Generate request ID
        request_id = str(uuid.uuid4())[:8]
        
        # Start timing
        start_time = time.perf_counter()
        
        error_detail = None
        status_code = 500  # Default if exception occurs
        
        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as e:
            error_detail = str(e)
            logger.error(f"[{request_id}] Unhandled error: {e}", exc_info=True)
            raise
        finally:
            # Calculate duration
            duration_ms = (time.perf_counter() - start_time) * 1000
            
            # Normalize path for grouping (replace UUIDs with :id)
            normalized_path = self._normalize_path(request.url.path)
            
            # Record metrics
            metrics_collector.record_request(
                method=request.method,
                path=normalized_path,
                status_code=status_code,
                duration_ms=duration_ms,
                request_id=request_id,
                error=error_detail,
            )
            
            # Log slow requests
            if duration_ms > 1000:
                logger.warning(
                    f"[{request_id}] SLOW REQUEST: {request.method} {request.url.path} "
                    f"took {duration_ms:.0f}ms (status: {status_code})"
                )
        
        # Add performance headers to response
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
        
        return response
    
    @staticmethod
    def _normalize_path(path: str) -> str:
        """Normalize path by replacing UUIDs/IDs with :id for grouping."""
        import re
        # Replace UUID patterns
        path = re.sub(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            ":id",
            path,
        )
        # Replace numeric IDs
        path = re.sub(r"/\d+", "/:id", path)
        return path
