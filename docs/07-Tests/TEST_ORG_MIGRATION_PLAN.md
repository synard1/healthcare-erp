# 📋 Test Organization Migration Plan

**Based on**: `TEST_ORGANIZATION_AUDIT.md`
**Status**: Proposed (not yet executed)
**Target Completion**: 1-2 days
**Risk Level**: Medium (requires careful Git management)

---

## 🎯 Migration Goals

1. Consolidate all tests into single hierarchical structure under `tests/`
2. Separate by type: unit/, integration/, e2e/
3. Remove orphaned tests from `backend/` root
4. Extract domain-embedded tests from `backend/app/domain/*/tests/`
5. Delete duplicates and consolidate overlapping tests
6. Standardize pytest configuration
7. Maintain 100% test discovery and coverage

---

## 📦 Target Structure

```
tests/
├── unit/
│   ├── auth/
│   │   ├── test_auth.py
│   │   ├── test_jwt.py
│   │   └── test_sso.py
│   ├── rbac/
│   │   ├── test_rbac_core.py       # merged from test_rbac_*.py
│   │   ├── test_permissions.py
│   │   └── test_hierarchy.py
│   ├── tenants/
│   │   ├── test_tenants.py
│   │   └── test_tenant_isolation.py
│   ├── patients/
│   │   ├── test_patients.py
│   │   └── test_patient_service.py
│   ├── staff/
│   ├── orders/
│   │   ├── test_orders_service.py  # from domain tests
│   │   └── test_orders_api.py
│   ├── inventory/
│   ├── webhooks/
│   └── conftest.py                  # unit test fixtures
├── integration/
│   ├── database/
│   │   └── test_database_imports.py
│   ├── supabase/
│   │   └── test_supabase_endpoints.py
│   ├── orthanc/                    # RIS/PACS integration
│   │   └── test_radiology_integration.py
│   ├── inventory/                  # Inventory service proxy
│   │   ├── test_inventory_integration.py
│   │   └── test_inventory_proxy_e2e.py  # maybe e2e? depends on scope
│   ├── external/
│   │   └── test_flowripple.py
│   └── conftest.py
├── e2e/
│   ├── api/
│   │   ├── test_all_endpoints_comprehensive.py
│   │   ├── test_admin_api.py
│   │   ├── test_licenses_api.py
│   │   └── ...
│   ├── web/
│   │   └── test_frontend_integration.py  # if exists
│   ├── gateway/
│   │   └── test_gateway_routing.py
│   └── conftest.py
├── fixtures/
│   ├── patients.json
│   ├── hospitals.json
│   ├── roles.json
│   └── ...
├── conftest.py                       # root: global fixtures
├── pytest.ini                        # central config
└── (existing test files to be moved)
```

---

## 📝 Migration Steps

### Step 0: Pre-Migration Checklist

- [ ] Commit all current changes (`git add . && git commit -m "pre-test-cleanup"`)
- [ ] Create backup branch: `git branch test-org-backup`
- [ ] Run test suite and generate coverage: `pytest --cov=app --cov-report=html`
  - Save coverage report location
  - Record coverage % (e.g., 78%)
- [ ] Run test collection only: `pytest --collect-only > test_list_before.txt`
  - Count lines to know total test count

---

### Step 1: Create Target Directories

```bash
cd /e/Project/docker/healthcare-erp
mkdir -p tests/{unit/{auth,rbac,tenants,patients,staff,orders,inventory,webhooks,licenses,products},integration/{database,supabase,orthanc,inventory,external},e2e/{api,web,gateway},fixtures}
```

---

### Step 2: Move Orphaned Tests from backend/ (11 files)

**Files**: `backend/test_*.py`

For each file:

1. **Inspect content** to determine type:
   ```bash
   head -30 backend/test_sync_endpoints.py
   # Look for: httpx.AsyncClient → integration/e2e
   # Look for: mocking, isolated → unit
   ```

2. **Determine destination**:
   - `test_erp_proxy.py` → `tests/integration/` or `tests/e2e/api/`
   - `test_inventory_token.py` → `tests/e2e/inventory/` (tests token generation)
   - `test_phase6_smoke.py` → `tests/e2e/` (smoke = e2e)
   - `test_proxy_with_client.py` → `tests/e2e/api/`
   - `test_sync_*.py` → `tests/integration/inventory/` (sync endpoints)
   - `test_rate_limiter.py` → `tests/unit/` or `tests/integration/`

3. **Move**:
   ```bash
   mv backend/test_sync_endpoints.py tests/integration/inventory/
   # etc.
   ```

4. **Rename** if needed to match convention: `test_<domain>_<feature>.py`

5. **Update imports** if they reference paths relative to backend/:
   ```python
   # Before (if exists)
   from backend.app.core.config import settings
   # After (should work with PYTHONPATH=backend)
   from app.core.config import settings
   ```

6. **Verify**:
   ```bash
   pytest tests/integration/inventory/test_sync_endpoints.py --collect-only
   ```

---

### Step 3: Extract Domain-Embedded Tests

**Directories to extract**:
- `backend/app/domain/orders/tests/` (2 files)
- `backend/app/domain/invoices/tests/` (unknown count)
- `backend/app/domain/payments/tests/` (unknown count)
- `backend/app/core/webhooks/tests/` (1 file likely)

**Process**:

1. For each package `backend/app/domain/<domain>/tests/`:
   ```bash
   # Example for orders
   mv backend/app/domain/orders/tests/test_orders_service.py tests/unit/orders/
   mv backend/app/domain/orders/tests/test_orders_api.py tests/e2e/orders/
   # Decide: service tests = unit, API tests = e2e
   ```

2. Delete empty `tests/` subdirectory:
   ```bash
   rmdir backend/app/domain/orders/tests
   ```

3. Verify no imports reference `tests` subdir:
   ```bash
   grep -r "from.*domain.orders.tests" backend/app/ || echo "Clean"
   ```

---

### Step 4: Consolidate Duplicate Tests

**Groups to consolidate**:

#### A. All-endpoints duplicates
- `test_all_endpoints.py`
- `test_all_endpoints_comprehensive.py`
- `test_all_endpoints_final.py`
- `test_all_isolated.py`

**Action**:
1. Keep the **most comprehensive** version (likely `test_all_endpoints_comprehensive.py`)
2. Move to `tests/e2e/api/`
3. Delete the other 3
4. Archive to `docs/99-Archive/tests/` with README explaining duplicate removal

#### B. Tenant tests (6 files)
- `test_tenants_simple.py`
- `test_tenants_debug.py`
- `test_tenants_admin.py`
- `test_tenants_v2.py` (maybe API version testing?)
- `test_auth_tenants.py` (auth + tenant isolation)
- `test_tenant_isolation.py`

**Action**:
1. Merge into `tests/unit/tenants/test_tenants.py` with these test functions:
   - `test_create_tenant()`
   - `test_tenant_isolation_enforcement()`
   - `test_tenant_scoped_queries()`
   - `test_admin_tenant_management()`
   - `test_auth_tenant_binding()`
2. Keep individual tests if they're >500 lines or complex (use judgment)
3. Delete originals after successful merge

#### C. RBAC tests (7 files)
- `test_rbac_flow.py`
- `test_rbac_functionality.py`
- `test_rbac_simple.py`
- `test_rbac_endpoints.py`
- `test_rbac_final.py`
- `test_rbac_product_modules.py`
- `test_rbac_and_master_data.py`

**Action**:
1. Create `tests/unit/rbac/` directory
2. Split into 3 files:
   - `test_rbac_core.py` (flow, simple, functionality) → permission checks, role assignment
   - `test_rbac_api.py` (endpoints) → API integration tests
   - `test_rbac_integration.py` (and_master_data, product_modules) → full-stack tests
3. Merge overlapping tests; keep the best version of each test case
4. Delete originals; archive

---

### Step 5: Reorganize Remaining Flat Tests by Domain

**Strategy**: Use grep to identify domain imports:

```bash
cd tests
for f in test_*.py; do
  domain=$(grep -o "app\.domain\.\([a-z_]*\)" "$f" | head -1 | cut -d. -f3)
  if [ -n "$domain" ]; then
    echo "$f → $domain"
  else
    echo "$f → uncategorized"
  fi
done > domain_mapping.txt
```

Then move files to appropriate `tests/unit/<domain>/` or `tests/e2e/<domain>/` based on test characteristics.

**Domains to create**:
- `unit/auth/` - authentication, JWT, SSO
- `unit/patients/` - patient management
- `unit/staff/` - staff management
- `unit/products/` - product catalog
- `unit/licenses/` - license management
- `e2e/orders/` - orders API (already have tests)
- `e2e/inventory/` - inventory integration proxy tests

---

### Step 6: Update conftest and Fixtures

1. **Move fixtures** if needed: `tests/fixtures/` already exists, keep
2. **Update conftest.py imports** if fixtures moved:
   ```python
   # Before: from fixtures.patients import sample_patient
   # After: from tests.fixtures.patients import sample_patient
   # But better: keep fixtures/ at tests/ level, add to sys.path
   ```
3. **Ensure PYTHONPATH** includes `backend/` so `from app.core...` works from any test location:
   - Add to `conftest.py`:
     ```python
     import sys
     from pathlib import Path
     sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))
     ```

---

### Step 7: Update pytest.ini

**Remove**: `backend/pytest.ini`

**Create/Update**: `pytest.ini` at project root:

```ini
[pytest]
testpaths =
    tests/unit
    tests/integration
    tests/e2e
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts =
    -v
    --tb=short
    --strict-markers
    --asyncio-mode=auto
    --cov=app
    --cov-report=term-missing
    --cov-report=html:htmlcov
markers =
    unit: Unit tests (fast, isolated, mocked)
    integration: Integration tests (DB, external APIs)
    e2e: End-to-end API tests
    slow: Slow tests (>5s)
    rbac: RBAC functionality
    patients: Patient management
    orders: Order processing
    inventory: Inventory integration
    # keep existing markers...
```

---

### Step 8: Validate Migration

1. **Collection check**:
   ```bash
   pytest --collect-only 2>&1 | grep -E "collected|error|warning"
   # Should show all tests, no errors
   ```

2. **Run by type**:
   ```bash
   pytest -m unit -q
   pytest -m integration -q
   pytest -m e2e -q
   ```

3. **Coverage check**:
   ```bash
   pytest --cov=app --cov-report=term
   # Compare % to pre-migration; should be within ±2%
   ```

4. **Check specific tests**:
   ```bash
   pytest tests/unit/rbac/test_rbac_core.py -v
   pytest tests/e2e/api/test_all_endpoints_comprehensive.py -v
   ```

5. **Check for broken imports**:
   ```bash
   pytest --collect-only 2>&1 | grep -i "import error\|modulenotfounderror"
   ```

---

### Step 9: Archive & Cleanup

1. **Move obsolete tests** to `docs/99-Archive/obsolete-tests/`:
   ```bash
   mkdir -p docs/99-Archive/obsolete-tests
   mv backend/test_*.py docs/99-Archive/obsolete-tests/  # if any remain
   # Also archive the duplicate consolidated tests
   ```

2. **Remove empty directories**:
   ```bash
   rmdir backend/app/domain/*/tests 2>/dev/null || true
   ```

3. **Delete `backend/pytest.ini`**:
   ```bash
   rm backend/pytest.ini
   ```

4. **Clean `backend/tests/`** if anything moved from there (but it seems empty)

---

### Step 10: Documentation Updates

1. **Update `docs/07-Tests/TEST_ORG_MIGRATION_COMPLETE.md`**:
   - Date completed
   - Files moved (summary stats)
   - Test count before/after
   - Coverage before/after
   - Known issues or exceptions

2. **Update `docs/07-Tests/TEST_STRATEGY.md`** (new file):
   - Define test pyramid: 70% unit, 20% integration, 10% e2e
   - Explain marker usage
   - Show example test structure
   - Provide guidelines for writing new tests

3. **Update `docs/AI_AGENT_QUICK_START.md`**:
   - Add section: "Test Navigation"
   - Explain test hierarchy
   - Show how to run tests by type/domain
   - Add note about conftest fixtures

4. **Update root `README.md`** (if exists):
   - Add: "Run tests: `pytest` from project root"
   - Mention directory structure

---

## ⚠️ Breakpoints & Rollback Plan

### Before Starting:
- Ensure clean Git working tree
- Tag release: `git tag pre-test-org-cleanup-2025-03-19`
- Push backup branch

### During Migration:
- Commit incrementally after each major step (e.g., "Moved orphaned tests")
- Use `git status` to track renames (Git tracks moves if using `git mv`)

### If Something Breaks:
1. **Stop immediately** - don't continue
2. **Identify failure**: collection error, import error, coverage drop
3. **Rollback one step**: `git checkout HEAD -- tests/` (if staged) or `git reset --hard HEAD` if committed (then rework)
4. **Alternative**: Restore from backup branch: `git checkout test-org-backup -- tests/`

### If CI Fails:
1. Push to a feature branch first (not main)
2. Open PR; let CI run on feature branch
3. If CI fails, fix locally before pushing more
4. Keep main branch working at all times

---

## 📊 Expected Outcomes

### Metrics

| Metric | Before | After Target |
|--------|--------|--------------|
| Test locations | 4 scattered | 1 hierarchy |
| Orphaned files | 11 | 0 |
| Embedded tests | ~15 | 0 |
| Test groups | 1 flat | 3 types (unit/integration/e2e) |
| Time to find test by domain | ~2 min (search) | ~10 sec (cd tests/unit/<domain>) |
| CI reliability | Medium (config confusion) | High (standard pytest.ini) |
| Coverage % | ~78% | ≥76% (±2%) |

### Developer Experience

- ✅ `pytest tests/unit/rbac` - run only RBAC unit tests
- ✅ `pytest -m integration` - run integration tests only
- ✅ `pytest tests/e2e/api` - run API-level tests
- ✅ Clear ownership: tests/unit/auth/ contains auth tests
- ✅ No wondering "where should I put my new test?"
- ✅ CI runs all tests automatically without special paths

---

## 🎓 Follow-up

After migration success:

1. **Create `TEST_STRATEGY.md`** documenting:
   - Test pyramid (70/20/10)
   - When to use unit vs integration vs e2e
   - Fixtures best practices
   - Marker usage guidelines
   - Coverage expectations per domain

2. **Add test creation template**:
   ```
   tests/unit/<domain>/test_<feature>.py
   with example test functions and markers
   ```

3. **Update onboarding docs** to explain test organization

4. **Set up coverage reporting** in CI/CD with minimum thresholds (e.g., unit: 90%, integration: 70%, overall: 80%)

---

## 📞 Questions?

Refer to:
- `docs/07-Tests/TEST_ORGANIZATION_AUDIT.md` (full audit findings)
- `docs/AI_AGENT_QUICK_START.md` (test navigation after reorganization)
- `docs/06-Development/IMPLEMENTATION_PLAN_REFINED.md` (domain structure)
