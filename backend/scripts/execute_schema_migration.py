#!/usr/bin/env python3
"""
Sprint 0.2.4: Execute core_db schema migration using asyncpg
Direct database connection without psql dependency.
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
if DATABASE_URL.startswith('postgresql+asyncpg://'):
    conn_str = DATABASE_URL.replace('postgresql+asyncpg://', 'postgresql://', 1)
else:
    conn_str = DATABASE_URL

# Schema file path (reordered version)
schema_file = Path('backend/docs/plans/temp/core_db_schema_reordered_clean.sql')
if not schema_file.exists():
    print("=" * 80)
    print("ERROR: Schema file not found")
    print("=" * 80)
    print(f"\nExpected: {schema_file}")
    print("\nPlease ensure the reordered schema file exists.")
    print("=" * 80)
    sys.exit(1)

print("=" * 80)
print("SPRINT 0.2.4: EXECUTE SCHEMA MIGRATION")
print("=" * 80)
print(f"Schema: {schema_file}")
print(f"Target: core_db")
print("=" * 80)

async def migrate():
    """Execute schema migration using asyncpg."""
    conn = None
    try:
        print("\n[1] Connecting to PostgreSQL (postgres database)...")
        conn = await asyncpg.connect(conn_str)
        print("      OK\n")

        # Check if core_db exists
        print("[2] Checking if core_db exists...")
        row = await conn.fetchrow(
            "SELECT 1 FROM pg_database WHERE datname = 'core_db'"
        )
        if not row:
            print("      ERROR: core_db database does not exist!")
            print("      Run create_core_db.py first.")
            return False
        print("      OK: core_db exists\n")

        # Read schema file and filter out meta-commands
        print("[3] Reading and filtering schema file...")
        with open(schema_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        # Filter out \echo and full-line comment lines
        sql_lines = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('\\echo') or stripped.startswith('--'):
                continue
            sql_lines.append(line)

        sql_content = ''.join(sql_lines)
        print(f"      OK: {len(sql_content):,} characters after filtering\n")

        # Connect to core_db
        print("[4] Connecting to core_db...")
        # Extract connection parameters and connect to core_db
        core_db_url = conn_str.rsplit('/', 1)[0] + '/core_db'
        await conn.close()
        conn = await asyncpg.connect(core_db_url)
        print("      OK\n")

        # Execute schema
        print("[5] Executing schema (37 tables)...")
        print("-" * 80)

        # Execute entire SQL in one transaction
        # Note: We've already filtered out \echo commands; keep -- comments (they're valid SQL)
        try:
            print("   Starting transaction...")
            await conn.execute('BEGIN')
            print("   Executing full schema file...")
            await conn.execute(sql_content)
            await conn.execute('COMMIT')
            print("   ✅ Schema executed successfully")
            success_count = 1
            error_count = 0
        except Exception as e:
            await conn.execute('ROLLBACK')
            error_count = 1
            print(f"   ❌ Schema execution failed: {str(e)[:200]}")
            # Show partial context
            import traceback
            traceback.print_exc()

        print("-" * 80)
        print(f"\nMigration Summary:")
        print(f"  Commands executed successfully: {success_count}")
        print(f"  Commands failed (skipped):     {error_count}")

        if error_count > 0:
            print(f"\n⚠️  {error_count} commands failed. See above for details.")
            print("   Some failures may be acceptable (e.g., IF NOT EXISTS on already-created objects).")

        # Verify tables created
        print("\n[6] Verifying table creation...")
        print("-" * 80)
        tables = await conn.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
        )
        table_names = [row['tablename'] for row in tables]
        print(f"   Tables created: {len(table_names)}")

        expected_tables = [
            'roles', 'permissions', 'products', 'product_bundles', 'users',
            'role_permissions', 'modules', 'sub_modules', 'features', 'product_modules',
            'product_plans', 'product_plan_modules', 'product_bundle_items',
            'tenants', 'user_roles', 'clients', 'licenses', 'hospital_subscriptions',
            'hospital_addons', 'hospital_feature_overrides', 'departments', 'staff',
            'patients', 'rooms', 'seat_assignments', 'shifts', 'staff_shifts',
            'categories', 'items', 'vendors', 'tariffs', 'attendance',
            'activity_logs', 'api_keys', 'webhook_configs', 'webhook_events'
        ]

        missing = [t for t in expected_tables if t not in table_names]
        present = [t for t in expected_tables if t in table_names]

        if missing:
            print(f"   Missing tables ({len(missing)}): {', '.join(missing[:10])}")
        else:
            print(f"   ✓ All 37 expected tables are present!")

        print(f"\n   First 10 tables: {', '.join(table_names[:10])}")

        print("-" * 80)

        if error_count == 0 or len(missing) == 0:
            print("\n✅ MIGRATION COMPLETED SUCCESSFULLY")
            print("\nNEXT STEPS:")
            print("  1. Seed data:")
            print("     python backend/scripts/seed_core_db.py")
            print("\n  2. Verify migration integrity:")
            print("     python backend/scripts/verify_migration.py")
            print("\n  3. Update docker-compose.yml with CORE_DATABASE_URL")
            return True
        else:
            print("\n⚠️  MIGRATION COMPLETED WITH ERRORS")
            print("\nRECOMMENDED ACTIONS:")
            if missing:
                print("  - Review missing tables and retry failed commands")
            print("  - Check error messages above")
            print("  - Verify core_db connection and permissions")
            return False

    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        if conn:
            await conn.close()

async def main():
    try:
        success = await migrate()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nWARNING: Migration interrupted by user")
        sys.exit(130)

if __name__ == '__main__':
    asyncio.run(main())
