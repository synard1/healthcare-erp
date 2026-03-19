# Sprint 0.2.4: Manual Schema Migration (Simplest Method)

---

## Why Manual?

The automated migration script is complex because:
- psql may not be installed on your system
- Supabase pooler has limitations
- Python-based execution requires careful transaction handling

**The simplest method**: Use Supabase SQL Editor to paste and run the entire DDL file.

---

## Step-by-Step (2 minutes)

### 1. Open Supabase Dashboard

1. Go to **[Supabase Dashboard](https://app.supabase.com)**
2. Login and select your project: `byxkyzmhxyxtuykrvare`

### 2. Open SQL Editor

3. In left sidebar, click **SQL Editor** (icon `{ }`)
4. Click **New query** button at top

### 3. Load Schema File

5. Open the schema file in your editor:
   - Path: `backend/docs/plans/temp/core_db_schema.sql`
   - Or open directly: [Open file...]

6. **Copy ALL contents** (874 lines)

### 4. Paste and Run

7. In Supabase SQL Editor:
   - Paste the entire SQL content
   - Make sure the connection at top says **core_db**
     - If it says `postgres` or something else, click and change to `core_db`
   - Click **Run** button (or press `Ctrl + Enter`)

8. Wait for execution - this may take 10-30 seconds for 37 tables + indexes

9. You should see a green success message: `"CREATE TABLE"`, `"CREATE INDEX"` repeated

---

## Verify Migration

After running, verify tables were created:

### In SQL Editor:

```sql
-- Connect to core_db if not already
\c core_db

-- List tables
SELECT tablename FROM pg_tables
WHERE schemaname = 'public'
ORDER BY tablename;
```

Expected: 37 tables listed

### Or use this query:

```sql
SELECT
    tablename,
    pg_size_pretty(pg_total_relation_size(quote_ident(tablename))) as size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY tablename;
```

This shows all 37 tables with their sizes.

---

## Expected Table List (37 tables)

```
acti__logs
api_keys
attendance
categories
client__  (clients)
departments
external_data_sync_status
features
hospital__rons (hospital_addons)
hospital__script__ns (hospital_subscriptions)
hospital__ure_overrides (hospital_feature_overrides)
items
licenses
modules
patient__ (patients)
permissions
product__les (product_bundles)
product__le_items (product_bundle_items)
product__ules (product_modules)
product__n_modules (product_plan_modules)
product__s (product_plans)
products
roles
role__issions (role_permissions)
rooms
seat__ignments (seat_assignments)
shifts
staff
staff__shifts (staff_shifts)
sub__bles (sub_modules)
tenants
users
user__les (user_roles)
vendors
tariffs
```

---

## Troubleshooting

**Error: "ERROR: relation already exists"**
- Some tables already exist from previous attempt
- Solution: Drop core_db and recreate, OR continue (tables are idempotent due to `IF NOT EXISTS`)

**Error: "ERROR: must be superuser to create database"**
- You're not connected to the admin database
- Ensure you connected to core_db (not postgres) and have proper permissions

**Error: "ERROR: permission denied for schema public"**
- Your database user doesn't have CREATE privileges
- Use the Supabase service role or connect as postgres superuser

---

## After Successful Migration

Once you see all 37 tables:

1. **Proceed to Sprint 0.2.5** - Seed data:
   ```bash
   python backend/scripts/seed_core_db.py
   ```

2. **Then Sprint 0.2.7** - Verify migration integrity:
   ```bash
   python backend/scripts/verify_migration.py
   ```

3. **Finally Sprint 0.2.6** - Update docker-compose with `CORE_DATABASE_URL`

---

## Alternative: Run via psql Command (if installed)

If you have PostgreSQL client installed:

```bash
# Connect to Supabase with psql first
psql -h aws-1-ap-northeast-2.pooler.supabase.com \
     -U postgres \
     -d core_db \
     -p 5432 \
     -f backend/docs/plans/temp/core_db_schema.sql
```

Use the connection string from Supabase Dashboard → Database → Connection string → "psql command".

---

**Time needed**: 2-3 minutes
**Difficulty**: Easy (copy-paste)
**Next**: Seed data with `seed_core_db.py`
