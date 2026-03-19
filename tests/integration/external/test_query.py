#!/usr/bin/env python
import sqlalchemy as sa
from sqlalchemy import create_engine, text

# Use sync engine for simplicity
engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/hospital_erp")

with engine.connect() as conn:
    result = conn.execute(text("SELECT name, module, permission_group FROM permissions ORDER BY module, name LIMIT 10"))
    rows = result.fetchall()
    print(f"Sample permissions (total: {len(rows)}):")
    for row in rows:
        print(f"  {row}")

    # Count total
    result2 = conn.execute(text("SELECT COUNT(*) FROM permissions"))
    count = result2.scalar()
    print(f"\nTotal permissions in database: {count}")
