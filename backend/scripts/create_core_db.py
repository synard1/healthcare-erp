#!/usr/bin/env python3
"""
Sprint 0.2.3: Create core_db PostgreSQL database
"""

import asyncio
import sys
import io
from pathlib import Path

# Fix Windows Unicode issues - force UTF-8
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

try:
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy import text
except ImportError:
    print("=" * 80)
    print("Missing dependencies: sqlalchemy and asyncpg required")
    print("=" * 80)
    print("\nInstall them with:")
    print("  cd backend")
    print("  pip install sqlalchemy asyncpg")
    print("=" * 80)
    sys.exit(1)

# Load .env
env_path = Path('backend/.env')
if not env_path.is_file():
    env_path = Path('.env')
    if not env_path.is_file():
        print("=" * 80)
        print("ERROR: Cannot find .env file")
        print("=" * 80)
        sys.exit(1)

env_vars = {}
with open(env_path, encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#'):
            parts = line.split('=', 1)
            if len(parts) == 2:
                key, value = parts
                env_vars[key.strip()] = value.strip()

DATABASE_URL = env_vars.get('DATABASE_URL')
if not DATABASE_URL:
    print("=" * 80)
    print("ERROR: DATABASE_URL not set in .env")
    print("=" * 80)
    print("\nAdd to backend/.env:")
    print("  DATABASE_URL=postgresql+asyncpg://user:pass@host:port/database")
    print("=" * 80)
    sys.exit(1)

print("=" * 80)
print("SPRINT 0.2.3: CREATE core_db DATABASE")
print("=" * 80)
print(f"Connecting to: {DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL}")
print("=" * 80)

# Detect Supabase
is_supabase = 'supabase' in DATABASE_URL.lower() or 'pooler.supabase.com' in DATABASE_URL

async def create_database():
    """Create core_db database."""
    try:
        engine = create_async_engine(DATABASE_URL, echo=False, future=True)
        async with engine.connect() as conn:
            print("\n[1] Checking if core_db already exists...")
            result = await conn.execute(text("""
                SELECT 1 FROM pg_database WHERE datname = 'core_db'
            """))
            exists = result.scalar() is not None

            if exists:
                print("WARNING: core_db already exists")
                resp = input("   Drop and recreate? (y/N): ").strip().lower()
                if resp == 'y':
                    print("   Terminating existing connections...")
                    await conn.execute(text("""
                        SELECT pg_terminate_backend(pid)
                        FROM pg_stat_activity
                        WHERE datname = 'core_db' AND pid <> pg_backend_pid()
                    """))
                    await conn.execute(text("DROP DATABASE IF EXISTS core_db"))
                    await conn.commit()
                    print("   OK: Dropped existing core_db")
                else:
                    print("   Skipping database creation.")
                    return True
            else:
                print("OK: core_db will be created")

            print("\n[2] Creating database core_db...")
            try:
                await conn.execute(text("CREATE DATABASE core_db"))
                await conn.commit()
                print("OK: Database created")
            except Exception as e:
                print(f"ERROR: Failed to create database: {e}")
                if is_supabase:
                    print("\nNOTE: Supabase pooler may block CREATE DATABASE.")
                    print("Alternative: Create via Supabase dashboard:")
                    print("  1. Go to https://app.supabase.com → Your Project")
                    print("  2. Database → Connections")
                    print("  3. Click 'Create a new database'")
                    print("  4. Name: core_db, Version: 15+")
                    print("  5. Wait for creation, then continue.")
                return False

            print("\n[3] Setting database owner...")
            try:
                await conn.execute(text("ALTER DATABASE core_db OWNER TO postgres"))
                await conn.commit()
                print("OK: Owner set to postgres")
            except Exception as e:
                print(f"WARNING: Could not set owner: {e}")

            print("\n[4] Verifying creation...")
            result = await conn.execute(text("""
                SELECT datname, datdba::regrole, datistemplate
                FROM pg_database
                WHERE datname = 'core_db'
            """))
            row = result.fetchone()
            if row:
                print(f"   Database: {row[0]}")
                print(f"   Owner: {row[1]}")
                print(f"   Is template: {row[2]}")
            else:
                print("ERROR: Database not found!")
                return False

        await engine.dispose()
        print("\n" + "=" * 80)
        print("SUCCESS: core_db created")
        print("=" * 80)
        print("\nNEXT STEPS:")
        print("  1. Execute schema (0.2.4):")
        print("     python backend/scripts/run_migration.py")
        print("\n  2. Verify tables:")
        print("     psql -U postgres -d core_db -c '\\dt'")
        print("\n  3. Seed data (0.2.5):")
        print("     python backend/scripts/seed_core_db.py")
        print("\n  4. Verify migration (0.2.7):")
        print("     python backend/scripts/verify_migration.py")
        print("\n  5. Update docker-compose.yml with CORE_DATABASE_URL")
        print("=" * 80)
        return True

    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    try:
        success = await create_database()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nWARNING: Interrupted")
        sys.exit(130)

if __name__ == '__main__':
    asyncio.run(main())
