"""
Inventory Integration - Test Suite (API Proxy Pattern)

Tests the ERP's proxy access to the external Inventory Management System API.
Uses JWT token forwarding for authentication and tenant isolation.
"""

import pytest
from uuid import UUID
from unittest.mock import AsyncMock, patch, MagicMock
import respx
import httpx

from fastapi import status
from httpx import AsyncClient

from app.main import app
from app.core.clients.inventory_client import (
    InventoryClient,
    InventoryAPIError,
    InventoryAPIAuthenticationError,
    InventoryAPIResponseError,
)
from app.domain.inventory_items.router import router as inventory_router
from app.core.config import settings

# ─────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────

@pytest.fixture
def sample_hospital_id():
    """Sample hospital UUID for testing."""
    return UUID("11111111-1111-1111-1111-111111111111")

@pytest.fixture
def sample_jwt_token():
    """Mock JWT token for inventory API calls."""
    return "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test.token"

@pytest.fixture
def sample_item_response():
    """Mock inventory API item response."""
    return {
        "item_id": "22222222-2222-2222-2222-222222222222",
        "sku": "TEST-ITEM-001",
        "name": "Test Medical Item",
        "description": "A test item",
        "base_uom": "piece",
        "default_vendor_id": None,
        "min_stock_level": 50.0,
        "max_stock_level": 200.0,
        "safety_stock": 10.0,
        "reorder_quantity": 100.0,
        "cost_price": 25.50,
        "is_critical": False,
        "department_type": "general",
        "lead_time_days": 7,
        "traceability_level": "none",
        "purchase_uom": None,
        "purchase_uom_qty": 1.0,
        "issue_uom": None,
        "issue_uom_qty": 1.0,
        "item_attributes": {},
        "is_active": True,
        "created_at": "2025-01-01T00:00:00Z",
        "updated_at": "2025-01-01T00:00:00Z",
        "quantity": 150.0,  # Total stock from inventory list view
        "category": {
            "category_id": "33333333-3333-3333-3333-333333333333",
            "code": "MED-SUP",
            "name": "Medical Supplies"
        }
    }

@pytest.fixture
def sample_category_response():
    """Mock inventory API category response."""
    return {
        "category_id": "33333333-3333-3333-3333-333333333333",
        "parent_id": None,
        "path": "/medical/supplies",
        "code": "MED-SUP",
        "name": "Medical Supplies",
        "description": "General medical supplies",
        "created_at": "2025-01-01T00:00:00Z",
        "updated_at": "2025-01-01T00:00:00Z",
    }

@pytest.fixture
def sample_location_response():
    """Mock inventory API location response."""
    return {
        "location_id": "55555555-5555-5555-5555-555555555555",
        "parent_location_id": None,
        "path": "/main/warehouse",
        "location_type": "warehouse",
        "code": "WH-01",
        "name": "Main Warehouse",
        "description": "Main storage facility",
        "room": "A1",
        "floor": 1,
        "is_active": True,
        "created_at": "2025-01-01T00:00:00Z",
        "updated_at": "2025-01-01T00:00:00Z",
    }

@pytest.fixture
def sample_stock_response():
    """Mock inventory API stock level response."""
    return {
        "inventory_id": "44444444-4444-4444-4444-444444444444",
        "hospital_id": "11111111-1111-1111-1111-111111111111",
        "item_id": "22222222-2222-2222-2222-222222222222",
        "location_id": "55555555-5555-5555-5555-555555555555",
        "quantity": 150.0,
        "reserved_quantity": 10.0,
        "available_quantity": 140.0,
        "item_name": "Test Medical Item",
        "item_code": "TEST-ITEM-001",
        "location_name": "Main Warehouse"
    }

@pytest.fixture
def sample_low_stock_alert():
    """Mock low stock alert response."""
    return {
        "item_id": "22222222-2222-2222-2222-222222222222",
        "name": "Test Medical Item",
        "sku": "TEST-ITEM-001",
        "location_id": "55555555-5555-5555-5555-555555555555",
        "location_name": "Main Warehouse",
        "current_stock": 30.0,
        "min_stock_level": 50.0,
        "deficit": 20.0,
        "category_name": "Medical Supplies"
    }

# ─────────────────────────────────────────────────────────────
# Unit Tests - InventoryClient
# ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_inventory_client_initialization():
    """Test that InventoryClient can be instantiated."""
    client = InventoryClient(base_url="http://test-inventory:8001")
    assert client.base_url == "http://test-inventory:8001"
    await client.close()

@pytest.mark.asyncio
async def test_inventory_client_initialization_fails_without_url():
    """Test that InventoryClient raises error if no URL configured."""
    # Temporarily clear the setting
    original_url = settings.INVENTORY_API_URL
    try:
        settings.INVENTORY_API_URL = None
        with pytest.raises(ValueError, match="INVENTORY_API_URL must be configured"):
            InventoryClient()
    finally:
        settings.INVENTORY_API_URL = original_url

@pytest.mark.asyncio
@respx.mock
async def test_get_items_success(sample_hospital_id, sample_jwt_token, sample_item_response):
    """Test InventoryClient.get_items makes correct API call."""
    # Mock inventory API response
    respx.get("http://test-inventory:8001/api/v1/items").mock(
        return_value=httpx.Response(200, json=[sample_item_response])
    )

    client = InventoryClient(base_url="http://test-inventory:8001")
    items = await client.get_items(
        hospital_id=sample_hospital_id,
        jwt_token=sample_jwt_token,
        page=1,
        page_size=20
    )

    assert len(items) == 1
    assert items[0]["item_id"] == sample_item_response["item_id"]
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_get_items_forwards_jwt_header(sample_hospital_id, sample_jwt_token, sample_item_response):
    """Test that JWT token is correctly forwarded in Authorization header."""
    def check_auth(request):
        assert request.headers["Authorization"] == f"Bearer {sample_jwt_token}"
        return httpx.Response(200, json=[sample_item_response])

    respx.get("http://test-inventory:8001/api/v1/items").mock(side_effect=check_auth)

    client = InventoryClient(base_url="http://test-inventory:8001")
    await client.get_items(
        hospital_id=sample_hospital_id,
        jwt_token=sample_jwt_token
    )
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_get_item_success(sample_hospital_id, sample_jwt_token, sample_item_response):
    """Test InventoryClient.get_item."""
    item_id = UUID(sample_item_response["item_id"])
    respx.get(f"http://test-inventory:8001/api/v1/items/{item_id}").mock(
        return_value=httpx.Response(200, json=sample_item_response)
    )

    client = InventoryClient(base_url="http://test-inventory:8001")
    item = await client.get_item(item_id, sample_hospital_id, sample_jwt_token)

    assert item["item_id"] == sample_item_response["item_id"]
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_get_stock_levels_success(sample_hospital_id, sample_jwt_token, sample_stock_response):
    """Test InventoryClient.get_stock_levels."""
    respx.get("http://test-inventory:8001/api/v1/inventory").mock(
        return_value=httpx.Response(200, json=[sample_stock_response])
    )

    client = InventoryClient(base_url="http://test-inventory:8001")
    stocks = await client.get_stock_levels(
        hospital_id=sample_hospital_id,
        jwt_token=sample_jwt_token
    )

    assert len(stocks) == 1
    assert stocks[0]["item_id"] == sample_stock_response["item_id"]
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_get_low_stock_alerts_success(sample_hospital_id, sample_jwt_token, sample_low_stock_alert):
    """Test InventoryClient.get_low_stock_alerts."""
    respx.get("http://test-inventory:8001/api/v1/inventory/low-stock").mock(
        return_value=httpx.Response(200, json=[sample_low_stock_alert])
    )

    client = InventoryClient(base_url="http://test-inventory:8001")
    alerts = await client.get_low_stock_alerts(sample_hospital_id, sample_jwt_token)

    assert len(alerts) == 1
    assert alerts[0]["deficit"] == sample_low_stock_alert["deficit"]
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_get_categories_success(sample_hospital_id, sample_jwt_token, sample_category_response):
    """Test InventoryClient.get_categories."""
    respx.get("http://test-inventory:8001/api/v1/categories").mock(
        return_value=httpx.Response(200, json=[sample_category_response])
    )

    client = InventoryClient(base_url="http://test-inventory:8001")
    categories = await client.get_categories(sample_hospital_id, sample_jwt_token)

    assert len(categories) == 1
    assert categories[0]["code"] == sample_category_response["code"]
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_get_locations_success(sample_hospital_id, sample_jwt_token, sample_location_response):
    """Test InventoryClient.get_locations."""
    respx.get("http://test-inventory:8001/api/v1/locations").mock(
        return_value=httpx.Response(200, json=[sample_location_response])
    )

    client = InventoryClient(base_url="http://test-inventory:8001")
    locations = await client.get_locations(sample_hospital_id, sample_jwt_token)

    assert len(locations) == 1
    assert locations[0]["code"] == sample_location_response["code"]
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_health_check_success():
    """Test InventoryClient.health_check."""
    respx.get("http://test-inventory:8001/health").mock(
        return_value=httpx.Response(200, json={"status": "healthy"})
    )

    client = InventoryClient(base_url="http://test-inventory:8001")
    result = await client.health_check()

    assert result["status"] == "healthy"
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_api_error_handling_401(sample_hospital_id, sample_jwt_token):
    """Test that 401 errors raise InventoryAPIAuthenticationError."""
    respx.get("http://test-inventory:8001/api/v1/items").mock(
        return_value=httpx.Response(401, json={"detail": "Invalid token"})
    )

    client = InventoryClient(base_url="http://test-inventory:8001")
    with pytest.raises(InventoryAPIAuthenticationError):
        await client.get_items(sample_hospital_id, sample_jwt_token)
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_api_error_handling_500(sample_hospital_id, sample_jwt_token):
    """Test that 5xx errors raise InventoryAPIResponseError."""
    respx.get("http://test-inventory:8001/api/v1/items").mock(
        return_value=httpx.Response(500, json={"detail": "Server error"})
    )

    client = InventoryClient(base_url="http://test-inventory:8001")
    with pytest.raises(InventoryAPIResponseError):
        await client.get_items(sample_hospital_id, sample_jwt_token)
    await client.close()

@pytest.mark.asyncio
@respx.mock
async def test_api_connection_error_retry(sample_hospital_id, sample_jwt_token):
    """Test that connection errors are retried with exponential backoff."""
    # Mock to fail twice then succeed
    route = respx.get("http://test-inventory:8001/api/v1/items").mock(
        side_effect=[
            httpx.ConnectError("Connection failed"),
            httpx.ConnectError("Connection failed again"),
            httpx.Response(200, json=[]),
        ]
    )

    client = InventoryClient(base_url="http://test-inventory:8001", timeout=1)
    items = await client.get_items(sample_hospital_id, sample_jwt_token)

    assert items == []
    assert route.call_count == 3  # Two failures + one success
    await client.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
