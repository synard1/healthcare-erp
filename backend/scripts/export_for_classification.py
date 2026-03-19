#!/usr/bin/env python3
"""
Simple export using raw SQL - no inspector needed.
"""

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
import csv
import os
from datetime import datetime

# Get DATABASE_URL from environment or .env
import sys
from pathlib import Path
env_file = Path(__file__).parent.parent / '.env'
if env_file.exists():
    for line in env_file.read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            key, val = line.split('=', 1)
            if key.strip() == 'DATABASE_URL':
                os.environ['DATABASE_URL'] = val.strip()
                break

DATABASE_URL = os.getenv('DATABASE_URL')
if not DATABASE_URL:
    print("ERROR: DATABASE_URL not set. Please check .env file.")
    sys.exit(1)

async def main():
    print(f"Connecting...")
    engine = create_async_engine(DATABASE_URL, echo=False)

    async with engine.connect() as conn:
        # Get all tables
        result = await conn.execute(text("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """))
        tables = [row[0] for row in result.fetchall()]
        print(f"Found {len(tables)} tables\n")

        # Output directory
        output_dir = Path(__file__).parent.parent / 'docs' / 'plans' / 'temp'
        output_dir.mkdir(parents=True, exist_ok=True)

        # Table counts
        csv_path = output_dir / 'table_counts.csv'
        print("Counting rows and sizes...")
        print('-' * 80)
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['table_name', 'estimated_rows', 'size_bytes', 'size_mb', 'size_gb'])

            total_rows = 0
            total_size = 0

            for i, table in enumerate(tables, 1):
                try:
                    # Row count
                    count_row = await conn.execute(text(f'SELECT COUNT(*) FROM "{table}"'))
                    count = count_row.scalar()

                    # Size
                    size_row = await conn.execute(
                        text(f"SELECT pg_total_relation_size('\"{table}\"'::regclass)")
                    )
                    size_bytes = size_row.scalar() or 0
                    size_mb = round(size_bytes / (1024*1024), 2)
                    size_gb = round(size_bytes / (1024*1024*1024), 3)

                    writer.writerow([table, count, size_bytes, size_mb, size_gb])
                    print(f'{i:3d}. {table:40s} {count:>12,} rows  {size_mb:>8.2f} MB  {size_gb:>6.3f} GB')

                    if isinstance(count, int):
                        total_rows += count
                    total_size += size_bytes if size_bytes else 0
                except Exception as e:
                    error_msg = str(e)[:40]
                    print(f'{i:3d}. {table:40s} ERROR: {error_msg}')
                    writer.writerow([table, 'ERROR', 'ERROR', 'ERROR', 'ERROR'])

        print('-' * 80)
        print(f'Total rows: {total_rows:,}')
        print(f'Total size: {round(total_size/(1024**3), 2)} GB')
        print(f'\n✅ Table counts: {csv_path}')

        # Schema (just column definitions)
        schema_path = output_dir / 'schema.sql'
        with open(schema_path, 'w', encoding='utf-8') as f:
            f.write('-- Database Schema Export\n')
            f.write(f'-- Generated: {datetime.now().isoformat()}\n')
            f.write(f'-- Tables: {len(tables)}\n\n')

            for table in tables:
                f.write(f'-- Table: {table}\n')
                # Get column info
                col_result = await conn.execute(text(f"""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns
                    WHERE table_name = '{table}'
                    ORDER BY ordinal_position
                """))
                columns = col_result.fetchall()

                for col_name, data_type, is_nullable, default in columns:
                    nullable = 'NULL' if is_nullable == 'YES' else 'NOT NULL'
                    default_str = f' DEFAULT {default}' if default else ''
                    f.write(f'-- {col_name}: {data_type} {nullable}{default_str}\n')

                # Get foreign keys
                fk_result = await conn.execute(text(f"""
                    SELECT kcu.column_name, ccu.table_name, ccu.column_name
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage kcu
                        ON tc.constraint_name = kcu.constraint_name
                    JOIN information_schema.constraint_column_usage ccu
                        ON ccu.constraint_name = tc.constraint_name
                    WHERE tc.table_name = '{table}'
                    AND tc.constraint_type = 'FOREIGN KEY'
                """))
                fks = fk_result.fetchall()
                if fks:
                    for col, ref_table, ref_col in fks:
                        f.write(f'-- FK: {col} -> {ref_table}.{ref_col}\n')

                f.write('\n')

        print(f'✅ Schema: {schema_path}')

        await conn.close()

    await engine.dispose()
    print('\n✅ Export complete!')

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
