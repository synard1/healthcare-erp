#!/usr/bin/env python3
"""
Sprint 0.2.4: Run migration - Execute core_db schema

Executes the DDL file (core_db_schema.sql) against the core_db database.
Creates all 37 tables, indexes, and constraints.

Usage:
    python backend/scripts/run_migration.py

Requires:
    - core_db database must exist
    - psql command-line tool (preferred)
    - OR asyncpg + asyncpg (Python fallback)
"""

import asyncio
import sys
import io
import os
from pathlib import Path

# Fix Windows Unicode
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

schema_file = Path('backend/docs/plans/temp/core_db_schema.sql')
env_path = Path('backend/.env')

if not schema_file.exists():
    print("=" * 80)
    print("ERROR: Schema file not found")
    print("=" * 80)
    print(f"\nExpected: {schema_file}")
    print("\nCheck that you are in the project root directory.")
    sys.exit(1)

if not env_path.exists():
    print("=" * 80)
    print("ERROR: .env file not found")
    print("=" * 80)
    print(f"\nExpected: {env_path}")
    sys.exit(1)

print("=" * 80)
print("SPRINT 0.2.4: EXECUTE SCHEMA MIGRATION")
print("=" * 80)
print(f"Schema: {schema_file}")
print(f"Target: core_db")
print("=" * 80)

# Load environment variables
env_vars = {}
with open(env_path, encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#'):
            parts = line.split('=', 1)
            if len(parts) == 2:
                env_vars[parts[0].strip()] = parts[1].strip()

DATABASE_URL = env_vars.get('DATABASE_URL')
if not DATABASE_URL:
    print("\nERROR: DATABASE_URL must be set in backend/.env")
    sys.exit(1)

# Convert to psycopg2/pg connection string format
# Remove asyncpg prefix if present
conn_str = DATABASE_URL.replace('postgresql+asyncpg://', 'postgresql://', 1)

async def migrate_via_psql():
    """Run migration using psql command-line tool."""
    import subprocess

    print("\nMethod: Using psql command-line tool")
    print("-" * 80)

    # Check psql exists
    try:
        subprocess.run(['psql', '--version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("ERROR: psql not found in PATH")
        print("\nInstall PostgreSQL client:")
        print("  - Windows: https://www.postgresql.org/download/windows/")
        print("  - macOS: brew install libpq")
        print("  - Linux: sudo apt-get install postgresql-client")
        return False

    # Parse connection string for psql
    # Format: postgresql://user:password@host:port/dbname
    if conn_str.startswith('postgresql://'):
        # Extract components
        rest = conn_str[13:]  # Remove 'postgresql://'
        if '@' in rest:
            user_pass, host_port_db = rest.split('@', 1)
            if ':' in user_pass:
                user, password = user_pass.split(':', 1)
            else:
                user = user_pass
                password = ''
            if '/' in host_port_db:
                host_port, dbname = host_port_db.split('/', 1)
            else:
                host_port = host_port_db
                dbname = 'postgres'
            if ':' in host_port:
                host, port = host_port.split(':')
            else:
                host = host_port
                port = '5432'
        else:
            print("ERROR: Invalid connection string format")
            return False
    else:
        print("ERROR: DATABASE_URL must start with postgresql://")
        return False

    # Set password environment variable
    env = os.environ.copy()
    if password:
        env['PGPASSWORD'] = password

    # Build command - connect to core_db, not the original database
    cmd = ['psql', '-h', host, '-p', port, '-U', user, '-d', 'core_db', '-q', '-f', str(schema_file)]

    print(f"Connecting to: {host}:{port}")
    print(f"Database: core_db")
    print(f"User: {user}")
    print(f"Schema file: {schema_file}")
    print("\nExecuting migration...")
    print("-" * 80)

    try:
        result = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )

        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)

        if result.returncode != 0:
            print(f"\n❌ Migration failed with exit code {result.returncode}")
            return False
    except subprocess.TimeoutExpired:
        print("\n❌ Migration timed out after 5 minutes")
        return False
    except Exception as e:
        print(f"\n❌ Error executing psql: {e}")
        return False

    print("-" * 80)
    print("✅ Migration completed successfully")
    return True

async def migrate_via_asyncpg():
    """Run migration using asyncpg directly (fallback if psql not available)."""
    try:
        import asyncpg
    except ImportError:
        print("ERROR: asyncpg not installed. Install with: pip install asyncpg")
        return False

    print("\nMethod: Using asyncpg (Python)")
    print("-" * 80)

    # Read schema file
    print(f"Reading schema file ({schema_file}...)")
    with open(schema_file, 'r', encoding='utf-8') as f:
        sql_commands = f.read()

    # Split into individual commands (separated by semicolons)
    # This is simplistic but works for our DDL
    commands = [cmd.strip() for cmd in sql_commands.split(';') if cmd.strip() and not cmd.strip().startswith('--')]

    print(f"Found {len(commands)} SQL commands to execute")
    print("Connecting to core_db...")

    # Connect to core_db (not postgres)
    target_db_url = conn_str.rsplit('/', 1)[0] + '/core_db'
    conn = None
    try:
        conn = await asyncpg.connect(target_db_url)
        print("Connected\n")

        # Execute each command
        success_count = 0
        error_count = 0

        for i, cmd in enumerate(commands, 1):
            if not cmd or cmd.startswith('--'):
                continue
            try:
                await conn.execute(cmd)
                success_count += 1
                if i % 10 == 0:
                    print(f"  Progress: {i}/{len(commands)} commands executed...")
            except Exception as e:
                error_count += 1
                print(f"  Warning: Command {i} failed: {str(e)[:100]}")

        await conn.close()

        print("-" * 80)
        print(f"Migration summary:")
        print(f"  Commands executed: {success_count}")
        print(f"  Errors (skipped): {error_count}")

        if error_count > 0:
            print("\n⚠️  Some commands failed, but migration may still be usable.")
            print("   Check table creation with: psql -U postgres -d core_db -c '\\dt'")
            return False  # Still considered failure, but we don't exit
        else:
            print("✅ All commands executed successfully")
            return True

    except Exception as e:
        print(f"\n❌ Error: {e}")
        if conn:
            await conn.close()
        return False

async def main():
    print("\nStarting migration...\n")

    # Try psql first (more reliable for DDL)
    print("=" * 80)
    print("Attempting migration via psql...")
    print("=" * 80)

    # Since we're in async context, run psql in subprocess
    loop = asyncio.get_running_loop()
    success = await loop.run_in_executor(None, migrate_via_psql)

    if not success:
        # psql failed or not available - try asyncpg
        print("\n" + "=" * 80)
        print("psql method failed or unavailable. Trying asyncpg...")
        print("=" * 80)
        success = await migrate_via_asyncpg()

    if success:
        print("\n" + "=" * 80)
        print("✅ MIGRATION COMPLETE")
        print("=" * 80)
        print("\nVerify with:")
        print("  psql -U postgres -d core_db -c '\\dt'")
        print("\nShould list 37 tables.")
        print("\nThen seed data:")
        print("  python backend/scripts/seed_core_db.py")
        print("=" * 80)
    else:
        print("\n" + "=" * 80)
        print("❌ MIGRATION FAILED OR INCOMPLETE")
        print("=" * 80)
        print("\nTroubleshooting:")
        print("  1. Verify core_db exists in Supabase Dashboard")
        print("  2. Check your database credentials in backend/.env")
        print("  3. Try manual SQL execution in Supabase SQL Editor")
        print("     (Copy contents of core_db_schema.sql and run there)")
        print("  4. Check for errors above")
        print("=" * 80)

    sys.exit(0 if success else 1)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nWARNING: Migration interrupted")
        sys.exit(130)
