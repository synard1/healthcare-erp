# 🧪 Test Strategy

**Last Updated**: 2025-03-19
**Scope**: healthcare-erp backend test suite
**Goal**: Maintainable, fast, reliable test suite with clear boundaries

---

## Table of Contents

1. [Test Pyramid](#test-pyramid)
2. [Directory Structure](#directory-structure)
3. [When to Use Which Test Type](#when-to-use-which-test-type)
4. [Markers & Categorization](#markers--categorization)
5. [Fixtures & Test Data](#fixtures--test-data)
6. [Writing New Tests](#writing-new-tests)
7. [Running Tests](#running-tests)
8. [Coverage Expectations](#coverage-expectations)
9. [Best Practices](#best-practices)

---

## Test Pyramid

We follow the standard test pyramid with domain-specific adaptations:

```
      ┌─────────────────┐
      │   E2E (10%)    │  Full system workflows, multi-domain scenarios
      │  Slow (>10s)   │  API-level integration, real dependencies
      └─────────────────┘
      ┌─────────────────┐
      │ Integration    │  Database, external APIs, service boundaries
      │   (20%)        │  Medium speed (1-10s), semi-real dependencies
      └─────────────────┘
      ┌─────────────────┐
      │     Unit        │  Isolated components, mocked dependencies
      │   (70%)        │  Fast (<1s), no external calls
      └─────────────────┘
```

**Rationale**:
- **70% unit**: Fast feedback loop, developers run locally
- **20% integration**: Catch contract mismatches (DB schemas, API boundaries)
- **10% e2e**: Verify business workflows end-to-end

---

## Directory Structure

```
tests/
├── conftest.py                    # Global fixtures (database, client, auth tokens)
├── pytest.ini                     # Central configuration
├── fixtures/                      # Static test data (JSON, YAML)
│   ├── patients.json
│   ├── hospitals.json
│   ├── roles.json
│   └── ...
├── unit/                          # Fast, isolated tests
│   ├── auth/                      # Authentication & authorization
│   │   ├── test_auth.py
│   │   ├── test_jwt.py
│   │   └── test_sso.py
│   ├── rbac/                      # Role-based access control
│   │   ├── test_rbac_core.py      # Permission checks, role assignment
│   │   ├── test_rbac_api.py       # RBAC endpoint integration
│   │   └── test_hierarchy.py      # Hierarchical permissions
│   ├── tenants/                   # Multi-tenancy
│   │   ├── test_tenants.py
│   │   └── test_tenant_isolation.py
│   ├── patients/                  # Patient management
│   ├── staff/                     # Staff management
│   ├── orders/                    # Order processing service
│   ├── inventory/                 # Inventory integration
│   ├── licenses/                  # License enforcement
│   ├── products/                  # Product catalog
│   ├── departments/               # Department management
│   ├── rooms/                     # Room/location management
│   └── webhooks/                  # Webhook delivery
├── integration/                   # Real dependencies
│   ├── database/                  # Database migrations, schema
│   │   ├── test_imports.py
│   │   ├── test_mapper.py
│   │   └── test_schema_rest.py
│   ├── supabase/                  # Supabase endpoint tests
│   │   └── test_supabase_endpoints.py
│   ├── orthanc/                   # DICOM/RIS PACS integration
│   │   └── test_radiology_integration.py
│   ├── inventory/                 # Inventory service proxy
│   │   ├── test_inventory_integration.py
│   │   └── test_sync_endpoints.py
│   └── external/                  # Third-party APIs
│       ├── test_flowripple.py
│       └── test_webhooks.py
└── e2e/                          # Full workflows
    ├── api/                      # End-to-end API tests
    │   ├── test_all_endpoints_comprehensive.py
    │   ├── test_jwt_token_system.py
    │   ├── test_license_activation_integration.py
    │   ├── test_admin_hospital_comprehensive.py
    │   ├── test_carts_api.py
    │   ├── test_orders_api.py
    │   ├── test_payments_api.py
    │   └── ...
    ├── gateway/                  # Nginx gateway routing
    │   ├── test_inventory_token.py
    │   ├── test_erp_proxy.py
    │   └── test_proxy_with_client.py
    └── scenarios/                # Multi-domain scenarios
        ├── test_phase6_smoke.py
        └── test_comprehensive_workflow.py
```

---

## When to Use Which Test Type

### Unit Tests (`tests/unit/`)
**Use when**:
- Testing a single function/method in isolation
- Testing business logic without external dependencies
- Testing error handling with mocked failures
- Fast feedback needed (<100ms per test)

**Characteristics**:
- No real database (use SQLite in-memory or mocks)
- No real HTTP calls (use `respx` or `unittest.mock`)
- No external services (Supabase, Redis, etc.)
- Dependencies injected via fixtures

**Example**:
```python
def test_calculate_order_total_with_tax():
    # Arrange: create order items with known prices
    items = [OrderItem(price=100, quantity=2), ...]

    # Act: call pure function
    total = calculate_order_total(items, tax_rate=0.08)

    # Assert: deterministic result
    assert total == Decimal('216.00')
```

### Integration Tests (`tests/integration/`)
**Use when**:
- Testing database queries/schema
- Testing external API contracts (Supabase, Orthanc)
- Testing service-to-service communication
- Verifying configuration

**Characteristics**:
- Real database (test database or testcontainers)
- Real HTTP calls to test doubles (not production)
- External services mocked or use test instances
- Slower than unit (1-10s) but still reasonably fast

**Example**:
```python
@pytest.mark.integration
async def test_database_import_success():
    # Use real test database
    db = await get_test_database()

    # Execute import
    result = await import_master_data(db, fixtures)

    # Verify database state
    assert await db.roles.count() == 5
```

### E2E Tests (`tests/e2e/`)
**Use when**:
- Testing complete user workflows
- Testing authentication + authorization flows
- Testing API contracts with full middleware stack
- Regression testing critical paths

**Characteristics**:
- Full stack: FastAPI app + middleware + routes
- Real (or nearly real) database
- Test data seeded via fixtures
- Slowest tests (>10s) but highest confidence
- Should cover only **key workflows**, not every endpoint

**Example**:
```python
@pytest.mark.e2e
async def test_complete_order_lifecycle():
    # 1. Authenticate as hospital admin
    token = await login(admin_user)

    # 2. Create patient
    patient = await create_patient(token, {...})

    # 3. Create cart with items
    cart = await create_cart(token, patient.id)

    # 4. Place order
    order = await place_order(token, cart.id)

    # 5. Verify order appears in patient history
    orders = await get_patient_orders(token, patient.id)
    assert order.id in [o.id for o in orders]
```

---

## Markers & Categorization

### Primary Markers (One per test file)

Each test file should have **exactly one** primary marker indicating its type:

```python
import pytest

@pytest.mark.unit
class TestOrderService:
    ...

# OR

@pytest.mark.integration
async def test_database_migration():
    ...

# OR

@pytest.mark.e2e
async def test_complete_checkout_flow():
    ...
```

**Marker definitions** (in `pytest.ini`):
- `unit`: Fast, isolated tests (<100ms)
- `integration`: Database, external APIs (1-10s)
- `e2e`: Full workflows (>10s)

### Secondary Domain Markers (Optional)

Add domain markers for targeted runs:

```python
@pytest.mark.auth      # Authentication/authorization
@pytest.mark.rbac      # Role-based access control
@pytest.mark.patients  # Patient management
@pytest.mark.orders    # Order processing
@pytest.mark.inventory # Inventory integration
@pytest.mark.tenants   # Multi-tenancy
@pytest.mark.licenses  # License enforcement
@pytest.mark.orthanc   # DICOM/RIS
@pytest.mark.webhooks  # Webhook delivery
@pytest.mark.payments  # Payment processing
```

**Combined usage**:
```bash
pytest -m "unit and rbac"       # RBAC unit tests only
pytest -m "integration or e2e"  # All non-unit tests
pytest -m "not e2e"             # Skip slow e2e tests
pytest -k "test_tenant"         # Name-based selection
```

---

## Fixtures & Test Data

### Global Fixtures (`tests/conftest.py`)

Defined at project root, available to all tests:

- `app`: FastAPI application instance
- `client`: `TestClient` for sync tests
- `async_client`: `AsyncClient` for async tests
- `db_session`: Database session (SQLite in-memory for unit)
- `test_hospital`: Sample hospital tenant
- `admin_token`: JWT token for admin user
- `doctor_token`: JWT token for doctor user
- `clear_cache`: Fixture to reset cache between tests
- `mock_supabase`: Supabase client mock

### Domain-Specific Fixtures

Place in `tests/unit/<domain>/conftest.py` if needed. Example:

```python
# tests/unit/orders/conftest.py
@pytest.fixture
def sample_order() -> Order:
    return Order(
        id=uuid.uuid4(),
        number="ORD-2025-0001",
        status="pending",
        hospital_id=TEST_HOSPITAL_ID,
    )
```

### Static Test Data (`tests/fixtures/`)

JSON/YAML files for seed data:

```json
{
  "hospitals": [
    { "id": "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac", "name": "Test Hospital A" }
  ],
  "roles": [
    { "id": "admin", "name": "Hospital Admin", "permissions": ["*"] }
  ]
}
```

Load in tests:
```python
import json
from pathlib import Path

fixtures = json.loads(Path(__file__).parent.parent / 'fixtures' / 'hospitals.json')
```

---

## Writing New Tests

### Step-by-step

1. **Choose location**:
   - Unit → `tests/unit/<domain>/test_<feature>.py`
   - Integration → `tests/integration/<domain>/test_<feature>.py`
   - E2E → `tests/e2e/<domain>/test_<workflow>.py`

2. **Add primary marker**:
   ```python
   import pytest

   @pytest.mark.unit  # or integration, e2e
   class TestMyFeature:
       ...
   ```

3. **Add domain marker** (optional):
   ```python
   @pytest.mark.patients  # or orders, rbac, etc.
   ```

4. **Use fixtures** from `conftest.py`:
   ```python
   async def test_something(async_client: AsyncClient, admin_token: str):
       response = await async_client.get("/api/v1/patients", headers={"Authorization": f"Bearer {admin_token}"})
       assert response.status_code == 200
   ```

5. **Follow naming convention**: `test_<domain>_<behavior>.py`
   - ✅ `test_rbac_permissions.py`
   - ✅ `test_order_state_transitions.py`
   - ❌ `test_final.py`
   - ❌ `test_thing.py`

6. **Keep tests independent**: No shared state, each test can run in any order.

---

## Running Tests

### All tests
```bash
pytest
```

### By type
```bash
pytest -m unit
pytest -m integration
pytest -m e2e
```

### By domain
```bash
pytest -m "unit and rbac"
pytest -m "integration and inventory"
```

### By path
```bash
pytest tests/unit/auth/
pytest tests/e2e/api/test_orders_api.py
```

### With coverage
```bash
pytest --cov=app --cov-report=term-missing
pytest --cov=app --cov-report=html  # Open htmlcov/index.html
pytest -m unit --cov=app --cov-report=term
```

### Excluding slow tests
```bash
pytest -m "not e2e"
```

### Verbose with line numbers
```bash
pytest -vv --tb=short
```

### Parallel execution (if `pytest-xdist` installed)
```bash
pytest -n auto  # Use all CPU cores
```

---

## Coverage Expectations

**Overall target**: 85%+ (aim for 90%+)

**Per-type targets**:
- **Unit tests**: 90%+ (they exercise logic directly)
- **Integration tests**: 70%+ (cover external boundaries)
- **E2E tests**: 50%+ (cover workflows, not all code paths)

**Do NOT** chase 100% coverage at expense of test quality. Coverage is a metric, not a goal.

**Key areas must be covered**:
- Authentication & authorization (all RBAC paths)
- Multi-tenancy isolation (no cross-tenant leaks)
- Payment processing (financial transactions)
- License validation (enforcement points)
- Data migrations (backward compatibility)

---

## Best Practices

### DO ✅

- **Keep tests fast**: Unit tests <100ms, integration <10s, e2e <60s
- **Use fixtures**: Reusable setup in `conftest.py`
- **Test one thing**: Each test verifies single behavior
- **Use descriptive names**: `test_should_raise_when_permission_missing()` not `test_1()`
- **Arrange-Act-Assert**: Clear structure with blank lines between phases
- **Mock external calls**: Use `respx` for HTTP, `unittest.mock` for services
- **Clean up after**: Use fixtures with `yield` + teardown, or `request.addfinalizer`
- **Test error cases**: Not just happy path
- **Commit test fixtures**: JSON/YAML files should be versioned
- **Use factory_boy** (if implemented): Programmatic test data generation

### DON'T ❌

- **Don't test implementation details**: Test **behavior**, not internal method calls
- **Don't use real external services**: Mock Supabase, Orthanc, Stripe, etc.
- **Don't share state**: No module-level mutable variables
- **Don't skip**: `@pytest.mark.skip` without TODO comment
- **Don't flake**: Tests must be deterministic (no random failures)
- **Don't ignore warnings**: Fix deprecation warnings, don't suppress
- **Don't duplicate**: Consolidate similar tests; keep only necessary variations
- **Don't mix types**: Don't write e2e test in `unit/` directory

### Antipatterns to Avoid

1. **Test sprawl**: Tests scattered across project → ✅ Fixed by this reorganization
2. **Embedded tests**: Tests inside production packages → ❌ Never do this
3. **Orphaned tests**: Test files in wrong directory → ❌ All tests in `tests/`
4. **Duplicate test files**: Same test in multiple locations → ❌ Consolidate
5. **Generic names**: `test_final.py`, `test_thing.py` → ❌ Use descriptive names
6. **Huge test files**: 1000+ line test files → ❌ Split by domain/behavior
7. **Over-mocking**: Mocking everything including simple queries → ❌ Use real DB for integration
8. **Happy path only**: No negative tests → ❌ Test errors, edge cases, validation

---

## CI/CD Integration

### Recommended Pipeline

```yaml
on: [push, pull_request]

jobs:
  test-unit:
    runs-on: ubuntu-latest
    steps:
      - run: pip install -r requirements.txt
      - run: pytest -m unit --cov=app --cov-report=xml
      - run: coverage report --fail-under=85

  test-integration:
    runs-on: ubuntu-latest
    steps:
      - run: pip install -r requirements.txt
      - run: docker-compose up -d postgres redis  # Start test dependencies
      - run: pytest -m integration --cov=app
      - run: coverage report --fail-under=70

  test-e2e:
    runs-on: ubuntu-latest
    steps:
      - run: pip install -r requirements.txt
      - run: pytest -m e2e --tb=short
    # Optional: run only on main or nightly
```

---

## Troubleshooting

### ImportError: cannot import name 'X' from 'app.domain.Y'

**Cause**: Test moved but imports still reference old package structure.
**Fix**: Ensure `tests/conftest.py` adds `backend/` to `sys.path` before imports.

### No module named 'app'

**Cause**: `backend/` not in PYTHONPATH.
**Fix**: Verify in `tests/conftest.py`:
```python
sys.path.insert(0, str(Path(__file__).parent.parent / 'backend'))
```

### pytest collection slow

**Cause**: Too many test files in flat directory.
**Fix**: ✅ Already resolved by organizing into subdirectories. Still slow? Use `-k` to filter.

### Tests fail randomly (flaky)

**Cause**: Shared state, race conditions, timing issues.
**Fix**:
- Ensure fixtures create fresh data per test
- Use `pytest.mark.asyncio` for async tests
- Avoid global mutable state
- Check for database connection leaks

### Coverage not counting some files

**Cause**: Missing `# pragma: no cover` or files not imported.
**Fix**: Add `# pragma: no cover` for:
- `if __name__ == "__main__":` blocks
- Import-only guard clauses
- Debug code

---

## References

- **Test Organization**: `docs/07-Tests/TEST_ORG_MIGRATION_COMPLETE.md`
- **Migration Plan**: `docs/07-Tests/TEST_ORG_MIGRATION_PLAN_CORRECTED.md`
- **Audit Report**: `docs/07-Tests/TEST_ORGANIZATION_AUDIT.md`
- **Pytest docs**: https://docs.pytest.org/
- **Testing Best Practices**: https://docs.python-guide.org/writing/tests/

---

**Maintained by**: PM Agent (Claude Code)
**Next Review**: 2025-04-19 (monthly)
