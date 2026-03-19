#!/usr/bin/env python3
"""
Export database schema and row counts from Supabase PostgreSQL.
Run: python scripts/export_schema_simple.py
"""

import asyncio
import os
import sys
from pathlib import Path
from sqlalchemy import text, inspect, create_async_engine
import csv
from datetime import datetime

# Load .env file manually
env_path = Path(__file__).parent.parent / '.env'
if not env_path.exists():
    print(f"ERROR: .env file not found at {env_path}")
    sys.exit(1)

env_vars = {}
with open(env_path) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#'):
            key, value = line.split('=', 1)
            env_vars[key.strip()] = value.strip()

DATABASE_URL = env_vars.get('DATABASE_URL')
if not DATABASE_URL:
    print("ERROR: DATABASE_URL not found in .env")
    sys.exit(1)

print(f"Connecting to database...")
# Create engine
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
)

async def export_schema():
    print("Connected! Inspecting database...")

    # Get inspector
    from sqlalchemy.ext.asyncio import AsyncConnection
    async with engine.connect() as conn:
        inspector = inspect(conn)

        # Get all tables
        tables = await inspector.get_table_names()
        print(f'Found {len(tables)} tables')
        print()

        # Ensure output directory exists
        output_dir = Path(__file__).parent.parent / 'docs' / 'plans' / 'temp'
        output_dir.mkdir(parents=True, exist_ok=True)

        # Export schema
        schema_path = output_dir / 'schema.sql'
        with open(schema_path, 'w', encoding='utf-8') as f:
            f.write('-- Database Schema Export\n')
            f.write(f'-- Generated: {datetime.now().isoformat()}\n')
            f.write(f'-- Database: hospital_erp\n\n')

            for table in sorted(tables):
                f.write(f'-- Table: {table}\n')
                f.write(f'CREATE TABLE IF NOT EXISTS {table} (\n')

                # Get columns
                columns = await inspector.get_columns(table)
                col_defs = []
                for col in columns:
                    col_name = col['name']
                    col_type = str(col['type'])
                    nullable = 'NULL' if col['nullable'] else 'NOT NULL'
                    default = f' DEFAULT {col["default"]}' if col.get('default') else ''
                    col_defs.append(f'    {col_name} {col_type}{nullable}{default}')

                f.write(',\n'.join(col_defs))
                f.write('\n);\n\n')

                # Get foreign keys
                fks = await inspector.get_foreign_keys(table)
                if fks:
                    for fk in fks:
                        constrained = ', '.join(fk['constrained_columns'])
                        referred = ', '.join(fk['referred_columns'])
                        f.write(f'-- FK: {constrained} -> {fk["referred_table"]}({referred})\n')
                f.write('\n')

        print(f'✓ Schema exported to {schema_path}')

        # Get row counts and sizes
        csv_path = output_dir / 'table_counts.csv'
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['table_name', 'estimated_rows', 'size_bytes', 'size_mb', 'estimated_size_gb'])

            print('\nTable sizes:')
            print('-' * 80)
            for table in sorted(tables):
                try:
                    # Row count
                    count_result = await conn.execute(text(f'SELECT COUNT(*) FROM {table}'))
                    count = count_result.scalar()

                    # Table size (PostgreSQL)
                    size_result = await conn.execute(
                        text(f"SELECT pg_total_relation_size('{table}'::regclass)")
                    )
                    size_bytes = size_result.scalar() or 0
                    size_mb = round(size_bytes / (1024*1024), 2)
                    size_gb = round(size_bytes / (1024*1024*1024), 3)

                    writer.writerow([table, count, size_bytes, size_mb, size_gb])
                    print(f'{table:40s} {count:10,} rows  {size_mb:8.2f} MB  {size_gb:6.3f} GB')
                except Exception as e:
                    print(f'✗ Error counting {table}: {e}')
                    writer.writerow([table, 'ERROR', 'ERROR', 'ERROR', 'ERROR'])

        print(f'✓ Row counts exported to {csv_path}')
        print()

        await conn.close()

    await engine.dispose()
    print("✅ Export complete!")

if __name__ == '__main__':
    try:
        asyncio.run(export_schema())
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
