#!/usr/bin/env python3
"""
Sprint 0.2.3: Create core_db database - Direct execution
Uses asyncpg with autocommit to execute CREATE DATABASE outside transaction.
"""

import asyncio
import sys
import io
from pathlib import Path

# Fix Windows Unicode
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

try:
    import asyncpg
except ImportError:
    print("=" * 80)
    print("Missing dependency: asyncpg")
    print("=" * 80)
    print("\nInstall with:")
    print("  pip install asyncpg")
    print("\nOr if using a virtual environment:")
    print("  cd backend")
    print("  source venv/bin/activate   # Linux/Mac")
    print("  venv\\Scripts\\activate     # Windows")
    print("  pip install asyncpg")
    print("=" * 80)
    sys.exit(1)

# Load .env file
env_path = Path('backend/.env')
if not env_path.exists():
    print("=" * 80)
    print("ERROR: backend/.env file not found")
    print("=" * 80)
    print("\nRun this script from the project root directory.")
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
    print("ERROR: DATABASE_URL not set in backend/.env")
    print("=" * 80)
    print("\nAdd this line to backend/.env:")
    print("  DATABASE_URL=postgresql+asyncpg://postgres.byxkyzmhxyxtuykrvare:[YOUR_PASSWORD]@aws-1-ap-northeast-2.pooler.supabase.com:5432/postgres")
    print("\nReplace [YOUR_PASSWORD] with your actual password from Supabase.")
    print("=" * 80)
    sys.exit(1)

# Convert SQLAlchemy URL to asyncpg URL
# postgresql+asyncpg://user:pass@host:port/dbname -> postgresql://user:pass@host:port/dbname
if DATABASE_URL.startswith('postgresql+asyncpg://'):
    conn_str = DATABASE_URL.replace('postgresql+asyncpg://', 'postgresql://', 1)
else:
    conn_str = DATABASE_URL

print("=" * 80)
print("SPRINT 0.2.3: CREATE core_db DATABASE")
print("=" * 80)
print(f"Target: {conn_str.split('@')[-1] if '@' in conn_str else conn_str}")
print("=" * 80)

async def create_core_db():
    """Create core_db database using asyncpg with autocommit."""
    conn = None
    try:
        print("\n[1] Connecting to PostgreSQL...")
        conn = await asyncpg.connect(conn_str)
        print("      OK\n")

        # Check if core_db already exists
        print("[2] Checking if core_db exists...")
        row = await conn.fetchrow(
            "SELECT 1 FROM pg_database WHERE datname = 'core_db'"
        )
        if row:
            print("      WARNING: core_db already exists")
            resp = input("      Drop and recreate? (y/N): ").strip().lower()
            if resp == 'y':
                print("      Terminating existing connections...")
                # Must run outside transaction too
                await conn.execute("""
                    SELECT pg_terminate_backend(pid)
                    FROM pg_stat_activity
                    WHERE datname = 'core_db' AND pid <> pg_backend_pid()
                """)
                await conn.execute("DROP DATABASE IF EXISTS core_db")
                print("      OK: Dropped\n")
            else:
                print("      Skipping creation.\n")
                return True
        else:
            print("      OK: core_db not found, will create\n")

        # Create database - MUST be outside transaction
        print("[3] Creating database 'core_db'...")
        try:
            await conn.execute("CREATE DATABASE core_db")
            print("      OK: Database created\n")
        except asyncpg.InternalServerError as e:
            if "cannot run inside a transaction block" in str(e).lower():
                print("      ERROR: Transaction block error")
                print("      This should not happen with autocommit connection.")
                print("      Check PostgreSQL configuration.")
                return False
            raise

        # Set owner (optional)
        print("[4] Setting database owner...")
        try:
            await conn.execute("ALTER DATABASE core_db OWNER TO postgres")
            print("      OK: Owner set to postgres\n")
        except Exception as e:
            print(f"      WARNING: Could not set owner: {e}\n")

        # Verify
        print("[5] Verifying creation...")
        row = await conn.fetchrow(
            "SELECT datname, datdba::regrole FROM pg_database WHERE datname = 'core_db'"
        )
        if row:
            print(f"      Database: {row[0]}")
            print(f"      Owner: {row[1]}")
            print("      OK\n")
        else:
            print("      ERROR: Database not found after creation!\n")
            return False

        print("=" * 80)
        print("SUCCESS: core_db created")
        print("=" * 80)
        print("\nNEXT STEPS:")
        print("  1. Execute schema (Sprint 0.2.4):")
        print("     python backend/scripts/run_migration.py")
        print("\n  2. Verify 37 tables exist:")
        print("     psql -U postgres -d core_db -c '\\dt'")
        print("\n  3. Seed data (Sprint 0.2.5):")
        print("     python backend/scripts/seed_core_db.py")
        print("\n  4. Verify migration (Sprint 0.2.7):")
        print("     python backend/scripts/verify_migration.py")
        print("\n  5. Update docker-compose.yml with CORE_DATABASE_URL")
        print("=" * 80)
        return True

    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        if conn:
            await conn.close()

async def main():
    try:
        success = await create_core_db()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nWARNING: Interrupted")
        sys.exit(130)

if __name__ == '__main__':
    asyncio.run(main())
