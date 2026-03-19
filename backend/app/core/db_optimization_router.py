"""
Database Optimization Router - Phase 7 endpoints.
Provides database analysis, index recommendations, and performance insights.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user_payload
from app.core.query_optimizer import (
    query_analyzer,
    analyze_missing_indexes,
    analyze_table_statistics,
    analyze_connection_pool,
)
from app.core.exceptions import ForbiddenException

router = APIRouter()


def _require_admin(current_user: dict) -> None:
    """Ensure current user has admin/superadmin role."""
    roles = current_user.get("roles", [])
    if "superadmin" not in roles and "admin" not in roles:
        raise ForbiddenException(detail="Only admins can access database optimization tools")


@router.get("/analysis/indexes")
async def get_index_analysis(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Analyze database for missing or unused indexes.
    Returns recommendations for index optimization.
    """
    _require_admin(current_user)
    
    recommendations = await analyze_missing_indexes(db)
    
    high = [r for r in recommendations if r["severity"] == "high"]
    medium = [r for r in recommendations if r["severity"] == "medium"]
    low = [r for r in recommendations if r["severity"] == "low"]
    
    return {
        "total_recommendations": len(recommendations),
        "by_severity": {
            "high": len(high),
            "medium": len(medium),
            "low": len(low),
        },
        "recommendations": recommendations,
    }


@router.get("/analysis/tables")
async def get_table_statistics(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Get detailed statistics for all database tables.
    Includes size, row counts, and vacuum status.
    """
    _require_admin(current_user)
    
    tables = await analyze_table_statistics(db)
    
    total_size = sum(t.get("total_size_bytes", 0) for t in tables)
    total_rows = sum(t.get("estimated_rows", 0) for t in tables)
    
    return {
        "table_count": len(tables),
        "total_database_size_bytes": total_size,
        "total_estimated_rows": total_rows,
        "tables": tables,
    }


@router.get("/analysis/connections")
async def get_connection_pool_status(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Analyze current database connection pool status.
    Shows active, idle, and zombie connections.
    """
    _require_admin(current_user)
    
    pool_status = await analyze_connection_pool(db)
    return pool_status


@router.get("/queries/slow")
async def get_slow_queries(
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user_payload),
):
    """Get recent slow query log."""
    _require_admin(current_user)
    return query_analyzer.get_slow_queries(limit=limit)


@router.get("/queries/top")
async def get_top_queries(
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user_payload),
):
    """Get most frequently executed query patterns."""
    _require_admin(current_user)
    return query_analyzer.get_top_queries(limit=limit)


@router.get("/queries/summary")
async def get_query_summary(
    current_user: dict = Depends(get_current_user_payload),
):
    """Get query performance summary."""
    _require_admin(current_user)
    return query_analyzer.get_summary()


@router.get("/analysis/full")
async def get_full_database_analysis(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Run a comprehensive database analysis.
    Combines index analysis, table stats, connection pool, and query analytics.
    """
    _require_admin(current_user)
    
    index_recommendations = await analyze_missing_indexes(db)
    table_stats = await analyze_table_statistics(db)
    pool_status = await analyze_connection_pool(db)
    query_summary = query_analyzer.get_summary()
    slow_queries = query_analyzer.get_slow_queries(limit=10)
    top_queries = query_analyzer.get_top_queries(limit=10)
    
    # Generate overall health score
    health_score = _calculate_health_score(
        index_recommendations, pool_status, query_summary
    )
    
    return {
        "health_score": health_score,
        "index_analysis": {
            "total_recommendations": len(index_recommendations),
            "high_severity": len([r for r in index_recommendations if r["severity"] == "high"]),
            "recommendations": index_recommendations[:10],
        },
        "table_statistics": {
            "table_count": len(table_stats),
            "total_size_bytes": sum(t.get("total_size_bytes", 0) for t in table_stats),
            "top_tables": table_stats[:5],
        },
        "connection_pool": pool_status,
        "query_performance": {
            "summary": query_summary,
            "slow_queries": slow_queries,
            "top_queries": top_queries[:5],
        },
    }


def _calculate_health_score(
    index_recs: list, pool_status: dict, query_summary: dict
) -> dict:
    """Calculate an overall database health score (0-100)."""
    score = 100
    issues = []
    
    # Deduct points for index issues
    high_severity = len([r for r in index_recs if r["severity"] == "high"])
    if high_severity > 0:
        deduction = min(high_severity * 10, 30)
        score -= deduction
        issues.append(f"{high_severity} high-severity index recommendations")
    
    medium_severity = len([r for r in index_recs if r["severity"] == "medium"])
    if medium_severity > 0:
        deduction = min(medium_severity * 5, 15)
        score -= deduction
        issues.append(f"{medium_severity} medium-severity index recommendations")
    
    # Deduct for connection pool issues
    util_pct = pool_status.get("utilization_percent", 0)
    if util_pct > 90:
        score -= 20
        issues.append(f"Connection utilization at {util_pct}%")
    elif util_pct > 70:
        score -= 10
        issues.append(f"Connection utilization at {util_pct}%")
    
    idle_in_tx = pool_status.get("idle_in_transaction", 0)
    if idle_in_tx > 5:
        score -= 15
        issues.append(f"{idle_in_tx} idle-in-transaction connections")
    
    # Deduct for slow queries
    slow_count = query_summary.get("slow_query_count", 0)
    if slow_count > 50:
        score -= 15
        issues.append(f"{slow_count} slow queries recorded")
    elif slow_count > 10:
        score -= 5
        issues.append(f"{slow_count} slow queries recorded")
    
    score = max(0, score)
    
    if score >= 90:
        status = "excellent"
    elif score >= 70:
        status = "good"
    elif score >= 50:
        status = "fair"
    else:
        status = "poor"
    
    return {
        "score": score,
        "status": status,
        "issues": issues,
    }
