# Sprint 0.2.3: Manually Create core_db

---

## Problem

The automated script cannot create databases through Supabase connection pooler. You need to create `core_db` manually via Supabase Dashboard or with direct psql access.

---

## Option A: Supabase Dashboard (Recommended)

1. Go to **[Supabase Dashboard](https://app.supabase.com)**
2. Select your project: `byxkyzmhxyxtuykrvare`
3. In left sidebar, click **Database** → **Connections**
4. Scroll down to **Create a new database**
5. Fill in:
   - **Database name**: `core_db`
   - **Version**: PostgreSQL 15 (or latest)
   - **Encoding**: UTF8
   - **Connection pool**: Enable (default)
   - **Instance size**: Micro (free tier)
6. Click **Create database**
7. Wait 1-2 minutes for creation to complete
8. Verify: Go to **Database** → **Tables** and you should see `core_db` listed

---

## Option B: SQL via Supabase SQL Editor

1. Go to **Supabase Dashboard** → **SQL Editor**
2. Run these commands:

```sql
-- Create the core_db database
CREATE DATABASE core_db;

-- Verify
SELECT datname FROM pg_database WHERE datistemplate = false;
```

3. You should see `core_db` in the results

---

## Option C: Direct psql (Advanced)

If you have psql client installed and can connect directly to your Supabase database (not via pooler):

```bash
# Get your Supabase Postgres credentials from Dashboard:
# Database → Connection string → "Supabase Studio" or "psql command"
# It will look like:
#   postgresql://postgres:[password]@aws-1-ap-northeast-2.pooler.supabase.com:5432/postgres

psql -h aws-1-ap-northeast-2.pooler.supabase.com \
     -U postgres \
     -d postgres \
     -p 5432 \
     -c "CREATE DATABASE core_db;"

# Note: Use the "Direct connection" string, not pooler.
```

---

## After Creation

Once `core_db` is created:

### 1. Verify Connection

```bash
# If using Supabase SQL Editor:
SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY datname;

# Should list: core_db, postgres, your other databases
```

### 2. Run Schema Migration (Sprint 0.2.4)

Execute the core_db schema:

```bash
# Using psql (if installed):
psql -U postgres -d core_db -f backend/docs/plans/temp/core_db_schema.sql

# Or use Python migration script:
python backend/scripts/run_migration.py
```

### 3. Verify Schema

```sql
-- Connect to core_db and check tables
\dt
-- Should show 37 tables
```

### 4. Seed Data (Sprint 0.2.5)

```bash
python backend/scripts/seed_core_db.py
```

### 5. Update docker-compose.yml (Sprint 0.2.6)

Add `CORE_DATABASE_URL` to backend service:

```yaml
environment:
  - CORE_DATABASE_URL=postgresql+asyncpg://postgres.byxkyzmhxyxtuykrvare:[password]@aws-1-ap-northeast-2.pooler.supabase.com:5432/core_db
```

---

## Important Notes

- **Supabase Pooler**: The connection pooler (`*.pooler.supabase.com`) can only connect to existing databases. You cannot CREATE DATABASE through it.
- **Direct Connection**: Use direct connection string (not pooler) or SQL Editor to create DB.
- **Permissions**: Your Supabase service role key has permissions to create databases in the same project.
- **Multi-Database Supabase**: Core feature (available on all tiers). You can have separate DBs for each product.

---

## Troubleshooting

**Error: "permission denied for database postgres"**
→ You're not connecting as superuser. Use the direct connection credentials from Supabase Dashboard → Database → Connection string → "Direct connection".

**Error: "database already exists"**
→ core_db already exists, skip creation and proceed to migration.

**Error: "could not connect to server"**
→ Check your connection string is correct and IP is whitelisted (if enabled).

---

## Expected Result

After completing all steps:
- ✅ `core_db` database exists in Supabase
- ✅ 37 tables created (verify with `\dt`)
- ✅ All indexes created
- ✅ Seed data loaded (roles, permissions, products, test tenant)
- ✅ Verification script passes

---

**Status**: Ready for manual execution
**Estimated time**: 5 minutes (if Supabase dashboard accessible)
