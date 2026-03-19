#!/usr/bin/env python3
"""
Migration verification script for core_db.
Validates data integrity after migrating from hospital_erp to core_db.
Run: python scripts/verify_migration.py
"""

import asyncio
import os
import sys
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
import csv
from datetime import datetime

# Load .env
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

# Get both source (hospital_erp) and target (core_db) connection strings
SOURCE_DB_URL = env_vars.get('DATABASE_URL')  # Original monolith
TARGET_DB_URL = env_vars.get('CORE_DATABASE_URL')  # New core_db

if not SOURCE_DB_URL or not TARGET_DB_URL:
    print("ERROR: Both DATABASE_URL and CORE_DATABASE_URL must be set in .env")
    print("  DATABASE_URL should point to hospital_erp (source)")
    print("  CORE_DATABASE_URL should point to core_db (target)")
    sys.exit(1)

print("=" * 80)
print("MIGRATION VERIFICATION SCRIPT")
print("=" * 80)
print(f"Source DB (hospital_erp): {SOURCE_DB_URL.split('@')[1] if '@' in SOURCE_DB_URL else 'postgres'}")
print(f"Target DB (core_db): {TARGET_DB_URL.split('@')[1] if '@' in TARGET_DB_URL else 'postgres'}")
print("=" * 80)

async def verify_table_counts(conn_source, conn_target):
    """Verify row counts match between source and target tables"""
    print("\n[1] Verifying Row Counts...")
    print("-" * 80)

    # Tables that should be in core_db (from classification)
    core_tables = [
        'tenants', 'clients', 'users', 'user_roles',
        'roles', 'permissions', 'role_permissions',
        'products', 'product_plans', 'modules', 'sub_modules',
        'features', 'product_modules', 'product_plan_modules',
        'product_bundles', 'product_bundle_items',
        'licenses', 'hospital_subscriptions', 'hospital_addons', 'hospital_feature_overrides',
        'departments', 'staff', 'patients', 'rooms', 'seat_assignments',
        'attendance', 'shifts', 'staff_shifts',
        'categories', 'items', 'vendors', 'tariffs',
        'activity_logs', 'api_keys', 'webhook_configs', 'webhook_events'
    ]

    results = []
    all_match = True

    for table in core_tables:
        try:
            # Count in source
            result = await conn_source.execute(text(f'SELECT COUNT(*) FROM "{table}"'))
            source_count = result.scalar() or 0

            # Count in target
            result = await conn_target.execute(text(f'SELECT COUNT(*) FROM "{table}"'))
            target_count = result.scalar() or 0

            status = "✅" if source_count == target_count else "❌"
            if source_count != target_count:
                all_match = False

            results.append({
                'table': table,
                'source_count': source_count,
                'target_count': target_count,
                'match': source_count == target_count
            })

            print(f"{status} {table:40s} source: {source_count:>8,}  target: {target_count:>8,}")

        except Exception as e:
            print(f"⚠  {table:40s} ERROR: {str(e)[:50]}")
            all_match = False

    print("-" * 80)
    if all_match:
        print("✅ All row counts match!")
    else:
        print("❌ Some row counts do not match - review needed")

    return results, all_match

async def verify_foreign_keys(conn_target):
    """Check for foreign key violations in target database"""
    print("\n[2] Verifying Foreign Key Integrity...")
    print("-" * 80)

    # Get all foreign keys from the database
    result = await conn_target.execute(text("""
        SELECT
            tc.table_name,
            kcu.column_name,
            ccu.table_name AS foreign_table_name,
            ccu.column_name AS foreign_column_name
        FROM
            information_schema.table_constraints AS tc
            JOIN information_schema.key_column_usage AS kcu
                ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage AS ccu
                ON ccu.constraint_name = tc.constraint_name
        WHERE
            tc.constraint_type = 'FOREIGN KEY'
            AND tc.table_schema = 'public'
        ORDER BY tc.table_name, kcu.ordinal_position
    """))

    fks = result.fetchall()
    violations = []

    for table_name, column_name, foreign_table, foreign_column in fks:
        try:
            # Check for orphaned records
            query = text(f"""
                SELECT COUNT(*) FROM "{table_name}" t
                LEFT JOIN "{foreign_table}" f ON t."{column_name}" = f."{foreign_column}"
                WHERE t."{column_name}" IS NOT NULL AND f."{foreign_column}" IS NULL
            """)
            result = await conn_target.execute(query)
            orphan_count = result.scalar() or 0

            if orphan_count > 0:
                violations.append({
                    'table': table_name,
                    'column': column_name,
                    'foreign_table': foreign_table,
                    'foreign_column': foreign_column,
                    'orphan_count': orphan_count
                })
                print(f"❌ {table_name}.{column_name} -> {foreign_table}.{foreign_column}: {orphan_count} orphans")
            else:
                print(f"✅ {table_name}.{column_name} -> {foreign_table}.{foreign_column}: OK")

        except Exception as e:
            print(f"⚠  {table_name}.{column_name}: ERROR - {str(e)[:50]}")

    print("-" * 80)
    if not violations:
        print("✅ No foreign key violations found!")
    else:
        print(f"❌ Found {len(violations)} foreign key violations")
        for v in violations:
            print(f"  - {v['table']}.{v['column']} has {v['orphan_count']} orphaned records")

    return violations

async def verify_tenant_isolation(conn_target):
    """Verify all tables have tenant_id and proper indexing"""
    print("\n[3] Verifying Tenant Isolation...")
    print("-" * 80)

    # Check which core tables have tenant_id
    result = await conn_target.execute(text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_type = 'BASE TABLE'
          AND table_name NOT IN (
              'spatial_ref_sys', 'geography_columns', 'geometry_columns'
          )
        ORDER BY table_name
    """))

    tables = [row[0] for row in result.fetchall()]
    issues = []

    for table in tables:
        # Check if table has tenant_id column
        result = await conn_target.execute(text(f"""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = '{table}'
              AND column_name = 'tenant_id'
        """))
        has_tenant_id = result.fetchone() is not None

        if not has_tenant_id:
            # Skip some tables that don't need tenant_id (e.g., reference tables)
            if table in ['roles', 'permissions', 'modules', 'sub_modules', 'products', 'features']:
                continue  # These are global/shared system tables
            else:
                issues.append(f"{table}: Missing tenant_id column")
                print(f"⚠  {table:40s} Missing tenant_id")
        else:
            print(f"✅ {table:40s} Has tenant_id")

            # Check if tenant_id is indexed
            result = await conn_target.execute(text(f"""
                SELECT indexname, indexdef
                FROM pg_indexes
                WHERE tablename = '{table}'
                  AND indexdef LIKE '%tenant_id%'
            """))
            indexes = result.fetchall()

            if not indexes:
                issues.append(f"{table}: No index on tenant_id")
                print(f"  ⚠  No index on tenant_id")
            else:
                for idx_name, idx_def in indexes:
                    print(f"  ✅ Index: {idx_name}")

    print("-" * 80)
    if not issues:
        print("✅ Tenant isolation structure looks good!")
    else:
        print(f"⚠  Found {len(issues)} potential issues:")
        for issue in issues:
            print(f"  - {issue}")

    return issues

async def verify_uniqueness_constraints(conn_target):
    """Check uniqueness constraints on critical business keys"""
    print("\n[4] Verifying Uniqueness Constraints...")
    print("-" * 80)

    constraints_to_check = [
        ('tenants', 'code', 'Business identifier'),
        ('tenants', 'subdomain', 'SaaS subdomain'),
        ('users', 'email', 'User email'),
        ('roles', 'code', 'Role code'),
        ('permissions', 'code', 'Permission code'),
        ('products', 'code', 'Product code'),
        ('patients', 'mrn', 'Medical record number (per tenant)'),
        ('staff', 'employee_id', 'Employee ID (per tenant)'),
        ('items', 'sku', 'Stock keeping unit'),
        ('vendors', 'vendor_code', 'Vendor code'),
        ('departments', 'code', 'Department code (per tenant)'),
        ('modules', 'code', 'Module code'),
    ]

    violations = []

    for table, column, description in constraints_to_check:
        try:
            # Check if column exists in unique constraint or index
            result = await conn_target.execute(text(f"""
                SELECT COUNT(*) as total_count,
                       COUNT(DISTINCT "{column}") as distinct_count
                FROM "{table}"
                WHERE "{column}" IS NOT NULL
            """))

            row = result.fetchone()
            total = row[0] or 0
            distinct = row[1] or 0

            if total != distinct:
                duplicates = total - distinct
                violations.append({
                    'table': table,
                    'column': column,
                    'duplicates': duplicates
                })
                print(f"❌ {table}.{column} ({description}): {duplicates} duplicates")
            else:
                print(f"✅ {table}.{column} ({description}): Unique")

        except Exception as e:
            print(f"⚠  {table}.{column}: ERROR - {str(e)[:50]}")
            violations.append({'table': table, 'column': column, 'error': str(e)})

    print("-" * 80)
    if not violations:
        print("✅ All uniqueness constraints satisfied!")
    else:
        print(f"❌ Found {len(violations)} uniqueness violations")

    return violations

async def verify_data_types_and_nulls(conn_target):
    """Check for unexpected NULLs in critical columns"""
    print("\n[5] Verifying Data Quality...")
    print("-" * 80)

    columns_to_check = [
        ('tenants', 'code', False, 'Tenant code cannot be NULL'),
        ('tenants', 'name', False, 'Tenant name cannot be NULL'),
        ('users', 'email', False, 'User email cannot be NULL'),
        ('users', 'password_hash', False, 'User password_hash cannot be NULL'),
        ('roles', 'name', False, 'Role name cannot be NULL'),
        ('roles', 'code', False, 'Role code cannot be NULL'),
        ('permissions', 'code', False, 'Permission code cannot be NULL'),
        ('products', 'code', False, 'Product code cannot be NULL'),
        ('patients', 'mrn', False, 'Patient MRN cannot be NULL'),
        ('patients', 'full_name', False, 'Patient name cannot be NULL'),
        ('staff', 'employee_id', False, 'Staff employee_id cannot be NULL'),
    ]

    issues = []

    for table, column, allow_null, description in columns_to_check:
        try:
            result = await conn_target.execute(text(f"""
                SELECT COUNT(*) FROM "{table}"
                WHERE "{column}" IS NULL
            """))
            null_count = result.scalar() or 0

            if null_count > 0:
                issues.append({
                    'table': table,
                    'column': column,
                    'null_count': null_count
                })
                print(f"❌ {table}.{column}: {null_count} NULL values")
            else:
                print(f"✅ {table}.{column}: All values present")

        except Exception as e:
            print(f"⚠  {table}.{column}: ERROR - {str(e)[:50]}")

    print("-" * 80)
    if not issues:
        print("✅ No data quality issues found!")
    else:
        print(f"⚠  Found {len(issues)} data quality issues")

    return issues

async def generate_report(results_dir, row_counts, fk_violations, tenant_issues, uniqueness_violations, data_issues):
    """Generate a comprehensive verification report"""
    print("\n[6] Generating Report...")

    report_path = results_dir / f'migration_verification_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    summary_path = results_dir / 'verification_summary.txt'

    # Write detailed CSV
    with open(report_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Table', 'Check', 'Status', 'Details'])

        # Row counts
        for rc in row_counts:
            status = 'PASS' if rc['match'] else 'FAIL'
            writer.writerow([rc['table'], 'row_count', status,
                           f"source={rc['source_count']}, target={rc['target_count']}"])

        # FK violations
        for fkv in fk_violations:
            writer.writerow([fkv['table'], 'foreign_key', 'FAIL',
                           f"{fkv['column']} -> {fkv['foreign_table']}: {fkv['orphan_count']} orphans"])

        # Tenant isolation
        for issue in tenant_issues:
            writer.writerow([issue.split(':')[0], 'tenant_isolation', 'WARN', issue])

        # Uniqueness
        for uv in uniqueness_violations:
            details = f"{uv['column']} has {uv.get('duplicates', 0)} duplicates" if 'duplicates' in uv else uv.get('error', 'unknown')
            writer.writerow([uv['table'], 'uniqueness', 'FAIL', details])

        # Data quality
        for di in data_issues:
            writer.writerow([di['table'], 'data_quality', 'FAIL',
                           f"{di['column']}: {di['null_count']} NULLs"])

    print(f"  ✓ Detailed report: {report_path}")

    # Write summary
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("MIGRATION VERIFICATION SUMMARY\n")
        f.write("=" * 80 + "\n\n")

        total_tables = len(row_counts)
        matched_counts = sum(1 for rc in row_counts if rc['match'])
        f.write(f"Row Count Verification:\n")
        f.write(f"  Total tables: {total_tables}\n")
        f.write(f"  Matched: {matched_counts}/{total_tables}\n")
        f.write(f"  Status: {'✅ PASS' if matched_counts == total_tables else '❌ FAIL'}\n\n")

        f.write(f"Foreign Key Integrity:\n")
        f.write(f"  Violations: {len(fk_violations)}\n")
        f.write(f"  Status: {'✅ PASS' if not fk_violations else '❌ FAIL'}\n\n")

        f.write(f"Tenant Isolation:\n")
        f.write(f"  Issues: {len(tenant_issues)}\n")
        f.write(f"  Status: {'✅ PASS' if not tenant_issues else '⚠️  WARN'}\n\n")

        f.write(f"Uniqueness Constraints:\n")
        f.write(f"  Violations: {len(uniqueness_violations)}\n")
        f.write(f"  Status: {'✅ PASS' if not uniqueness_violations else '❌ FAIL'}\n\n")

        f.write(f"Data Quality:\n")
        f.write(f"  Issues: {len(data_issues)}\n")
        f.write(f"  Status: {'✅ PASS' if not data_issues else '❌ FAIL'}\n\n")

        # Overall status
        overall = '✅ PASS' if (
            matched_counts == total_tables and
            not fk_violations and
            not uniqueness_violations and
            not data_issues
        ) else '❌ FAIL'

        f.write(f"OVERALL STATUS: {overall}\n")
        f.write("=" * 80 + "\n")

    print(f"  ✓ Summary report: {summary_path}")

    return summary_path

async def main():
    # Create results directory
    results_dir = Path(__file__).parent.parent / 'docs' / 'plans' / 'temp' / 'verification_reports'
    results_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Connect to source and target databases
        print("\nConnecting to databases...")
        engine_source = create_async_engine(SOURCE_DB_URL, echo=False, future=True)
        engine_target = create_async_engine(TARGET_DB_URL, echo=False, future=True)

        async with engine_source.connect() as conn_source, engine_target.connect() as conn_target:
            print("✅ Connected\n")

            # Run all verifications
            row_counts, row_match = await verify_table_counts(conn_source, conn_target)
            fk_violations = await verify_foreign_keys(conn_target)
            tenant_issues = await verify_tenant_isolation(conn_target)
            uniqueness_violations = await verify_uniqueness_constraints(conn_target)
            data_issues = await verify_data_types_and_nulls(conn_target)

            # Generate report
            summary = await generate_report(
                results_dir, row_counts, fk_violations, tenant_issues,
                uniqueness_violations, data_issues
            )

            print("\n" + "=" * 80)
            print("VERIFICATION COMPLETE")
            print("=" * 80)
            print(f"Summary: {summary}")
            print("=" * 80)

            # Exit with appropriate code
            if row_match and not fk_violations and not uniqueness_violations and not data_issues:
                print("\n✅ All checks passed!")
                sys.exit(0)
            else:
                print("\n❌ Some checks failed. Review the report.")
                sys.exit(1)

    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        if 'engine_source' in locals():
            await engine_source.dispose()
        if 'engine_target' in locals():
            await engine_target.dispose()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠ Verification interrupted")
        sys.exit(130)
