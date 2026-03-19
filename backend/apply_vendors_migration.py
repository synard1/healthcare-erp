"""
Script to apply vendors table migration to Supabase database.
"""
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import text, event
from sqlalchemy.pool import NullPool
from app.core.config import settings

async def apply_migration():
    # Read the migration SQL file
    import os
    migration_file = os.path.join(os.path.dirname(__file__), "..", "supabase", "migrations", "20260314000001_add_vendors_table.sql")
    migration_file = os.path.abspath(migration_file)
    with open(migration_file, 'r') as f:
        sql_content = f.read()

    # Split into individual statements - more robust parsing
    statements = []
    current = []
    for line in sql_content.split('\n'):
        line = line.strip()
        if not line or line.startswith('--'):
            continue
        current.append(line)
        if line.endswith(';'):
            statements.append(' '.join(current))
            current = []

    # Create engine with statement_cache=0 for Supabase/PgBouncer compatibility
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        poolclass=NullPool,  # Disable connection pooling
        connect_args={"statement_cache_size": 0}  # Disable statement caching
    )

    async with engine.connect() as conn:
        try:
            print("Applying vendors table migration...")
            # Enable autocommit for DDL statements
            await conn.execution_options(isolation_level="AUTOCOMMIT")

            for stmt in statements:
                stmt_clean = stmt.rstrip(';')
                if not stmt_clean:
                    continue
                try:
                    await conn.execute(text(stmt_clean))
                    print(f"  OK: {stmt_clean[:60]}...")
                except Exception as e:
                    if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
                        print(f"  SKIP: {stmt_clean[:60]}... (already exists)")
                    else:
                        print(f"  ERROR: {stmt_clean[:60]}... -> {e}")
                        raise

            print("\nMigration completed successfully!")
        except Exception as e:
            print(f"\nMigration failed: {e}")
            raise
        finally:
            await engine.dispose()

if __name__ == "__main__":
    asyncio.run(apply_migration())
