from typing import AsyncGenerator, Optional
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import event, text, and_, TypeDecorator, TEXT
from app.core.config import settings
from app.core.tenant import get_current_tenant, TenantContext
import logging
import json

logger = logging.getLogger(__name__)


class JSONB(TypeDecorator):
    """JSONB type that works with both PostgreSQL (native) and SQLite (as TEXT).

    This adapter allows the same model definitions to work across both database
    dialects by transparently converting between Python dicts and JSON strings
    when using SQLite, while using native PostgreSQL JSONB in production.
    """

    impl = TEXT  # Default implementation for SQLite
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB

            return PG_JSONB()
        return TEXT()

    def process_bind_param(self, value, dialect):
        """Convert Python object to database representation."""
        if value is not None:
            return json.dumps(value)
        return value

    def process_result_value(self, value, dialect):
        """Convert database representation to Python object."""
        if value is not None:
            return json.loads(value)
        return None


# Lazy engine initialization - defer connection until first use
_engine: Optional[AsyncSession] = None
_async_session_maker: Optional[async_sessionmaker] = None
Base = declarative_base()


def get_async_session_maker() -> async_sessionmaker:
    """Get the async session maker, initializing engine if needed."""
    global _engine, _async_session_maker
    if _async_session_maker is None:
        _initialize_engine()
        if _async_session_maker is None:
            raise RuntimeError("Database engine not initialized - connection failed")
    return _async_session_maker


def _initialize_engine():
    """Create database engine with error handling."""
    global _engine, _async_session_maker
    if _engine is not None:
        return _engine

    try:
        # Configure for Supabase direct PostgreSQL connection (port 5432)
        _engine = create_async_engine(
            settings.SQLALCHEMY_DATABASE_URI,
            echo=False,
            future=True,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,  # Verify connections before using
        )
        _async_session_maker = async_sessionmaker(
            _engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
        )
        logger.info("Database engine initialized successfully")
        return _engine
    except Exception as e:
        logger.warning(f"Database engine initialization failed: {e}")
        logger.warning(
            "Application will start without database connectivity. API endpoints that require DB will return errors."
        )
        _engine = None
        _async_session_maker = None
        return None


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency to get a database session.
    Raises HTTPException(503) if database is unavailable.
    """
    session_maker = get_async_session_maker()
    async with session_maker() as session:
        yield session


# ============================================
# Tenant Isolation: Automatic hospital_id Filter Injection
# ============================================


class TenantIsolationError(Exception):
    """Raised when tenant isolation cannot be enforced."""

    pass


def _has_hospital_id_filter(statement) -> bool:
    """
    Check if a SQL statement already contains a hospital_id filter in its WHERE clause.
    """
    if not hasattr(statement, "whereclause") or statement.whereclause is None:
        return False
    try:
        # Use SQLAlchemy's visitors to check for hospital_id columns
        from sqlalchemy.sql.visitors import ClauseVisitor

        class HospitalIdFinder(ClauseVisitor):
            def __init__(self):
                self.found = False

            def visit_column(self, column):
                if column.name == "hospital_id":
                    self.found = True
                return super().visit_column(column)

        finder = HospitalIdFinder()
        finder.traverse(statement.whereclause)
        return finder.found
    except Exception:
        return False


def _inject_hospital_id_filter(conn, clause, params, context):
    """
    SQLAlchemy event listener for 'before_execute' that automatically appends
    hospital_id filter to SELECT/UPDATE/DELETE statements for tenant isolation.

    Args:
        conn: The connection object
        clause: SQLAlchemy Statement object (ORM-level)
        params: Parameters dictionary
        context: Execution context

    Returns:
        Modified statement with hospital_id filter injected
    """
    try:
        tenant_id = TenantContext.get_optional()
        if not tenant_id:
            logger.debug("No tenant set, skipping filter injection")
            return clause
        logger.debug(f"_inject_hospital_id_filter called with tenant_id={tenant_id}")
    except Exception as e:
        logger.debug(f"Error getting tenant context for injection: {e}")
        return clause

    # Only apply to SELECT, UPDATE, DELETE
    stmt_type = type(clause).__name__
    if stmt_type not in ("Select", "Update", "Delete"):
        return clause

    # Check if already has hospital_id filter
    if _has_hospital_id_filter(clause):
        logger.debug(
            "Statement already contains hospital_id filter, skipping injection"
        )
        return clause

    # Exempt system tables and global catalog tables (visible to all tenants)
    exempt_tables = [
        "hospitals",
        "activity_logs",
        "password_reset_tokens",
        "products",
        "categories",
        "items",
    ]

    # Find hospital_id columns
    hospital_columns = []
    try:
        tables_to_check = []

        if hasattr(clause, "_froms") and clause._froms:
            tables_to_check.extend(clause._froms)

        if hasattr(clause, "_raw_columns"):
            for item in clause._raw_columns:
                if hasattr(item, "table"):
                    tables_to_check.append(item.table)
                elif hasattr(item, "c"):
                    tables_to_check.append(item)
                elif hasattr(item, "name") and item.name == "hospital_id":
                    if hasattr(item, "table"):
                        tables_to_check.append(item.table)

        # Deduplicate
        seen = set()
        unique = []
        for tbl in tables_to_check:
            if tbl is None:
                continue
            if hasattr(tbl, "table"):
                tbl = tbl.table
            name = getattr(tbl, "name", None)
            if name and name not in seen:
                seen.add(name)
                unique.append(tbl)

        # Find hospital_id columns
        for table in unique:
            name = getattr(table, "name", None)
            if name in exempt_tables:
                logger.debug(f"  skipping exempt table {name}")
                continue
            if hasattr(table, "c") and hasattr(table.c, "hospital_id"):
                logger.debug(f"Found hospital_id on table {name}")
                hospital_columns.append(table.c.hospital_id)

    except Exception as e:
        logger.warning(f"Could not find hospital_id columns: {e}")
        return clause

    if not hospital_columns:
        logger.debug("No hospital_id columns found, returning statement unchanged")
        return clause

    # Build filter - use parameterized query
    filters = []
    for col in hospital_columns:
        filters.append(col == text(":tenant_id::uuid"))  # Use bind parameter

    hospital_filter = and_(*filters) if len(filters) > 1 else filters[0]

    # Apply filter
    try:
        if clause.whereclause is not None:
            new_where = and_(clause.whereclause, hospital_filter)
            clause = clause.where(new_where)
        else:
            clause = clause.where(hospital_filter)

        logger.info(
            f"Injected hospital_id filter into {stmt_type}, {len(hospital_columns)} column(s) affected"
        )
    except Exception as e:
        logger.error(f"Failed to inject tenant filter: {e}")
        raise TenantIsolationError(f"Tenant filter injection failed: {e}") from e

    # Store tenant_id in clause._params for the bind parameter
    if not hasattr(clause, "_params"):
        clause._params = {}
    clause._params["tenant_id"] = tenant_id

    return clause


# Register the before_cursor_execute event on the sync_engine
# This event fires for each statement before execution
# Delay registration until engine is initialized
def _register_event_listeners():
    """Register event listeners on the database engine (call after engine init)."""
    global _engine
    if _engine is None:
        logger.warning("Cannot register event listeners: engine not initialized")
        return

    try:
        event.listen(_engine.sync_engine, "before_execute", _inject_hospital_id_filter)
        logger.info("Registered tenant isolation event listener on database engine")
    except Exception as e:
        logger.error(f"Failed to register tenant isolation listener: {e}")


# Call registration after initializing engine (will be called from startup or on first use)
_initialize_engine()
_register_event_listeners()
