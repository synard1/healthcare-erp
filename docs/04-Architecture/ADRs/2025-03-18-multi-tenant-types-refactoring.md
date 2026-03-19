# Multi-Tenant Types Refactoring - Architecture Decision Record

## Context

The healthcare ERP currently supports only "hospital" tenants. The business requirement is to support multiple healthcare provider types:
- **Hospitals** (Rumah Sakit) - General, Specialty, Emergency
- **Clinics** (Klinik) - Outpatient only, no beds
- **Private Practices** (Praktek Pribadi) - Single doctor/specialist
- **Specialty Centers** (Pusat Khusus) - e.g., dialysis centers, imaging centers

## Current State Analysis

### Database Schema
- Two tables exist: `hospitals` (6 records) and `tenants` (3 records)
- All foreign keys (20+ tables) reference `hospitals.id`
- The `tenants` table seems to be an abandoned design approach
- `hospital_type` field exists in `hospitals` but is nullable and unused (all NULL)
- Current table structure includes hospital-specific fields: `bed_capacity`, `bed_occupied`, `accreditation`, `accreditation_expiry`

### Codebase
- Backend: All models reference `Hospital` from `app.domain.tenants.models`
- Frontend: All TypeScript types use `Hospital` interface
- Middleware: Tenant isolation uses `hospital_id` from JWT
- UI: Menu items labeled "Hospitals / Tenants"
- Feature flags: `features` JSONB column already exists for modular enablement

## Decision

### 1. Database Strategy: Keep `hospitals` table as canonical

**Rationale**:
- 20+ foreign key constraints reference `hospitals.id`
- `tenants` table only has 3 records with overlap
- Migrating all FK references would be extremely high-risk
- We'll treat `hospitals` as the multi-tenant organization table (renamed conceptually to "Tenant")

**Implementation**:
- Add new column `tenant_type` to `hospitals` table (NOT NULL, default='hospital')
- Add `tenant_subtype` for finer classification (optional)
- Keep existing hospital-specific columns but make them conditionally required based on type
- Backfill: All existing records get `tenant_type='hospital'` by default
- `tenants` table will be deprecated (future migration to drop it)

### 2. Model Name: Keep `Hospital` as class name

**Rationale**:
- Renaming a core model affects hundreds of files
- The name "Hospital" has become a generic "organization" in the codebase
- We can add `tenant_type` field without renaming
- Documentation will clarify: "Hospital model represents any healthcare tenant"

**Alternative Considered**: Rename to `Tenant` → **Rejected** due to scope

### 3. Field Strategy: Make hospital-specific fields conditional

**Certain fields are only relevant for hospitals**:
- `bed_capacity`, `bed_occupied` - Only for `tenant_type='hospital'`
- `accreditation`, `accreditation_expiry` - Only for hospitals (regulatory)
- `operating_hours` - Relevant for all but format may vary

**Implementation**:
- Keep all columns as-is (nullable where appropriate)
- Add validation in schemas:
  - If `tenant_type='hospital'`, `bed_capacity` required
  - If `tenant_type='clinic'`, skip bed-related validation
- Frontend: Conditionally show/hide fields based on `tenant_type`
- API: Document field requirements per type

### 4. Tenant Type Taxonomy

```yaml
Values for tenant_type:
  - hospital: Full-service medical facility with inpatient beds
    Subtypes: general, specialty, emergency, maternity
    Required fields: bed_capacity, accreditation
    Features: All modules available

  - clinic: Outpatient facility, no inpatient beds
    Subtypes: general, specialty, multi-specialty
    Required fields: None beyond basics
    Features: No bed management, simplified inventory

  - private_practice: Single practitioner or small group
    Subtypes: solo, group_practice
    Required fields: None
    Features: Limited to core clinical and billing

  - specialty_center: Focused services (dialysis, imaging, lab)
    Subtypes: dialysis, radiology, pathology, rehab
    Required fields: service_type, equipment清单
    Features: Module-specific only
```

### 5. Feature Flag Evolution

Current `features` JSONB already supports feature toggles.

**Enhancement**:
- Add `tenant_type` to `features` config to enable type-specific defaults
- Example:
  ```json
  {
    "hospital": {
      "default_features": {"beds": true, "pharmacy": true, "radiology": true},
      "required_modules": ["patients", "billing"]
    },
    "clinic": {
      "default_features": {"beds": false, "pharmacy": false},
      "required_modules": ["patients", "billing"]
    }
  }
  ```

### 6. API & Backend Changes

**Files to modify** (in order):

1. **Schemas** (`backend/app/domain/tenants/schemas.py`):
   - Add `tenant_type: Literal['hospital', 'clinic', 'private_practice', 'specialty_center']`
   - Create conditional validators using Pydantic's `model_validator`
   - Update `HospitalCreate`, `HospitalUpdate`, `HospitalResponse`

2. **Model** (`backend/app/domain/tenants/models.py`):
   - Add `tenant_type` column (Enum type or String)
   - Add index on `tenant_type` for filtering
   - Keep all existing columns (no removal)

3. **Services** (`backend/app/domain/tenants/services.py`):
   - Update `get_all_hospitals` → `get_all_tenants` (or keep name)
   - Add filtering by `tenant_type`
   - Update default feature assignment based on type
   - Modify validation to enforce type-specific rules

4. **Routers** (`backend/app/domain/tenants/router.py`, `v2_router.py`):
   - Update endpoint responses to include `tenant_type`
   - Add query param `?tenant_type=` for filtering
   - Ensure JWT hospital_id still works (no change needed)

5. **Middleware** (`backend/app/core/middleware/tenant_isolation.py`):
   - No changes needed! It uses `hospital_id` generically

6. **Menu Configuration** (frontend):
   - Update `hospital-admin/menu.config.ts` → consider tenant-specific menu variations
   - Conditionally hide/show menu items based on `tenant_type`

### 7. Frontend Changes

**Priority: Dynamic UI based on tenant type**

1. **TypeScript Types** (`frontend/src/lib/types/hospital.ts`):
   - Add `tenant_type` to `HospitalBase`
   - Create union type: `type TenantType = 'hospital' | 'clinic' | 'private_practice' | 'specialty_center'`
   - Keep existing interfaces; add optional subtype

2. **Tenant Form** (`frontend/src/pages/hospital/tenants/components/hospitals.tsx`):
   - Add **Tenant Type selector** (dropdown) at top of form
   - Use `useEffect` to watch type change and:
     - Reset irrelevant fields
     - Show/hide sections dynamically
     - Adjust validation rules
   - Conditional sections:
     - Hospital: Show Bed Management, Accreditation
     - Clinic: Hide bed fields, show consultation_room_count
     - Private Practice: Show practitioner_name, specialty
     - Specialty Center: Show service_type, equipment

3. **Details Dialog**:
   - Display tenant type badge prominently
   - Show type-specific information sections
   - Hide empty sections based on type

4. **Table Column**:
   - Add "Type" column with color-coded badges
   - Allow filtering by type

5. **Menu & Routing**:
   - Consider tenant-type-specific menu customization
   - Some modules may be hidden for certain types

### 8. Migration Plan

```sql
-- Step 1: Add tenant_type column
ALTER TABLE hospitals ADD COLUMN tenant_type VARCHAR(50) DEFAULT 'hospital';

-- Step 2: Backfill (existing are hospitals)
UPDATE hospitals SET tenant_type = 'hospital' WHERE tenant_type IS NULL;

-- Step 3: Add NOT NULL constraint after backfill
ALTER TABLE hospitals ALTER COLUMN tenant_type SET NOT NULL;

-- Step 4: Create index for performance
CREATE INDEX idx_hospitals_tenant_type ON hospitals(tenant_type);

-- Step 5: (Optional) Add check constraint
ALTER TABLE hospitals ADD CONSTRAINT chk_tenant_type
  CHECK (tenant_type IN ('hospital', 'clinic', 'private_practice', 'specialty_center'));
```

**Rollback**: Simply drop the column if issues arise.

### 9. Backward Compatibility

- All existing APIs remain functional (new field has default)
- Existing hospital data automatically gets `tenant_type='hospital'`
- No breaking changes for current hospital-only deployments
- Feature flags ensure existing functionality continues

### 10. Implementation Phases

**Phase 1: Database & Backend Foundation** (Week 1)
- Add `tenant_type` column with migration
- Update model to include the field
- Extend schemas with type validation
- Update services to handle type-specific defaults
- Add comprehensive tests for each tenant type

**Phase 2: API Enhancement** (Week 1-2)
- Update routers to support type filtering
- Add type to response models
- Create new endpoints if needed (e.g., `/tenant-types` lookup)

**Phase 3: Frontend UI Adaptation** (Week 2)
- Add tenant type selector in form
- Implement conditional field rendering
- Update details dialog for type-specific sections
- Add type badge in table
- Add type filter dropdown

**Phase 4: Feature Gating** (Week 3)
- Configure default features per tenant type
- Update feature assignment logic
- Hide/show menu items based on type + features
- Test each tenant type in isolation

**Phase 5: Testing & Documentation** (Week 3-4)
- End-to-end tests for each tenant type
- User guide updates
- Admin documentation on provisioning new tenant types
- Migration guide for existing hospitals to other types (if needed)

## Consequences

### Positive
- Single table maintains all relationships (no FK cascade issues)
- Gradual migration possible (hospital_type → tenant_type)
- No complex data duplication or sync issues
- Extensible: New tenant types can be added via enum
- Feature flags already support module-level control

### Negative
- Some fields will be unused for certain tenant types (data quality issue)
- Mixed semantics: "Hospital" model contains non-hospitals
- Requires discipline to check `tenant_type` before displaying hospital-specific info
- May need view abstraction later to present clean Tenant entity

### Risks & Mitigations
| Risk | Mitigation |
|------|------------|
| Existing queries assume all tenants are hospitals | Code review, add type checks in services |
| Frontend shows irrelevant fields for non-hospitals | Conditional rendering in form |
| Reports and analytics need type awareness | Add tenant_type to all report filters |
| Confusion between `tenants` and `hospitals` tables | Document clearly; eventually drop `tenants` table |

## Related Decisions

- **AD-005: Multi-Tenant Data Isolation** - Tenant isolation middleware will continue using `hospital_id` (no change)
- **AD-012: Feature Flag System** - Will be enhanced to support type-specific default features

---

**Status**: Accepted
**Date**: 2025-03-18
**Author**: PM Agent (Claude Code)
**Decision makers**: PM Agent, System Architect, Backend Lead, Frontend Lead
