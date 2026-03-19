# 🗂️ Corrected Test Organization Migration Plan

**Important**: Earlier analysis incorrectly assumed `tests/` at root was the main suite. **Correction**: `backend/tests/` is the active test suite (~96 files). This plan consolidates everything into `tests/` at project root.

---

## 📊 Current State (Actual)

```
e/Project/docker/healthcare-erp/
├── backend/
│   ├── tests/                    ← MAIN test suite (98 files, active)
│   │   ├── conftest.py (850 lines)
│   │   ├── fixtures/
│   │   └── test_*.py (~97 files)
│   ├── test_*.py                 ← Orphaned (11 files) ❌
│   └── app/
│       ├── domain/orders/tests/  ← Embedded ❌
│       ├── domain/invoices/tests/
│       ├── domain/payments/tests/
│       └── core/webhooks/tests/
├── tests/                        ← Minimal (2 files only)
│   ├── list_models.py
│   └── test_ai_proxy.py
└── backend/pytest.ini            ← Config (duplicate)
```

---

## 🎯 Target Structure

```
tests/ (project root)
├── conftest.py                    ← Merged global fixtures
├── pytest.ini                     ← Single config
├── fixtures/                      ← Preserve existing backend/tests/fixtures
│   ├── patients.json
│   ├── hospitals.json
│   └── roles.json
├── unit/                          ← 70% of tests (fast, isolated)
│   ├── auth/
│   │   ├── test_auth.py
│   │   ├── test_jwt.py
│   │   └── test_sso.py
│   ├── rbac/
│   │   ├── test_rbac_core.py
│   │   ├── test_hierarchy.py
│   │   └── test_wildcards.py
│   ├── tenants/
│   │   ├── test_tenants.py
│   │   └── test_tenant_isolation.py
│   ├── patients/
│   ├── staff/
│   ├── products/
│   ├── licenses/
│   ├── orders/
│   └── ...
├── integration/                   ← 20% (DB, external APIs)
│   ├── database/
│   │   └── test_imports.py
│   ├── supabase/
│   │   └── test_supabase_endpoints.py
│   ├── orthanc/
│   │   └── test_radiology_integration.py
│   ├── inventory/
│   │   ├── test_inventory_integration.py
│   │   └── test_sync_endpoints.py (from backend/)
│   └── external/
│       ├── test_flowripple.py
│       └── test_webhooks.py
├── e2e/                          ← 10% (full workflows)
│   ├── api/
│   │   ├── test_all_endpoints_comprehensive.py
│   │   ├── test_jwt_token_system.py
│   │   ├── test_license_activation_integration.py
│   │   └── ...
│   ├── gateway/
│   │   ├── test_inventory_token.py (from backend/)
│   │   └── test_erp_proxy.py (from backend/)
│   └── scenarios/
│       ├── test_phase6_smoke.py (from backend/)
│       └── test_comprehensive_workflow.py
└── README.md                     (Test organization guide)
```

---

## 📋 Migration Steps (Corrected)

### Step 1: Create Target Structure

```bash
cd /e/Project/docker/healthcare-erp

# Create directory tree
mkdir -p tests/{unit/{auth,rbac,tenants,patients,staff,products,licenses,orders,inventory},integration/{database,supabase,orthanc,inventory,external},e2e/{api,gateway,scenarios},fixtures}

# Note: fixtures/ already exists in backend/tests/ - we'll move it
```

### Step 2: Move Main Test Suite from backend/tests/ to tests/

**Strategy**: Move all ~98 files from `backend/tests/` to `tests/` as a block first, THEN reorganize into unit/integration/e2e.

```bash
# Move everything from backend/tests/ to tests/
mv backend/tests/* tests/
mv backend/tests/.* tests/ 2>/dev/null || true  # hidden files like .keep

# Move fixtures
mv backend/tests/fixtures/* tests/fixtures/ 2>/dev/null || true

# Verify
ls tests/ | wc -l  # Should be ~98+ items now
```

**Now**: All active tests are in `tests/` but still flat (not yet organized)

### Step 3: Extract Domain-Embedded Tests

For each `backend/app/domain/*/tests/`:

```bash
# Orders
mv backend/app/domain/orders/tests/test_orders_service.py tests/unit/orders/
mv backend/app/domain/orders/tests/test_orders_api.py tests/e2e/api/  # or e2e/orders/

# Invoices
mv backend/app/domain/invoices/tests/* tests/e2e/invoices/ 2>/dev/null || true

# Payments
mv backend/app/domain/payments/tests/* tests/e2e/payments/ 2>/dev/null || true

# Core webhooks
mv backend/app/core/webhooks/tests/* tests/integration/webhooks/ 2>/dev/null || true

# Remove empty test directories
rmdir backend/app/domain/*/tests 2>/dev/null || true
rmdir backend/app/core/webhooks/tests 2>/dev/null || true
```

### Step 4: Move Orphaned backend/test_*.py Files

For each file in `backend/test_*.py`, determine type and move:

```bash
# Inventory token test - proxy/inventory integration → integration/inventory/ or e2e/gateway/
mv backend/test_inventory_token.py tests/e2e/gateway/

# ERP proxy tests - API e2e
mv backend/test_erp_proxy.py tests/e2e/gateway/
mv backend/test_proxy_with_client.py tests/e2e/gateway/

# Sync tests - inventory integration
mv backend/test_sync_endpoints.py tests/integration/inventory/
mv backend/test_sync_unit.py tests/unit/inventory/
mv backend/test_sync_integration.py tests/integration/inventory/
mv backend/test_sync_final.py tests/integration/inventory/

# Phase 6 smoke - e2e scenario
mv backend/test_phase6_smoke.py tests/e2e/scenarios/

# Rate limiter - unit test
mv backend/test_rate_limiter.py tests/unit/  # or integration?
```

**After moving**: Verify directory structure and adjust as needed.

### Step 5: Consolidate Duplicate Tests

From Step 1, we have all test files in flat `tests/` (98 files). Now we need to **reorganize** them into unit/integration/e2e subdirectories.

**Tool-assisted categorization**:

```bash
cd tests

# Create domain mapping using grep patterns
cat > categorize_script.py << 'PYTHON'
import os, re
from pathlib import Path

# Classification rules
UNIT_PATTERNS = [
    r'test_rbac_', r'test_tenants_', r'test_auth_', r'test_patients_',
    r'test_staff_', r'test_departments', r'test_rooms_', r'test_products_',
    r'test_licenses_', r'test_mapper', r'test_schema_rest', r'test_imports'
]
INTEGRATION_PATTERNS = [
    r'test_database_imports', r'test_supabase_', r'test_radiology_',
    r'test_inventory_integration', r'test_flowripple', r'test_webhooks',
    r'test_memory_cache', r'test_hybrid_cache', r'test_query'
]
E2E_PATTERNS = [
    r'test_all_endpoints', r'test_admin_', r'test_carts_', r'test_orders_api',
    r'test_invoices_api', r'test_payments_api', r'test_tenant_middleware',
    r'test_hierarchy_auth', r'test_multi_role', r'test_license_activation',
    r'test_webhook_monitoring', r'test_subscriptions'
]

def categorize(filename):
    if any(re.search(pat, filename) for pat in E2E_PATTERNS):
        return 'e2e/api'
    if any(re.search(pat, filename) for pat in INTEGRATION_PATTERNS):
        return 'integration'
    if any(re.search(pat, filename) for pat in UNIT_PATTERNS):
        return 'unit'
    # Default based on heuristics
    if 'service' in filename:
        return 'unit'
    if 'endpoint' in filename or 'api' in filename:
        return 'e2e/api'
    return 'unit'  # default

for f in Path('.').glob('test_*.py'):
    target = categorize(f.name)
    print(f"{f.name} -> {target}/")
PYTHON

python categorize_script.py > move_plan.txt
```

Review `move_plan.txt`, then execute:

```bash
# Execute moves based on plan
while read file target; do
  mkdir -p "$target"
  mv "$file" "$target/" 2>/dev/null || true
done < move_plan.txt
```

**Manual refinements**:
- Some files like `test_all_endpoints_comprehensive.py` → `e2e/api/`
- `test_rbac_*.py` all go to `unit/rbac/`
- `test_tenants_*.py` go to `unit/tenants/`
- `test_orders_*.py` already moved earlier; ensure correct placement

### Step 6: Handle Duplicates During Reorganization

As we move files, we'll encounter duplicates to consolidate:

**RBAC duplicates**: Merge all `test_rbac_*.py` into single `unit/rbac/test_rbac_core.py`:
```bash
cat test_rbac_flow.py test_rbac_simple.py test_rbac_functionality.py > unit/rbac/test_rbac_core.py
# Keep best version of each test case, delete duplicates
```

**Tenant duplicates**: Merge into `unit/tenants/test_tenants.py`
**All-endpoints duplicates**: Keep only `test_all_endpoints_comprehensive.py`, archive others.

### Step 7: Update pytest.ini

**Delete**: `backend/pytest.ini` (no longer used)

**Create**: `pytest.ini` at project root:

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
    unit: Unit tests (fast, isolated)
    integration: Integration tests (DB, external APIs)
    e2e: End-to-end API tests
    slow: Slow tests (>5s)
    rbac: RBAC functionality
    auth: Authentication tests
    patients: Patient management
    orders: Order processing
    inventory: Inventory integration
    tenants: Multi-tenancy
    licenses: License enforcement
    orthanc: DICOM/RIS integration
    webhooks: Webhook tests
    payments: Payment processing
```

### Step 8: Update conftest.py (Root)

**Source**: Use `backend/tests/conftest.py` (850 lines) as base.

**Copy**:
```bash
mv backend/tests/conftest.py tests/conftest.py
```

**Update imports** to work from new location:

The conftest likely has:
```python
sys.path.insert(0, 'backend')
```

That's correct since we're at project root and `backend/` exists.

**Keep** environment variable setup:
```python
os.environ.setdefault('SUPABASE_URL', '...')
```

**Remove** any references to `backend/tests` in path manipulations.

### Step 9: Validate Migration

1. **Test collection**:
   ```bash
   pytest --collect-only 2>&1 | grep -E "collected|error|warning"
   # Expected: No errors/warnings, all tests visible
   ```

2. **Run by type**:
   ```bash
   pytest -m unit -q --tb=line
   pytest -m integration -q --tb=line
   pytest -m e2e -q --tb=line
   ```

3. **Coverage** (baseline unknown, but record):
   ```bash
   pytest --cov=app --cov-report=term 2>&1 | tail -10
   # Save % coverage
   ```

4. **Specific test sanity**:
   ```bash
   pytest tests/unit/rbac/test_rbac_core.py -v  # if created
   pytest tests/e2e/api/test_all_endpoints_comprehensive.py -v --tb=short
   ```

5. **Check for broken imports**:
   ```bash
   pytest --collect-only 2>&1 | grep -i "importerror\|modulenotfound"
   ```

### Step 10: Cleanup and Archive

1. **Archive obsolete files**:
   ```bash
   mkdir -p docs/99-Archive/obsolete-tests
   # Move duplicated/consolidated test files here with manifest
   # Examples: test_all_endpoints.py (if not needed), test_rbac_*.py (after merge)
   ```

2. **Remove empty directories**:
   ```bash
   rmdir backend/tests 2>/dev/null || true
   rmdir tests/fixtures 2>/dev/null || true  # if moved to tests/fixtures
   find backend -type d -empty -delete
   ```

3. **Delete `backend/pytest.ini`**:
   ```bash
   rm -f backend/pytest.ini
   ```

4. **Check for leftover**:
   ```bash
   find backend -name "test_*.py" -o -type d -name "tests"
   # Should be empty or only domain packages with no tests subdir
   ```

### Step 11: Documentation Updates

Create `tests/README.md`:

```markdown
# Test Suite Organization

## Structure
- `tests/unit/` - Fast, isolated tests with mocks
- `tests/integration/` - Database, external API, service integration
- `tests/e2e/` - Full API workflows, multi-domain scenarios

## Running
```bash
pytest                  # all tests
pytest -m unit          # fast unit tests only
pytest -m integration   # integration tests
pytest -m e2e           # end-to-end tests
pytest -k "test_rbac"   # tests matching pattern
```

## Adding New Tests
- Unit tests → `tests/unit/<domain>/`
- Integration → `tests/integration/<domain>/`
- E2E → `tests/e2e/<domain>/`
- Use markers: `@pytest.mark.<domain>` or `@pytest.mark.<type>`
```

### Step 12: Record Migration Results

Update `docs/07-Tests/TEST_ORG_MIGRATION_COMPLETE.md`:

- Files moved (counts by source/destination)
- Test count before/after
- Coverage before/after
- Issues encountered and resolutions
- Date completed

---

## ⚠️ Risk Mitigation

- **Backup**: Full tarball `backup_tests_full_YYYY-MM-DD_HH-MM-SS.tar.gz`
- **Incremental**: Move in phases; verify after each
- **Rollback**: Extract tarball to restore original state
- **Validation**: Coverage must remain within ±2%

---

## ✅ Acceptance Checklist

- [ ] All test files in `tests/` (unit/integration/e2e subdirs)
- [ ] No `test_*.py` files outside `tests/` (except archived)
- [ ] No `*/tests/` directories inside `backend/app/`
- [ ] Single `pytest.ini` at project root
- [ ] Single `tests/conftest.py` with proper PYTHONPATH
- [ ] `pytest --collect-only` succeeds with zero warnings
- [ ] All marker types (`unit`, `integration`, `e2e`) work
- [ ] Coverage within ±2% of pre-migration baseline
- [ ] `docs/07-Tests/TEST_STRATEGY.md` created
- [ ] `tests/README.md` created
- [ ] CI pipeline (if any) uses `pytest` from project root

---

**Start**: 2026-03-19
**Owner**: PM Agent
