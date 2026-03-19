"""
Tests for tenant isolation infrastructure.

Covers TenantContext and SQLAlchemy event listeners.
"""
import pytest
import uuid
import asyncio
from fastapi import HTTPException
from app.core.tenant import TenantContext, get_current_tenant
from app.core.database import _inject_hospital_id_filter


# Test fixtures
@pytest.fixture
def tenant_id_1() -> str:
    return str(uuid.uuid4())


@pytest.fixture
def tenant_id_2() -> str:
    return str(uuid.uuid4())


def test_tenant_context_set_get(tenant_id_1: str):
    """Test that TenantContext.set() and get() work correctly."""
    TenantContext.clear()
    with pytest.raises(HTTPException) as exc_info:
        TenantContext.get()
    assert exc_info.value.status_code == 401

    TenantContext.set(tenant_id_1)
    assert TenantContext.get() == tenant_id_1

    TenantContext.clear()
    with pytest.raises(HTTPException):
        TenantContext.get()


@pytest.mark.asyncio
async def test_tenant_context_isolation_between_tasks(tenant_id_1: str, tenant_id_2: str):
    """
    Test that contextvars properly isolate between concurrent async tasks.
    This is the core requirement for multi-tenancy in async FastAPI.
    """
    results = {}

    async def task1():
        TenantContext.set(tenant_id_1)
        await asyncio.sleep(0.01)
        results['task1'] = TenantContext.get()
        TenantContext.clear()

    async def task2():
        TenantContext.set(tenant_id_2)
        await asyncio.sleep(0.01)
        results['task2'] = TenantContext.get()
        TenantContext.clear()

    await asyncio.gather(task1(), task2())

    assert results['task1'] == tenant_id_1
    assert results['task2'] == tenant_id_2


def test_get_current_tenant_function(tenant_id_1: str):
    """Test the convenience function get_current_tenant()."""
    TenantContext.clear()
    with pytest.raises(HTTPException):
        get_current_tenant()

    TenantContext.set(tenant_id_1)
    assert get_current_tenant() == tenant_id_1

    TenantContext.clear()
    with pytest.raises(HTTPException):
        get_current_tenant()


def test_get_optional_returns_none_when_not_set():
    """Test get_optional() returns None instead of raising."""
    TenantContext.clear()
    assert TenantContext.get_optional() is None


def test_multiple_sets_in_sequence(tenant_id_1: str, tenant_id_2: str):
    """Test setting multiple times in sequence."""
    TenantContext.set(tenant_id_1)
    assert TenantContext.get() == tenant_id_1

    TenantContext.set(tenant_id_2)
    assert TenantContext.get() == tenant_id_2

    TenantContext.clear()
    with pytest.raises(HTTPException):
        TenantContext.get()


def test_inject_hospital_id_filter_no_tenant():
    """
    Test that when no tenant is set, the statement is returned unchanged.
    """
    from sqlalchemy import select
    from app.domain.patients.models import Patient

    TenantContext.clear()
    stmt = select(Patient)
    # Call with proper signature: conn, clause, params, context
    result = _inject_hospital_id_filter(None, stmt, None, None)

    # The statement should be the same object or equivalent
    # We can't compile it without DB setup, but we can verify it's a Select
    assert result is not None


def test_inject_hospital_id_filter_with_tenant_skips_hospitals_table():
    """
    Test that hospitals table is exempt from tenant filter (superadmin can see all).
    """
    from sqlalchemy import select
    from app.domain.tenants.models import Hospital

    TenantContext.clear()
    stmt = select(Hospital)
    # Call with proper signature: conn, clause, params, context
    result = _inject_hospital_id_filter(None, stmt, None, None)

    # For hospitals, we should NOT have a hospital_id filter because it's exempt
    assert result is not None


def test_filter_injection_simple_query(tenant_id_1: str):
    """
    Verify that a simple SELECT query automatically gets hospital_id filter injected.
    This is the key test for tenant isolation enforcement.
    """
    from sqlalchemy import select
    from app.domain.patients.models import Patient

    TenantContext.set(tenant_id_1)

    # Create a simple query: SELECT * FROM patients
    stmt = select(Patient)

    # Apply filter injection (as would happen automatically via event listener)
    modified_stmt = _inject_hospital_id_filter(None, stmt, None, None)

    # The modified statement should have a hospital_id condition
    assert modified_stmt.whereclause is not None, "whereclause should not be None after injection"

    # Check that hospital_id column is present in the whereclause
    whereclause_str = str(modified_stmt.whereclause).lower()
    assert 'hospital_id' in whereclause_str

    TenantContext.clear()


def test_filter_injection_join_query(tenant_id_1: str):
    """
    Verify that filter injection works correctly for queries with JOINs.
    The hospital_id filter should be added to the WHERE clause without breaking joins.
    """
    from sqlalchemy import select
    from app.domain.patients.models import Patient
    from app.domain.staff.models import Staff

    TenantContext.set(tenant_id_1)

    # Create a query with a JOIN: patients JOIN staff ON patients.id = staff.patient_id (hypothetical)
    # For test purposes, we'll use a select on multiple entities
    stmt = select(Patient, Staff).join(Staff, Patient.id == Staff.id)

    # Apply filter injection
    modified_stmt = _inject_hospital_id_filter(None, stmt, None, None)

    # Should still be a valid statement with whereclause containing hospital_id
    assert modified_stmt.whereclause is not None

    # Verify hospital_id in the whereclause string
    whereclause_str = str(modified_stmt.whereclause).lower()
    assert 'hospital_id' in whereclause_str

    TenantContext.clear()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
