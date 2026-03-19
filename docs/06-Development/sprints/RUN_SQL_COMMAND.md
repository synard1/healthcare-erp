# Sprint 0.2.3: Execute CREATE DATABASE core_db

---

## Quick Action Steps

### Option 1: Supabase SQL Editor (Easiest - 2 minutes)

1. Open: **[Supabase Dashboard](https://app.supabase.com)**
2. Login → Select your project `byxkyzmhxyxtuykrvare`
3. Left sidebar: **SQL Editor** (icon looks like `{ }`)
4. Click **New query**
5. Paste this command:

```sql
CREATE DATABASE core_db;
```

6. Click **Run** (or press Ctrl+Enter)
7. Wait for success message: `"CREATE DATABASE"`

---

### Option 2: Verify Creation

After running the CREATE DATABASE command, verify with:

```sql
-- List all databases (non-template)
SELECT datname FROM pg_database
WHERE datistemplate = false
ORDER BY datname;
```

You should see `core_db` in the output.

---

### Option 3: Check core_db Tables

Once core_db exists, connect to it and check:

```sql
-- Connect to core_db first (in Supabase SQL Editor, you can run multiple statements)
-- Or run this in the core_db connection:

-- Check tables (after migration runs later)
\dt
```

---

## Troubleshooting

**Error: "permission denied for database postgres"**
→ You're not connected as superuser. Use the direct connection credentials from:
   Supabase Dashboard → Database → Connection string → "Direct connection"

**Error: "database "core_db" already exists"**
→ The database already exists! Skip creation and go to next step (migration).

**Error: "must be superuser to create database"**
→ You're using the pooler connection. You must use the direct connection or SQL Editor has superuser access.

---

## After Creating core_db

Once core_db exists, run the migration:

```bash
# Execute the schema DDL
python backend/scripts/run_migration.py
```

This will:
1. Connect to core_db
2. Execute all 37 table definitions
3. Create indexes
4. Verify all tables created
5. Report any errors

---

## Success Criteria

- ✅ `core_db` database exists in Supabase
- ✅ Migration script can connect to it
- ✅ All 37 tables created without errors
- ✅ Indexes created successfully

---

**Estimated Time**: 2 minutes
**Next Step**: Run migration script after database created
