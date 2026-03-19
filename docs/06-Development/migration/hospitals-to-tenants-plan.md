# Database Migration Plan: hospitals → tenants

## Executive Summary

**Goal:** Migrate from `hospitals` table to `tenants` table as the single authoritative source for tenant/org data, with full foreign key remapping and application code updates.

**Scope:** 6 records in `hospitals`, 20+ foreign key relationships, entire backend codebase

**Strategy:** Blue-Green Migration with dual-write support and rollback capability

## Migration Progress Tracker

| Phase | Status | Notes |
|-------|--------|-------|
| Phase 0: Schema Changes | COMPLETED | Added `tenant_type`, `hospital_id` columns to tenants |
| Phase 1: Data Migration | COMPLETED | 6 records migrated, 0 orphans |
| Phase 2: Application Code | COMPLETED | Feature flag routing implemented in supabase_client.py |
| Phase 3: FK Migration | COMPLETED | tenant_id columns + FKs added to 19 tables, sync triggers created |
| Phase 4: Cleanup | COMPLETED | Legacy columns dropped, views created, models updated |

---

## Current State Analysis

### Schema Comparison

| Aspect | hospitals (current) | tenants (target) |
|--------|-------------------|------------------|
| Primary Key | `id` (uuid) | `id` (uuid) |
| Records | 6 | 3 (incomplete) |
| FK References | **20 tables** reference `hospitals.id` | 0 |
| `tenant_type` | ✅ Exists (default 'hospital') | ❌ **Missing** |
| `hospital_type` | ✅ Exists (deprecated) | ✅ Exists |
| Full column parity | 33 columns | 32 columns (missing `tenant_type`) |

### Foreign Key Graph

**Critical Path - All these tables reference `hospitals`:**
- `users` (user management)
- `departments` (hospital departments)
- `staff` (hospital staff)
- `patients` (patient records)
- `licenses` (license management)
- `activity_logs` (audit trail)
- `api_keys` (authentication)
- `hospital_addons` (subscription add-ons)
- `hospital_subscriptions` (subscriptions)
- `products` (product catalog)
- `categories` (product categories)
- `items` (inventory items)
- `tariffs` (pricing)
- `rooms` (hospital rooms)
- `vendors` (vendor management)
- `webhook_configs` (integrations)
- `webhook_events` (event logging)
- `hospital_feature_overrides` (feature flags)

**Impact:** Cannot simply drop `hospitals` without breaking referential integrity.

---

## Migration Strategy: Phased Rollout with Zero Downtime

### Phase 0: Preparation (Pre-Migration)

**0.1 Schema Alignment**
- Add `tenant_type` column to `tenants` table with default 'hospital'
- Create unique index on `tenants(id)` to match `hospitals(id)` pattern
- Add NOT NULL constraint after data migration

**0.2 Create Mapping Infrastructure**
- Add `hospital_id` column to `tenants` table (temporary, for FK mapping)
- This allows us to maintain both references during transition

**0.3 Backup**
- Full database backup before any operations

---

### Phase 1: Data Synchronization (Blue)

**1.1 Migrate Hospital Data to Tenants**
```sql
-- Insert all hospitals into tenants, preserving original UUIDs
INSERT INTO tenants (
  id, name, code, description, address, city, province, postal_code,
  country, phone, fax, email, website, emergency_phone, hospital_type,
  bed_capacity, bed_occupied, accreditation, accreditation_expiry,
  tax_id, business_license, license_expiry, latitude, longitude,
  operating_hours, timezone, is_active, is_primary, logo_url, notes,
  created_at, updated_at, features, hospital_id, tenant_type
)
SELECT
  h.id, h.name, h.code, h.description, h.address, h.city, h.province, h.postal_code,
  h.country, h.phone, h.fax, h.email, h.website, h.emergency_phone, h.hospital_type,
  h.bed_capacity, h.bed_occupied, h.accreditation, h.accreditation_expiry,
  h.tax_id, h.business_license, h.license_expiry, h.latitude, h.longitude,
  h.operating_hours, h.timezone, h.is_active, h.is_primary, h.logo_url, h.notes,
  h.created_at, h.updated_at, h.features,
  h.id as hospital_id,  -- mapping reference
  COALESCE(h.tenant_type, 'hospital') as tenant_type
FROM hospitals h
ON CONFLICT (id) DO NOTHING;  -- skip if already exists
```

**1.2 Populate Missing Tenants**
- The 3 existing `tenants` records without `hospital_type` may need cleanup
- We'll keep them if they have valid data, otherwise delete

**1.3 Verify Data Integrity**
```sql
-- Check for orphaned tenants without hospital mapping
SELECT t.* FROM tenants t
WHERE t.hospital_id IS NULL;

-- Ensure all hospitals have a corresponding tenant
SELECT h.id FROM hospitals h
LEFT JOIN tenants t ON h.id = t.hospital_id
WHERE t.id IS NULL;
```

---

### Phase 2: Dual-Write & Read from Tenants (Application Layer)

**2.1 Update Supabase Client** ✅ COMPLETED
- Modified `supabase_client.list_hospitals()` → routes to `list_tenants()` when flag enabled
- Added `list_tenants()` querying `/rest/v1/tenants`
- Added `get_tenant()`, `create_tenant()`, `update_tenant()`, `delete_tenant()` methods
- Original implementations preserved as `_*_legacy()` methods

**2.2 Feature Flag Strategy** ✅ COMPLETED
- Added config flag: `USE_TENANTS_TABLE = true/false` (default: `false`)
- When `false`: read/write from `hospitals` (current behavior)
- When `true`: read/write from `tenants` (new behavior)
- All methods check flag and route accordingly

**2.3 Code Changes** ✅ COMPLETED
- `list_hospitals()` → routes to `list_tenants()` or `_list_hospitals_legacy()`
- `get_hospital()` → routes to `get_tenant()` or `_get_hospital_legacy()`
- `create_hospital()` → routes to `create_tenant()` or `_create_hospital_legacy()`
- `update_hospital()` → routes to `update_tenant()` or `_update_hospital_legacy()`
- `delete_hospital()` → routes to `delete_tenant()` or `_delete_hospital_legacy()`
- Fixed router parameter mismatch (`hospital_type` → `tenant_type`)

**2.4 Deployment - Canary Release** 🔜 NEXT
- Deploy with `USE_TENANTS_TABLE=false` (verify no breaking changes)
- Enable `USE_TENANTS_TABLE=true` for staging
- Monitor error rates, query performance, data consistency
- Gradual rollout to production

---

### Phase 3: Foreign Key Migration (Cutover)

**✅ COMPLETED - Zero Downtime (Shadow Mode)**

Executed shadow mode migration with no downtime:
- Added `tenant_id` columns to all 19 child tables (nullable initially)
- Copied data: `tenant_id = hospital_id` (preserved UUID mapping)
- Added FK constraints to `tenants(id)` with NOT VALID, then validated
- Created sync triggers to keep `hospital_id` and `tenant_id` in sync
- Both `hospital_id` (legacy) and `tenant_id` (new) now coexist

**3.1 Add New Foreign Keys to tenants** ✅
```sql
-- Added tenant_id columns to 19 tables:
users, departments, staff, patients, licenses, activity_logs, api_keys,
hospital_addons, hospital_subscriptions, products, categories, items,
tariffs, rooms, vendors, webhook_configs, webhook_events,
hospital_feature_overrides, roles
```

**3.2 Create Concurrent FKs with Validation** ✅
1. ✅ Added `tenant_id` columns to all 19 child tables (nullable initially)
2. ✅ Copied data: `tenant_id = hospital_id` (since we preserved UUID mapping)
3. ✅ Added foreign key constraints to `tenants(id)` (NOT VALID → VALIDATED)
4. ✅ Created sync triggers for bidirectional sync during transition
5. ✅ Deployed code with `USE_TENANTS_TABLE=True`
6. ⏳ Legacy `hospital_id` columns retained for Phase 4 cleanup
7. ⏳ Old FK constraints to `hospitals` retained for Phase 4 cleanup

**3.3 Sync Triggers** ✅
Created `sync_tenant_hospital_ids()` trigger function on all 18 child tables.
This ensures backward compatibility: writes to `hospital_id` or `tenant_id`
automatically populate the other during the transition period.

---

### Phase 4: Code Cleanup & Deprecation

**✅ COMPLETED**

**4.1 Database Cleanup** ✅
- Dropped sync triggers (no longer needed)
- Dropped old FK constraints to `hospitals` table (20 constraints)
- Updated RLS policies to use `tenant_id` (4 policies)
- Recreated `hospital_effective_modules` view to use `tenants` table
- Dropped legacy `hospital_id` columns from all 19 child tables
- Renamed `hospitals` table to `_hospitals_legacy`
- Created `hospitals` as a backward-compatibility VIEW of `tenants`
- Dropped temporary `hospital_id` mapping column from `tenants`

**4.2 Model Updates** ✅
- Renamed `Hospital` model class to `Tenant`
- Updated `__tablename__` from `hospitals` to `tenants`
- Updated all FK columns from `hospital_id` to `tenant_id`
- Updated all relationships from `hospital` to `tenant`
- Added `Hospital = Tenant` alias for backward compatibility

**4.3 Result** ✅
- Zero downtime achieved
- API running cleanly with `USE_TENANTS_TABLE=True`
- All 6 hospital records accessible via tenants table
- Backward compatibility maintained via view and alias

---

## Detailed Implementation Steps

### Step 1: Schema Migration - Add tenant_type to tenants

```sql
-- 1.1 Add tenant_type column to tenants
ALTER TABLE tenants
ADD COLUMN tenant_type VARCHAR(50) NOT NULL DEFAULT 'hospital';

-- 1.2 Create mapping column
ALTER TABLE tenants
ADD COLUMN hospital_id UUID;  -- temporary, for FK mapping

-- 1.3 Create index for performance
CREATE INDEX idx_tenants_hospital_id ON tenants(hospital_id);
```

### Step 2: Data Migration

```sql
-- 2.1 Copy all hospitals to tenants (preserving UUIDs)
INSERT INTO tenants (
  id, name, code, description, address, city, province, postal_code,
  country, phone, fax, email, website, emergency_phone, hospital_type,
  bed_capacity, bed_occupied, accreditation, accreditation_expiry,
  tax_id, business_license, license_expiry, latitude, longitude,
  operating_hours, timezone, is_active, is_primary, logo_url, notes,
  created_at, updated_at, features, hospital_id, tenant_type
)
SELECT
  h.id, h.name, h.code, h.description, h.address, h.province, h.postal_code,
  h.country, h.phone, h.fax, h.email, h.website, h.emergency_phone, h.hospital_type,
  h.bed_capacity, h.bed_occupied, h.accreditation, h.accreditation_expiry,
  h.tax_id, h.business_license, h.license_expiry, h.latitude, h.longitude,
  h.operating_hours, h.timezone, h.is_active, h.is_primary, h.logo_url, h.notes,
  h.created_at, h.updated_at, h.features,
  h.id as hospital_id,  -- store original hospital UUID as mapping reference
  COALESCE(h.tenant_type, 'hospital') as tenant_type
FROM hospitals h
ON CONFLICT (id) DO UPDATE SET
  hospital_id = EXCLUDED.hospital_id,
  tenant_type = EXCLUDED.tenant_type;
```

### Step 3: Application Code Migration

**Files to update:**
1. `backend/app/core/supabase_client.py` - all `/rest/v1/hospitals` → `/rest/v1/tenants`
2. `backend/app/domain/tenants/router.py` - already uses tenants ✓
3. `backend/app/domain/tenants/v2_router.py` - already uses tenants ✓
4. Any admin/dashboard endpoints querying hospitals

**Feature flag implementation:**
```python
# In supabase_client.py
class SupabaseClient:
    async def list_hospitals(self, ...):
        if settings.USE_TENANTS_TABLE:
            return await self.list_tenants(...)
        # else legacy hospitals query

    async def list_tenants(self, ...):
        # New implementation
        params = {"select": "*", ...}
        # query /rest/v1/tenants
```

### Step 4: Foreign Key Migration Script

For each child table:

```sql
-- Example: users table migration
-- 4.1 Add new column
ALTER TABLE users ADD COLUMN tenant_id UUID;

-- 4.2 Copy data (use hospital_id mapping from tenants)
UPDATE users u
SET tenant_id = t.id
FROM tenants t
WHERE u.hospital_id = t.hospital_id;

-- 4.3 Validate
SELECT COUNT(*) FROM users WHERE hospital_id IS NOT NULL AND tenant_id IS NULL;  -- should be 0

-- 4.4 Add FK constraint
ALTER TABLE users
ADD CONSTRAINT users_tenant_id_fkey
FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE;

-- 4.5 Update application to write to tenant_id (after code deployment)
-- 4.6 Once all rows have tenant_id, drop old column
ALTER TABLE users DROP COLUMN hospital_id;
-- 4.7 Rename tenant_id → hospital_id (optional, for backwards compat)
ALTER TABLE users RENAME COLUMN tenant_id TO hospital_id;
```

**Repeat for all 20 tables in order of dependency** (leaf tables first, like `webhook_events`; then core tables like `users`, `departments`).

### Step 5: Cleanup

```sql
-- After all child tables migrated and verified:
-- 5.1 Verify no orphaned records in hospitals
SELECT h.id FROM hospitals h
LEFT JOIN tenants t ON h.id = t.hospital_id
WHERE t.id IS NULL;

-- 5.2 Drop hospitals table (or convert to VIEW)
DROP TABLE hospitals;

-- 5.3 Remove temporary mapping column
ALTER TABLE tenants DROP COLUMN hospital_id;
```

---

## Risk Mitigation

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Data loss during migration | Low | Critical | Full backup before Phase 1, validation queries |
| FK constraint violations | Medium | Critical | Test migration on staging copy first |
| Application downtime | Medium | High | Blue-green deployment, rollback plan |
| Orphaned child records | Medium | High | Verify 1:1 mapping before dropping hospitals |
| Performance degradation | Low | Medium | Index on `tenants.id`, connection pool sizing |

---

## Rollback Plan

**At any point before Phase 3 (FK migration):**
- Simply switch `USE_TENANTS_TABLE=false` in config
- Application continues using `hospitals` table
- Data in `tenants` can be safely discarded (it's just a copy)

**After Phase 3 (FK migration):**
- Rollback is more complex
- Must: 1) Switch back to using `hospital_id` in code, 2) Re-add `hospital_id` columns, 3) Copy `tenant_id`→`hospital_id`
- **Recommendation:** Do not rollback after FK migration; instead fix forward

---

## Success Criteria

- [ ] All 6 hospital records exist in tenants with identical data
- [ ] All 20 foreign key constraints reference `tenants.id`
- [ ] No `hospitals` table remains (or is read-only view)
- [ ] Application code queries `tenants` table exclusively
- [ ] Zero data loss, zero downtime (except maintenance window if needed)
- [ ] All tests pass with `tenant_type` field
- [ ] Frontend can create/read tenants with all 4 types (hospital, clinic, etc.)
- [ ] Backward compatibility maintained for legacy data

---

## Estimated Timeline

| Phase | Duration | Complexity |
|-------|----------|------------|
| Phase 0: Preparation | 1 hour | Low |
| Phase 1: Data Sync | 30 min | Medium |
| Phase 2: Code Migration & Canary | 2-3 hours | High |
| Phase 3: FK Migration | 1 hour (with 10min downtime) | Critical |
| Phase 4: Cleanup | 30 min | Low |
| **Total** | **4-5 hours** | **High** |

---

## Next Steps

1. **Review and approve** this migration plan
2. **Create database backup** of production Supabase
3. **Clone to staging environment** for dry-run
4. **Execute Phase 0-1** on staging, validate data
5. **Test Phase 2** with feature flags
6. **Schedule maintenance window** for Phase 3 (if needed)
7. **Execute production migration** following game day runbook

---

## Open Questions

1. Should we keep `hospitals` table as an audit view? (Recommendation: Yes, for 6 months)
2. Do we have enough staging data to test all 20 FK scenarios? (Need to verify)
3. What is the acceptable maintenance window? (Est: 5-10 minutes)
4. Do we need to migrate `hospital_subscriptions.hospital_id` → `tenant_id`? (Yes)

---

**Ready to proceed with architectural validation and implementation upon approval.**