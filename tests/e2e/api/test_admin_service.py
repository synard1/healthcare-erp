"""
Unit tests for AdminMetricsService.

Tests both superadmin metrics aggregation and hospital admin metrics aggregation.
Uses mocking to simulate Supabase REST API responses.
"""

import pytest
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from app.domain.admin.services import AdminMetricsService
from app.domain.admin.models import (
    SuperadminDashboardMetrics,
    HospitalAdminDashboardMetrics
)

# ==================== FIXTURES ====================

@pytest.fixture
def mock_supabase_client():
    """Create a mock SupabaseClient."""
    with patch('app.domain.admin.services.supabase_client') as mock_client:
        mock_client.client = MagicMock()
        mock_client.client.get = AsyncMock()
        mock_client.headers = {}
        mock_client.supabase_url = "https://test.supabase.co"
        mock_client.list_hospitals = AsyncMock(return_value={"items": [], "total": 0})
        yield mock_client

@pytest.fixture
def mock_cache_service():
    """Create a mock cache service."""
    with patch('app.domain.admin.services.hybrid_cache_service') as mock_cache:
        mock_cache.get = AsyncMock(return_value=None)
        mock_cache.set = AsyncMock(return_value=True)
        mock_cache.delete = AsyncMock(return_value=True)
        mock_cache.invalidate_pattern = AsyncMock(return_value=True)
        yield mock_cache

@pytest.fixture
def service(mock_supabase_client, mock_cache_service):
    """Create AdminMetricsService with mocked dependencies."""
    return AdminMetricsService()

# ==================== SUPERADMIN METRICS TESTS ====================

@pytest.mark.asyncio
async def test_get_superadmin_metrics_with_partial_data(service, mock_supabase_client, mock_cache_service):
    """Test superadmin metrics with some data returns valid structure."""

    # Mock list_hospitals to return data
    mock_supabase_client.list_hospitals = AsyncMock(return_value={
        "items": [
            {"id": uuid4(), "name": "Hospital A", "is_active": True},
            {"id": uuid4(), "name": "Hospital B", "is_active": False}
        ],
        "total": 2
    })

    # All other API calls return empty arrays (no data)
    async def mock_http_get(url, params=None, headers=None):
        response = MagicMock()
        response.status_code = 200
        response.json.return_value = []
        return response

    mock_supabase_client.client.get.side_effect = mock_http_get

    metrics = await service.get_superadmin_metrics()

    # Verify structure and types
    assert isinstance(metrics, SuperadminDashboardMetrics)
    assert isinstance(metrics.hospitals.total, int)
    assert metrics.hospitals.total >= 0
    assert isinstance(metrics.pending_orders.count, int)
    assert isinstance(metrics.license_expirations.next_30_days, int)
    assert isinstance(metrics.system_health.api_response_time_ms, int)
    assert isinstance(metrics.recent_activity, list)
    assert isinstance(metrics.revenue_summary.today, float)
    assert isinstance(metrics.revenue_summary.this_month, float)
    assert isinstance(metrics.revenue_summary.this_year, float)


@pytest.mark.asyncio
async def test_get_superadmin_metrics_empty_data(service, mock_supabase_client):
    """Test superadmin metrics with completely empty database."""

    mock_supabase_client.list_hospitals = AsyncMock(return_value={"items": [], "total": 0})

    async def mock_http_get(url, params=None, headers=None):
        response = MagicMock()
        response.status_code = 200
        response.json.return_value = []
        return response

    mock_supabase_client.client.get.side_effect = mock_http_get

    metrics = await service.get_superadmin_metrics()

    assert isinstance(metrics, SuperadminDashboardMetrics)
    assert metrics.hospitals.total == 0
    assert metrics.pending_orders.count == 0
    assert metrics.license_expirations.next_30_days == 0
    assert metrics.system_health.db_status in ['ok', 'degraded', 'down']
    assert metrics.revenue_summary.today == 0.0


@pytest.mark.asyncio
async def test_get_superadmin_metrics_caching(service, mock_supabase_client, mock_cache_service):
    """Test that superadmin metrics are cached."""

    mock_supabase_client.list_hospitals = AsyncMock(return_value={"items": [], "total": 0})
    mock_supabase_client.client.get = AsyncMock(return_value=MagicMock(status_code=200, json=lambda: []))

    # First call - cache miss
    await service.get_superadmin_metrics()
    assert mock_cache_service.get.await_count == 1
    assert mock_cache_service.set.await_count == 1

    # Reset mocks
    mock_cache_service.get.reset_mock()
    mock_cache_service.set.reset_mock()
    mock_supabase_client.list_hospitals.reset_mock()

    # Second call with cache hit
    cached_metrics = SuperadminDashboardMetrics()
    mock_cache_service.get.return_value = cached_metrics

    result = await service.get_superadmin_metrics()
    assert result is cached_metrics
    mock_supabase_client.list_hospitals.assert_not_called()


@pytest.mark.asyncio
async def test_get_superadmin_metrics_error_handling(service, mock_supabase_client):
    """Test superadmin metrics handles errors gracefully."""

    # Make list_hospitals raise an exception
    mock_supabase_client.list_hospitals = AsyncMock(side_effect=Exception("Database error"))

    # Should still return valid empty metrics instead of raising
    metrics = await service.get_superadmin_metrics()

    assert isinstance(metrics, SuperadminDashboardMetrics)
    assert metrics.hospitals.total == 0


# ==================== HOSPITAL ADMIN METRICS TESTS ====================

TEST_HOSPITAL_ID = uuid4()

@pytest.mark.asyncio
async def test_get_hospital_admin_metrics_with_data(service, mock_supabase_client, mock_cache_service):
    """Test hospital admin metrics with some data returns valid structure."""

    hospital_id = TEST_HOSPITAL_ID

    async def mock_http_get(url, params=None, headers=None):
        response = MagicMock()
        response.status_code = 200

        if "licenses" in url and params and params.get('hospital_id') == f'eq.{hospital_id}':
            response.json.return_value = [
                {
                    "id": uuid4(),
                    "seat_count": 50,
                    "expires_at": date.today().isoformat(),
                    "billing_cycle": "monthly",
                    "products": {"name": "Test Product"}
                }
            ]
        elif "carts" in url:
            response.json.return_value = [{"id": uuid4()}]
        elif "cart_items" in url:
            response.json.return_value = [
                {"quantity": 5, "unit_price": "100000"},
                {"quantity": 2, "unit_price": "250000"}
            ]
        elif "orders" in url:
            response.json.return_value = [
                {
                    "order_number": "ORD-001",
                    "status": "approved",
                    "total_amount": "1200000",
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
            ]
        elif "users" in url:
            response.json.return_value = [
                {"id": uuid4(), "is_active": True, "last_login": datetime.now(timezone.utc).isoformat()},
                {"id": uuid4(), "is_active": False, "last_login": None}
            ]
        else:
            response.json.return_value = []

        return response

    mock_supabase_client.client.get.side_effect = mock_http_get

    metrics = await service.get_hospital_admin_metrics(hospital_id)

    assert isinstance(metrics, HospitalAdminDashboardMetrics)
    assert isinstance(metrics.active_licenses, list)
    assert isinstance(metrics.shopping_cart.item_count, int)
    assert metrics.shopping_cart.item_count >= 0
    assert isinstance(metrics.shopping_cart.estimated_total, float)
    assert isinstance(metrics.recent_orders, list)
    assert isinstance(metrics.user_count.total, int)
    assert isinstance(metrics.user_count.active_this_week, int)
    assert isinstance(metrics.featured_products, list)
    assert isinstance(metrics.notifications, list)

    # Verify cache was used
    assert mock_cache_service.set.await_count >= 1


@pytest.mark.asyncio
async def test_get_hospital_admin_metrics_empty_data(service, mock_supabase_client):
    """Test hospital admin metrics with no data."""

    hospital_id = TEST_HOSPITAL_ID

    async def mock_http_get(url, params=None, headers=None):
        response = MagicMock()
        response.status_code = 200
        response.json.return_value = []
        return response

    mock_supabase_client.client.get.side_effect = mock_http_get

    metrics = await service.get_hospital_admin_metrics(hospital_id)

    assert isinstance(metrics, HospitalAdminDashboardMetrics)
    assert len(metrics.active_licenses) == 0
    assert metrics.shopping_cart.item_count == 0
    assert metrics.shopping_cart.estimated_total == 0.0
    assert len(metrics.recent_orders) == 0
    assert metrics.user_count.total == 0
    assert metrics.user_count.active_this_week == 0


@pytest.mark.asyncio
async def test_get_hospital_admin_metrics_error_handling(service, mock_supabase_client):
    """Test hospital admin metrics handles errors gracefully."""

    hospital_id = TEST_HOSPITAL_ID

    async def mock_http_get(url, params=None, headers=None):
        raise Exception("API Error")

    mock_supabase_client.client.get.side_effect = mock_http_get

    metrics = await service.get_hospital_admin_metrics(hospital_id)

    # Should return valid empty metrics instead of raising
    assert isinstance(metrics, HospitalAdminDashboardMetrics)
    assert metrics.user_count.total == 0
