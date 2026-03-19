"""
Database Query Optimizer & Analyzer for the Hospital ERP system.
Phase 7: Tools for identifying slow queries, missing indexes, and connection pool tuning.
"""

import time
import logging
from typing import Dict, Any, List, Optional
from collections import defaultdict
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

logger = logging.getLogger(__name__)


class QueryAnalyzer:
    """
    Tracks and analyzes database query performance.
    Records query execution times and identifies optimization opportunities.
    """
    
    def __init__(self, slow_threshold_ms: float = 200.0, max_history: int = 5000):
        self._slow_threshold_ms = slow_threshold_ms
        self._max_history = max_history
        self._queries: List[Dict[str, Any]] = []
        self._slow_queries: List[Dict[str, Any]] = []
        self._query_stats: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {"count": 0, "total_ms": 0.0, "min_ms": float("inf"), "max_ms": 0.0}
        )
    
    def record_query(self, query: str, duration_ms: float, params: Optional[dict] = None) -> None:
        """Record a query execution for analysis."""
        # Normalize query for grouping
        normalized = self._normalize_query(query)
        
        entry = {
            "query": query[:500],
            "normalized": normalized,
            "duration_ms": round(duration_ms, 2),
            "params": str(params)[:200] if params else None,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "is_slow": duration_ms > self._slow_threshold_ms,
        }
        
        self._queries.append(entry)
        if len(self._queries) > self._max_history:
            self._queries = self._queries[-self._max_history:]
        
        # Track slow queries separately
        if duration_ms > self._slow_threshold_ms:
            self._slow_queries.append(entry)
            if len(self._slow_queries) > 200:
                self._slow_queries = self._slow_queries[-200:]
            logger.warning(f"SLOW QUERY ({duration_ms:.0f}ms): {query[:200]}")
        
        # Update grouped stats
        stats = self._query_stats[normalized]
        stats["count"] += 1
        stats["total_ms"] += duration_ms
        stats["min_ms"] = min(stats["min_ms"], duration_ms)
        stats["max_ms"] = max(stats["max_ms"], duration_ms)
    
    def get_slow_queries(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get most recent slow queries."""
        return self._slow_queries[-limit:]
    
    def get_top_queries(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get most frequently executed queries."""
        ranked = []
        for normalized, stats in self._query_stats.items():
            avg_ms = stats["total_ms"] / stats["count"] if stats["count"] > 0 else 0
            ranked.append({
                "query_pattern": normalized[:200],
                "execution_count": stats["count"],
                "avg_duration_ms": round(avg_ms, 2),
                "min_duration_ms": round(stats["min_ms"], 2) if stats["min_ms"] != float("inf") else 0,
                "max_duration_ms": round(stats["max_ms"], 2),
                "total_time_ms": round(stats["total_ms"], 2),
            })
        
        return sorted(ranked, key=lambda x: x["total_time_ms"], reverse=True)[:limit]
    
    def get_summary(self) -> Dict[str, Any]:
        """Get query analysis summary."""
        total_queries = sum(s["count"] for s in self._query_stats.values())
        total_time = sum(s["total_ms"] for s in self._query_stats.values())
        
        return {
            "total_queries_tracked": total_queries,
            "unique_query_patterns": len(self._query_stats),
            "total_execution_time_ms": round(total_time, 2),
            "slow_query_count": len(self._slow_queries),
            "slow_threshold_ms": self._slow_threshold_ms,
        }
    
    @staticmethod
    def _normalize_query(query: str) -> str:
        """Normalize a query by replacing literal values for grouping."""
        import re
        # Replace UUID values
        normalized = re.sub(
            r"'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'",
            "'?'", query
        )
        # Replace numeric values
        normalized = re.sub(r"\b\d+\b", "?", normalized)
        # Replace string literals
        normalized = re.sub(r"'[^']*'", "'?'", normalized)
        # Collapse whitespace
        normalized = re.sub(r"\s+", " ", normalized).strip()
        return normalized


# Global query analyzer instance
query_analyzer = QueryAnalyzer()


async def analyze_missing_indexes(db: AsyncSession) -> List[Dict[str, Any]]:
    """
    Analyze the database for potentially missing indexes.
    Uses pg_stat_user_tables and pg_stat_user_indexes for recommendations.
    """
    recommendations = []
    
    try:
        # 1. Find tables with high sequential scan ratio (missing indexes)
        seq_scan_query = text("""
            SELECT 
                schemaname, relname AS table_name,
                seq_scan, seq_tup_read,
                idx_scan, idx_tup_fetch,
                n_tup_ins, n_tup_upd, n_tup_del,
                n_live_tup AS row_count,
                CASE WHEN (seq_scan + idx_scan) > 0 
                    THEN round(100.0 * seq_scan / (seq_scan + idx_scan), 1)
                    ELSE 0 
                END AS seq_scan_pct
            FROM pg_stat_user_tables
            WHERE schemaname = 'public'
              AND (seq_scan + idx_scan) > 10
            ORDER BY seq_scan_pct DESC
            LIMIT 20
        """)
        
        result = await db.execute(seq_scan_query)
        rows = result.fetchall()
        
        for row in rows:
            table_name = row[1]
            seq_scan_pct = float(row[10])
            row_count = row[9]
            
            if seq_scan_pct > 50 and row_count > 100:
                recommendations.append({
                    "type": "high_sequential_scan",
                    "severity": "high" if seq_scan_pct > 80 else "medium",
                    "table": table_name,
                    "details": f"Table '{table_name}' has {seq_scan_pct}% sequential scans "
                              f"({row_count} rows). Consider adding indexes on frequently "
                              f"filtered columns.",
                    "seq_scan_pct": seq_scan_pct,
                    "row_count": row_count,
                })
    except Exception as e:
        logger.warning(f"Could not analyze sequential scans: {e}")
    
    try:
        # 2. Find unused indexes (waste of resources)
        unused_idx_query = text("""
            SELECT 
                schemaname, relname AS table_name, 
                indexrelname AS index_name,
                idx_scan AS scan_count,
                pg_relation_size(indexrelid) AS index_size
            FROM pg_stat_user_indexes
            WHERE schemaname = 'public'
              AND idx_scan = 0
              AND indexrelname NOT LIKE '%_pkey'
              AND indexrelname NOT LIKE 'pg_%'
            ORDER BY pg_relation_size(indexrelid) DESC
            LIMIT 10
        """)
        
        result = await db.execute(unused_idx_query)
        rows = result.fetchall()
        
        for row in rows:
            table_name = row[1]
            index_name = row[2]
            index_size = row[4]
            
            recommendations.append({
                "type": "unused_index",
                "severity": "low",
                "table": table_name,
                "index": index_name,
                "details": f"Index '{index_name}' on '{table_name}' has never been used. "
                          f"Size: {index_size} bytes. Consider removing it.",
                "index_size_bytes": index_size,
            })
    except Exception as e:
        logger.warning(f"Could not analyze unused indexes: {e}")
    
    try:
        # 3. Find tables without primary indexes that should have them
        no_pk_query = text("""
            SELECT t.table_name
            FROM information_schema.tables t
            LEFT JOIN information_schema.table_constraints tc
                ON t.table_name = tc.table_name 
                AND tc.constraint_type = 'PRIMARY KEY'
                AND t.table_schema = tc.table_schema
            WHERE t.table_schema = 'public'
              AND t.table_type = 'BASE TABLE'
              AND tc.constraint_name IS NULL
        """)
        
        result = await db.execute(no_pk_query)
        rows = result.fetchall()
        
        for row in rows:
            table_name = row[0]
            recommendations.append({
                "type": "missing_primary_key",
                "severity": "high",
                "table": table_name,
                "details": f"Table '{table_name}' has no primary key. "
                          f"This can cause performance issues and data integrity problems.",
            })
    except Exception as e:
        logger.warning(f"Could not check for missing primary keys: {e}")
    
    return recommendations


async def analyze_table_statistics(db: AsyncSession) -> List[Dict[str, Any]]:
    """Get statistics for all public tables."""
    try:
        stats_query = text("""
            SELECT 
                t.table_name,
                pg_total_relation_size(quote_ident(t.table_name))::bigint AS total_size,
                pg_relation_size(quote_ident(t.table_name))::bigint AS table_size,
                pg_indexes_size(quote_ident(t.table_name))::bigint AS indexes_size,
                (SELECT count(*) FROM information_schema.columns c 
                 WHERE c.table_name = t.table_name AND c.table_schema = 'public') AS column_count,
                s.n_live_tup AS estimated_rows,
                s.last_vacuum,
                s.last_autovacuum,
                s.last_analyze,
                s.last_autoanalyze
            FROM information_schema.tables t
            LEFT JOIN pg_stat_user_tables s 
                ON t.table_name = s.relname AND t.table_schema = s.schemaname
            WHERE t.table_schema = 'public' 
              AND t.table_type = 'BASE TABLE'
            ORDER BY pg_total_relation_size(quote_ident(t.table_name)) DESC
        """)
        
        result = await db.execute(stats_query)
        rows = result.fetchall()
        
        tables = []
        for row in rows:
            tables.append({
                "table_name": row[0],
                "total_size_bytes": row[1],
                "total_size_human": _format_bytes(row[1]),
                "table_size_bytes": row[2],
                "indexes_size_bytes": row[3],
                "column_count": row[4],
                "estimated_rows": row[5] or 0,
                "last_vacuum": row[6].isoformat() if row[6] else None,
                "last_autovacuum": row[7].isoformat() if row[7] else None,
                "last_analyze": row[8].isoformat() if row[8] else None,
                "last_autoanalyze": row[9].isoformat() if row[9] else None,
            })
        
        return tables
    except Exception as e:
        logger.error(f"Error getting table statistics: {e}")
        return []


async def analyze_connection_pool(db: AsyncSession) -> Dict[str, Any]:
    """Analyze current database connection pool status."""
    try:
        conn_query = text("""
            SELECT 
                count(*) AS total_connections,
                count(*) FILTER (WHERE state = 'active') AS active,
                count(*) FILTER (WHERE state = 'idle') AS idle,
                count(*) FILTER (WHERE state = 'idle in transaction') AS idle_in_transaction,
                count(*) FILTER (WHERE state IS NULL) AS unknown,
                max(EXTRACT(EPOCH FROM (now() - state_change)))::int AS max_idle_seconds,
                avg(EXTRACT(EPOCH FROM (now() - state_change)))::int AS avg_idle_seconds
            FROM pg_stat_activity
            WHERE datname = current_database()
        """)
        
        result = await db.execute(conn_query)
        row = result.fetchone()
        
        # Get max connections setting
        max_conn_result = await db.execute(text("SHOW max_connections"))
        max_connections = int(max_conn_result.scalar())
        
        total = row[0]
        utilization_pct = round(total / max_connections * 100, 1) if max_connections > 0 else 0
        
        return {
            "total_connections": total,
            "active": row[1],
            "idle": row[2],
            "idle_in_transaction": row[3],
            "unknown": row[4],
            "max_idle_seconds": row[5],
            "avg_idle_seconds": row[6],
            "max_connections": max_connections,
            "utilization_percent": utilization_pct,
            "status": "healthy" if utilization_pct < 80 else ("warning" if utilization_pct < 95 else "critical"),
            "recommendation": _get_pool_recommendation(utilization_pct, row[3]),
        }
    except Exception as e:
        logger.error(f"Error analyzing connection pool: {e}")
        return {"status": "error", "error": str(e)}


def _get_pool_recommendation(utilization_pct: float, idle_in_tx: int) -> Optional[str]:
    """Generate connection pool recommendation."""
    if idle_in_tx > 5:
        return (
            f"Found {idle_in_tx} idle-in-transaction connections. "
            "These block database resources. Check for uncommitted transactions."
        )
    if utilization_pct > 90:
        return (
            f"Connection utilization at {utilization_pct}%. "
            "Consider increasing max_connections or using connection pooling (PgBouncer)."
        )
    if utilization_pct > 70:
        return (
            f"Connection utilization at {utilization_pct}%. "
            "Monitor closely and consider scaling if growth continues."
        )
    return None


def _format_bytes(num_bytes: int) -> str:
    """Format bytes to human-readable string."""
    for unit in ("B", "KB", "MB", "GB"):
        if abs(num_bytes) < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"
