#!/usr/bin/env python3
"""
Apply the webhook_events table migration to Supabase.

This script creates the webhook_events table if it doesn't exist,
with the correct schema matching the SQLAlchemy model.

Usage:
    python apply_webhook_migration.py

Requires:
    - backend/.env file with SUPABASE credentials
    - or SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY environment variables
"""
import os
import sys
import asyncio
from pathlib import Path

# Add backend to path
current_path = Path(__file__).parent
sys.path.append(str(current_path))

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import text

# Load environment
env_file = current_path / '.env'
if not env_file.exists():
    env_file = current_path.parent / '.env'
if env_file.exists():
    load_dotenv(env_file)

# Get Supabase connection details
# For Supabase, use the connection pooler with service role key
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_SERVICE_ROLE_KEY = os.getenv('SUPABASE_SERVICE_ROLE_KEY')

if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
    print("ERROR: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set")
    print("Check backend/.env file")
    sys.exit(1)

# Extract project reference from URL to construct connection string
# Supabase URL format: https://[project-ref].supabase.co
# Pooler connection: postgresql://postgres.[project-ref]:[password]@[region].pooler.supabase.com:6543/postgres
# The service role key is used as the password after the project ref
import re

match = re.match(r'https://([a-zA-Z0-9]+)\.supabase\.co', SUPABASE_URL)
if not match:
    print(f"ERROR: Invalid SUPABASE_URL format: {SUPABASE_URL}")
    sys.exit(1)

project_ref = match.group(1)

# We need to parse the DATABASE_URL from .env since it has the correct pooler format
database_url = os.getenv('DATABASE_URL')
if not database_url:
    # Construct from parts if DATABASE_URL not set
    # Default region usually aws-1-ap-northeast-2 or similar
    # For simplicity, we'll extract from existing .env if possible
    print("ERROR: DATABASE_URL must be set in backend/.env")
    print("Example: postgresql+asyncpg://postgres.byxkyzmhxyxtuykrvare:[SUPABASE_SERVICE_ROLE_KEY]@aws-1-ap-northeast-2.pooler.supabase.com:6543/postgres")
    sys.exit(1)

# Use the asyncpg driver
if database_url.startswith('postgresql+asyncpg://'):
    engine_url = database_url
else:
    # If using regular postgresql, convert to asyncpg
    engine_url = database_url.replace('postgresql://', 'postgresql+asyncpg://', 1)

print(f"Connecting to database...")
engine = create_async_engine(engine_url, echo=False)

# Migration SQL (updated with hospital_id foreign key)
MIGRATION_SQL = """
-- Migration: Add webhook_events table for reliable webhook delivery
-- Purpose: Track webhook events, delivery attempts, and retry logic with exponential backoff

-- First check if table already exists
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'webhook_events') THEN
        -- Create the webhook_events table with hospital_id foreign key
        CREATE TABLE public.webhook_events (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            event_type VARCHAR(100) NOT NULL,
            hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
            payload JSONB NOT NULL,
            target_url VARCHAR(500) NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'pending',
            max_retries INTEGER NOT NULL DEFAULT 5,
            retry_count INTEGER NOT NULL DEFAULT 0,
            last_attempt_at TIMESTAMPTZ NULL,
            next_retry_at TIMESTAMPTZ NULL,
            last_response_status INTEGER NULL,
            last_response_body TEXT NULL,
            last_error TEXT NULL,
            dead_letter_reason TEXT NULL,
            dead_lettered_at TIMESTAMPTZ NULL,
            delivery_duration_ms INTEGER NULL,
            first_attempt_at TIMESTAMPTZ NULL,
            signature_secret VARCHAR(255) NULL,
            event_id VARCHAR(100) NOT NULL UNIQUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );

        -- Create indexes
        CREATE INDEX idx_webhook_status_next_retry ON public.webhook_events(status, next_retry_at);
        CREATE INDEX idx_webhook_hospital_event ON public.webhook_events(hospital_id, event_type);
        CREATE INDEX idx_webhook_event_type ON public.webhook_events(event_type);
        CREATE INDEX idx_webhook_created ON public.webhook_events(created_at);

        -- Enable Row Level Security
        ALTER TABLE public.webhook_events ENABLE ROW LEVEL SECURITY;

        -- Create RLS policy: Users can only access their hospital's data
        CREATE POLICY "Users can access own hospital webhooks" ON public.webhook_events
            USING (hospital_id = current_setting('app.current_hospital_id')::UUID);

        RAISE NOTICE 'webhook_events table created successfully';
    ELSE
        RAISE NOTICE 'webhook_events table already exists';
    END IF;
END
$$;
"""

async def apply_migration():
    """Apply the migration to the database."""
    try:
        async with engine.connect() as conn:
            print("Applying webhook_events migration...")
            result = await conn.execute(text(MIGRATION_SQL))

            # Check if there were any notices
            if result.rowcount >= 0:
                print("✓ Migration applied successfully")

                # Verify table exists
                verify_sql = """
                SELECT table_name, column_name, data_type
                FROM information_schema.columns
                WHERE table_name = 'webhook_events'
                ORDER BY ordinal_position;
                """
                result2 = await conn.execute(text(verify_sql))
                columns = result2.fetchall()

                if columns:
                    print(f"\n✓ webhook_events table created with {len(columns)} columns:")
                    for col in columns:
                        print(f"  - {col.column_name}: {col.data_type}")
                else:
                    print("\n⚠ Table exists but has no columns (unexpected)")

            await conn.commit()
            print("\n✓ Migration committed")

    except Exception as e:
        print(f"\n✗ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        await engine.dispose()

if __name__ == '__main__':
    asyncio.run(apply_migration())
