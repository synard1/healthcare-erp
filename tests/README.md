# Test Suite

This directory contains the organized test suite for the healthcare-erp backend.

## Structure

```
tests/
├── conftest.py          # Global fixtures (app, client, db, tokens)
├── pytest.ini           # Central configuration
├── fixtures/            # Static test data (JSON files)
│
├── unit/                # Fast, isolated tests (70%)
│   ├── auth/
│   ├── rbac/
│   ├── tenants/
│   ├── patients/
│   ├── staff/
│   ├── orders/
│   ├── inventory/
│   ├── licenses/
│   ├── products/
│   ├── departments/
│   ├── rooms/
│   └── webhooks/
│
├── integration/         # Database & external APIs (20%)
│   ├── database/
│   ├── supabase/
│   ├── orthanc/
│   ├── inventory/
│   └── external/
│
└── e2e/                # Full workflows (10%)
    ├── api/
    ├── gateway/
    └── scenarios/
```

## Quick Start

### Run all tests
```bash
pytest
```

### Run by type
```bash
pytest -m unit
pytest -m integration
pytest -m e2e
```

### Run by domain
```bash
pytest -m "unit and rbac"
pytest -m "integration and inventory"
pytest -m "e2e and orders"
```

### Run specific file
```bash
pytest tests/unit/auth/test_auth_me.py -v
```

### With coverage
```bash
pytest --cov=app --cov-report=term-missing
pytest -m unit --cov=app --cov-report=html  # HTML report
```

### Exclude slow tests
```bash
pytest -m "not e2e"
```

## Writing New Tests

### 1. Choose location
- **Unit tests** (fast, mocked) → `tests/unit/<domain>/test_<feature>.py`
- **Integration tests** (real DB/external) → `tests/integration/<domain>/test_<feature>.py`
- **E2E tests** (full workflows) → `tests/e2e/<domain>/test_<workflow>.py`

### 2. Add markers
```python
import pytest

@pytest.mark.unit  # Required: type marker
@pytest.mark.rbac  # Optional: domain marker
class TestMyFeature:
    def test_something(self):
        assert True
```

### 3. Use fixtures
Available fixtures defined in `conftest.py`:
- `client` - Sync FastAPI TestClient
- `async_client` - AsyncClient for async tests
- `admin_token`, `doctor_token` - JWT auth headers
- `db_session` - Database session

Example:
```python
async def test_patient_endpoint(async_client: AsyncClient, admin_token: str):
    response = await async_client.get(
        "/api/v1/patients",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
```

### 4. Naming conventions
- ✅ `test_rbac_permissions.py`
- ✅ `test_order_state_transitions.py`
- ❌ `test_final.py`
- ❌ `test_thing.py`

## Fixtures

### Global fixtures (`conftest.py`)
- `app` - FastAPI application
- `client` - Sync TestClient
- `async_client` - AsyncClient
- `db_session` - AsyncSession (SQLite in-memory for unit)
- `test_hospital` - Sample hospital tenant
- `admin_token` - JWT token for admin
- `doctor_token` - JWT token for doctor
- `clear_cache` - Cache reset fixture

### Static fixtures (`fixtures/`)
JSON files with seed data:
- `hospitals.json`
- `roles.json`
- `patients.json`

Load example:
```python
from pathlib import Path
import json

data = json.loads(Path(__file__).parent.parent / 'fixtures' / 'hospitals.json')
```

## Test Types

| Type | Speed | Dependencies | Use case |
|------|-------|--------------|----------|
| **Unit** | <100ms | Mocked only | Pure logic, error handling |
| **Integration** | 1-10s | Real DB, mocked externals | DB queries, API contracts |
| **E2E** | >10s | Full stack | Business workflows |

**Rule of thumb**: Start with unit test. Only move to integration/e2e if you need to test interaction with external systems.

## Troubleshooting

### ImportError: No module named 'app'
Ensure `tests/conftest.py` adds `backend/` to `sys.path`. This should already be configured.

### Tests fail with environment errors
Check that required environment variables are set (see `tests/conftest.py` for defaults).

### Collection extremely slow
Too many tests in flat directory? ✅ Already fixed. If still slow, use `-k` to filter:
```bash
pytest -k "test_rbac"
```

### Pytest teardown errors
If you see `ValueError: I/O operation on closed file`, this is a pytest 9.0.2 compatibility issue with Python 3.14. Tests still run correctly. Workaround: use `--no-cov` or downgrade pytest to <9.0.

## References

- **Test Strategy**: `docs/07-Tests/TEST_STRATEGY.md`
- **Migration Report**: `docs/07-Tests/TEST_ORG_MIGRATION_COMPLETE.md`
- **Audit Report**: `docs/07-Tests/TEST_ORGANIZATION_AUDIT.md`
- **Pytest docs**: https://docs.pytest.org/
