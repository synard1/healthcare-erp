#!/usr/bin/env python3
"""
Export database schema and row counts for classification.
Run: python scripts/export_schema.py
"""

import asyncio
import os
import sys
from sqlalchemy import text, inspect
import csv
from datetime import datetime

# Add backend to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

# Now we can import from app
from app.core.database import get_async_session_maker

async def export_schema():
    print("Connecting to database...")
    session_maker = get_async_session_maker()
    async with session_maker() as session:
        # Use raw connection for introspection
        connection = await session.connection()
        inspector = inspect(connection)

    # Ensure docs/plans/temp exists
    os.makedirs('../docs/plans/temp', exist_ok=True)

    # Get all tables
    tables = await inspector.get_table_names()
    print(f'Found {len(tables)} tables')

    # Export schema to file
    os.makedirs('../docs/plans/temp', exist_ok=True)
    schema_path = '../docs/plans/temp/schema.sql'
    with open(schema_path, 'w', encoding='utf-8') as f:
        f.write('-- Database Schema Export\n')
        f.write(f'-- Generated: {datetime.now().isoformat()}\n\n')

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

    print(f'Schema exported to {schema_path}')

    # Get row counts and sizes
    csv_path = '../docs/plans/temp/table_counts.csv'
    with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['table_name', 'estimated_rows', 'size_bytes', 'size_mb'])

        for table in sorted(tables):
            try:
                # Row count - use SQL text
                result = await session.execute(text(f'SELECT COUNT(*) FROM {table}'))
                count = result.scalar()

                # Table size
                size_result = await session.execute(
                    text(f"SELECT pg_total_relation_size('{table}'::regclass)")
                )
                size_bytes = size_result.scalar()
                size_mb = round(size_bytes / (1024*1024), 2) if size_bytes else 0

                writer.writerow([table, count, size_bytes, size_mb])
                print(f'{table:40s} {count:10,} rows  {size_mb:8.2f} MB')
            except Exception as e:
                print(f'Error counting {table}: {e}')
                writer.writerow([table, 'ERROR', 'ERROR', 'ERROR'])

    print(f'Row counts exported to {csv_path}')

    await connection.close()
    print("Export complete!")

if __name__ == '__main__':
    asyncio.run(export_schema())
