"""
End-to-End Test for Inventory API Proxy Integration

Tests that the ERP inventory proxy endpoints correctly:
- Forward requests to inventory API with JWT token
- Transform inventory API responses to ERP schemas
- Enforce RBAC permissions
- Handle errors gracefully

Requires:
- Inventory API running on INVENTORY_API_URL (http://localhost:8000)
- Database with test data (users, hospitals, roles, permissions)
"""

import pytest
import uuid
from datetime import timedelta
from httpx import AsyncClient
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import respx

from app.core.config import settings
from app.core.security import create_access_token
from app.domain.users.models import User
from app.domain.rbac.models import Role, Permission, user_roles
from app.domain.tenants.models import Hospital
from tests.conftest import test_settings


@pytest.mark.asyncio
@respx.mock
async def test_inventory_health_proxy(
    async_client: AsyncClient,
    db: AsyncSession,
):
    """Test that /api/v1/inventory/health proxies to inventory API health check."""
    # Create test hospital
    hospital = Hospital(
        id=uuid.uuid4(),
        name="Test Hospital",
        code="TEST",
        is_active=True,
    )
    db.add(hospital)
    await db.commit()
    await db.refresh(hospital)

    # Create test user with role
    user = User(
        id=uuid.uuid4(),
        email="test@example.com",
        hashed_password="dummy",
        is_active=True,
        hospital_id=hospital.id,
    )
    db.add(user)
    await db.commit()

    # Assign hospital_admin role (has inventory:items:read permission)
    role = await db.get(Role, 2)  # hospital_admin from seed
    if role:
        await db.execute(
            user_roles.insert().values(user_id=user.id, role_id=role.id)
        )
        await db.commit()

    # Generate JWT token for this user
    token = create_access_token(
        subject=user.email,
        hospital_id=str(hospital.id),
        roles=["hospital_admin"],
        permissions=["inventory:items:read"],
        expires_delta=timedelta(minutes=15),
    )

    # Test health endpoint (public, no auth required)
    response = await async_client.get("/api/v1/inventory/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert data["integration"] == "inventory"
    assert "api_url" in data


@pytest.mark.asyncio
async def test_inventory_items_proxy_requires_auth(
    async_client: AsyncClient,
):
    """Test that items endpoint requires authentication."""
    # Without auth token should return 401
    response = await async_client.get("/api/v1/inventory/items")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # With invalid token should return 401
    response = await async_client.get(
        "/api/v1/inventory/items",
        headers={"Authorization": "Bearer invalidtoken"}
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio
@respx.mock
async def test_inventory_items_proxy_forbidden_without_permission(
    async_client: AsyncClient,
    db: AsyncSession,
):
    """Test that items endpoint requires inventory:items:read permission."""
    # Create test hospital with user but NO inventory permission
    hospital = Hospital(
        id=uuid.uuid4(),
        name="No Perm Hospital",
        code="NOP",
        is_active=True,
    )
    db.add(hospital)
    await db.commit()
    await db.refresh(hospital)

    user = User(
        id=uuid.uuid4(),
        email="noperm@example.com",
        hashed_password="dummy",
        is_active=True,
        hospital_id=hospital.id,
    )
    db.add(user)
    await db.commit()

    # Generate token without inventory permission
    token = create_access_token(
        subject=user.email,
        hospital_id=str(hospital.id),
        roles=["user"],  # No hospital_admin, so no inventory permission
        permissions=[],
        expires_delta=timedelta(minutes=15),
    )

    response = await async_client.get(
        "/api/v1/inventory/items",
        headers={"Authorization": f"Bearer {token}"},
        params={"hospital_id": str(hospital.id), "limit": 10}
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.asyncio
@respx.mock
async def test_inventory_items_proxy_success(
    async_client: AsyncClient,
    db: AsyncSession,
):
    """Test successful items list response with proper transformation."""
    # Mock inventory API response
    respx.get("http://test-inventory:8001/api/v1/items").mock(
        return_value=[
            {
                "item_id": str(uuid.uuid4()),
                "sku": "TEST-001",
                "name": "Test Item",
                "category": {"code": "CAT-1", "name": "Category 1"},
                "base_uom": "piece",
                "cost_price": 10.50,
                "min_stock_level": 20,
                "quantity": 100,
                "is_critical": False,
                "is_active": True,
            }
        ]
    )

    # Create test hospital and user with permission
    hospital = Hospital(
        id=uuid.uuid4(),
        name="Proxy Test Hospital",
        code="PROXY",
        is_active=True,
    )
    db.add(hospital)
    await db.commit()
    await db.refresh(hospital)

    user = User(
        id=uuid.uuid4(),
        email="proxy@test.com",
        hashed_password="dummy",
        is_active=True,
        hospital_id=hospital.id,
    )
    db.add(user)
    await db.commit()

    # Assign role with inventory:items:read permission
    from app.domain.rbac.models import Permission as PermissionModel
    perm = await db.execute(
        select(PermissionModel).where(
            PermissionModel.name == "inventory:items:read"
        )
    )
    perm_row = perm.scalar_one_or_none()
    if perm_row:
        # Create role and assign
        role = Role(id=uuid.uuid4(), name="test_role", description="Test role")
        db.add(role)
        await db.commit()
        await db.execute(
            user_roles.insert().values(user_id=user.id, role_id=role.id)
        )
        # Add permission to role
        from app.domain.rbac.models import role_permissions
        await db.execute(
            role_permissions.insert().values(role_id=role.id, permission_id=perm_row.id)
        )
        await db.commit()

    token = create_access_token(
        subject=user.email,
        hospital_id=str(hospital.id),
        roles=["test_role"],
        permissions=["inventory:items:read"],
        expires_delta=timedelta(minutes=15),
    )

    response = await async_client.get(
        "/api/v1/inventory/items",
        headers={"Authorization": f"Bearer {token}"},
        params={
            "hospital_id": str(hospital.id),
            "limit": 10,
            "skip": 0
        }
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1

    item = data[0]
    # Verify transformation to InventoryItemListResponse
    assert item["item_id"] is not None
    assert item["sku"] == "TEST-001"
    assert item["name"] == "Test Item"
    assert item["category_code"] == "CAT-1"
    assert item["category_name"] == "Category 1"
    assert item["base_uom"] == "piece"
    assert float(item["cost_price"]) == 10.50
    assert float(item["min_stock_level"]) == 20
    assert float(item["total_stock"]) == 100
    assert item["is_critical"] is False
    assert item["is_active"] is True


@pytest.mark.asyncio
@respx.mock
async def test_inventory_low_stock_proxy(
    async_client: AsyncClient,
    db: AsyncSession,
):
    """Test low stock alerts endpoint transformation."""
    respx.get("http://test-inventory:8001/api/v1/inventory/low-stock").mock(
        return_value=[
            {
                "item_id": str(uuid.uuid4()),
                "name": "Low Stock Item",
                "sku": "LS-001",
                "location_id": str(uuid.uuid4()),
                "location_name": "Warehouse A",
                "current_stock": 5.0,
                "min_stock_level": 50.0,
                "deficit": 45.0,
                "category_name": "Medical Supplies",
            }
        ]
    )

    # Create test user with permission same as above...
    hospital = Hospital(
        id=uuid.uuid4(),
        name="Low Stock Test Hospital",
        code="LS-TEST",
        is_active=True,
    )
    db.add(hospital)
    await db.commit()
    await db.refresh(hospital)

    user = User(
        id=uuid.uuid4(),
        email="lowstock@test.com",
        hashed_password="dummy",
        is_active=True,
        hospital_id=hospital.id,
    )
    db.add(user)
    await db.commit()

    # Assign inventory read permission
    from app.domain.rbac.models import Permission as PermissionModel, Role
    from app.domain.rbac.models import user_roles, role_permissions

    perm = await db.execute(
        select(PermissionModel).where(
            PermissionModel.name == "inventory:items:read"
        )
    )
    perm_row = perm.scalar_one_or_none()

    if perm_row:
        role = Role(id=uuid.uuid4(), name="lowstock_role", description="Low stock test role")
        db.add(role)
        await db.commit()
        await db.execute(
            user_roles.insert().values(user_id=user.id, role_id=role.id)
        )
        await db.execute(
            role_permissions.insert().values(role_id=role.id, permission_id=perm_row.id)
        )
        await db.commit()

    token = create_access_token(
        subject=user.email,
        hospital_id=str(hospital.id),
        roles=["lowstock_role"],
        permissions=["inventory:items:read"],
        expires_delta=timedelta(minutes=15),
    )

    response = await async_client.get(
        "/api/v1/inventory/low-stock",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == status.HTTP_200_OK
    alerts = response.json()
    assert len(alerts) == 1
    alert = alerts[0]
    assert alert["item_id"] is not None
    assert alert["name"] == "Low Stock Item"
    assert float(alert["current_stock"]) == 5.0
    assert float(alert["min_stock_level"]) == 50.0
    assert float(alert["deficit"]) == 45.0
    assert alert["category_name"] == "Medical Supplies"
