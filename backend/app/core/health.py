"""
Comprehensive system health check endpoint.
Checks database, Redis cache, and application status.
"""

import time
import platform
import sys
from datetime import datetime, timezone
from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.core.database import get_db
from app.core.config import settings
from app.core.monitoring import metrics_collector
from app.domain.rbac.cache.redis_client import redis_manager
from app.domain.rbac.cache.cache_service import cache_service

router = APIRouter()

_startup_time = datetime.now(timezone.utc)


async def _check_database(db: AsyncSession) -> Dict[str, Any]:
    """Check database connectivity and performance."""
    start = time.perf_counter()
    try:
        result = await db.execute(text("SELECT 1"))
        result.scalar()
        latency_ms = (time.perf_counter() - start) * 1000
        
        # Get table count
        try:
            tables_result = await db.execute(text(
                "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'"
            ))
            table_count = tables_result.scalar()
        except Exception:
            table_count = "unknown"
        
        return {
            "status": "healthy",
            "latency_ms": round(latency_ms, 2),
            "table_count": table_count,
            "engine": "PostgreSQL (asyncpg)",
        }
    except Exception as e:
        latency_ms = (time.perf_counter() - start) * 1000
        return {
            "status": "unhealthy",
            "error": str(e),
            "latency_ms": round(latency_ms, 2),
        }


async def _check_redis() -> Dict[str, Any]:
    """Check Redis connectivity and performance."""
    start = time.perf_counter()
    try:
        health = await redis_manager.health_check()
        latency_ms = (time.perf_counter() - start) * 1000
        health["latency_ms"] = round(latency_ms, 2)
        return health
    except Exception as e:
        latency_ms = (time.perf_counter() - start) * 1000
        return {
            "status": "unhealthy",
            "error": str(e),
            "latency_ms": round(latency_ms, 2),
        }


async def _check_supabase() -> Dict[str, Any]:
    """Check Supabase REST API connectivity."""
    start = time.perf_counter()
    try:
        from app.core.supabase_client import get_db_connection
        client = get_db_connection()
        
        latency_ms = (time.perf_counter() - start) * 1000
        return {
            "status": "healthy" if client.connection_method != "none" else "unavailable",
            "connection_method": client.connection_method,
            "latency_ms": round(latency_ms, 2),
        }
    except Exception as e:
        latency_ms = (time.perf_counter() - start) * 1000
        return {
            "status": "unhealthy",
            "error": str(e),
            "latency_ms": round(latency_ms, 2),
        }


def _get_system_info() -> Dict[str, Any]:
    """Get system information."""
    return {
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "hostname": platform.node(),
    }


@router.get("/health/live", tags=["monitoring"])
async def health_check_live():
    """Basic liveness check - fast, no dependencies."""
    return {
        "status": "alive",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/ready", tags=["monitoring"])
async def health_check_ready(
    db: AsyncSession = Depends(get_db),
):
    """
    Readiness check - verifies database and redis connectivity.
    Returns 503 if any critical dependency is unavailable.
    """
    db_status = await _check_database(db)
    redis_status = await _check_redis()

    is_ready = (
        db_status.get("status") == "healthy"
        and redis_status.get("status") in ("healthy", "unavailable", "disabled")
    )

    if not is_ready:
        from fastapi import responses
        return responses.JSONResponse(
            status_code=503,
            content={
                "status": "not ready",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "checks": {
                    "database": db_status,
                    "redis": redis_status,
                },
            }
        )

    return {
        "status": "ready",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health", tags=["monitoring"])
async def health_check():
    """Basic health check - fast, no dependencies."""
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "project": settings.PROJECT_NAME,
        "uptime_seconds": (datetime.now(timezone.utc) - _startup_time).total_seconds(),
    }


@router.get("/health/detailed", tags=["monitoring"])
async def detailed_health_check(
    db: AsyncSession = Depends(get_db),
):
    """
    Comprehensive health check with all subsystem statuses.
    Checks database, Redis, Supabase, and system metrics.
    """
    # Run all checks concurrently
    db_status = await _check_database(db)
    redis_status = await _check_redis()
    supabase_status = await _check_supabase()
    system_info = _get_system_info()
    
    # Determine overall status
    all_healthy = (
        db_status.get("status") == "healthy"
        and redis_status.get("status") in ("healthy", "unavailable", "disabled")
    )
    
    return {
        "status": "healthy" if all_healthy else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime_seconds": round((datetime.now(timezone.utc) - _startup_time).total_seconds(), 1),
        "project": settings.PROJECT_NAME,
        "checks": {
            "database": db_status,
            "redis": redis_status,
            "supabase": supabase_status,
        },
        "system": system_info,
        "config": {
            "auth_provider": settings.AUTH_PROVIDER,
            "cache_enabled": getattr(settings, "CACHE_ENABLED", False),
            "api_version": settings.API_V1_STR,
        },
    }


@router.get("/metrics", tags=["monitoring"])
async def get_metrics():
    """
    Get API performance metrics.
    Returns summary stats, slow endpoints, and recent errors.
    """
    summary = metrics_collector.get_summary()
    slow_endpoints = metrics_collector.get_slow_endpoints(threshold_ms=500)
    recent_errors = metrics_collector.get_recent_errors(limit=20)
    
    return {
        "summary": summary,
        "slow_endpoints": slow_endpoints,
        "recent_errors": recent_errors,
    }


@router.get("/metrics/endpoints", tags=["monitoring"])
async def get_endpoint_metrics():
    """Get per-endpoint performance breakdown."""
    summary = metrics_collector.get_summary()
    return summary.get("endpoints", {})


@router.get("/metrics/recent", tags=["monitoring"])
async def get_recent_requests(limit: int = 50):
    """Get recent API requests for debugging."""
    return metrics_collector.get_recent_requests(limit=limit)


@router.get("/metrics/cache", tags=["monitoring"])
async def get_cache_metrics():
    """Get Redis cache statistics and performance."""
    stats = await cache_service.get_stats()
    
    return {
        "cache_stats": stats,
        "cache_enabled": getattr(settings, "CACHE_ENABLED", False),
        "redis_connected": redis_manager.is_connected(),
    }


@router.post("/metrics/reset", tags=["monitoring"])
async def reset_metrics():
    """Reset all collected metrics (admin action)."""
    metrics_collector.reset()
    return {"message": "Metrics reset successfully"}
