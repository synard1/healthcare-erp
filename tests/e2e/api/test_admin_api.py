"""
API integration tests for admin dashboard metrics endpoints.

Tests:
- GET /api/v1/admin/dashboard/metrics endpoint existence and protection
- GET /api/v1/admin/hospital-admin/dashboard/metrics endpoint existence and protection
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from uuid import uuid4


# ==================== FIXTURES ====================

@pytest.fixture
def app() -> FastAPI:
    """Create FastAPI app instance."""
    from app.main import app as fastapi_app
    return fastapi_app


@pytest.fixture
def client(app) -> TestClient:
    """Create test client."""
    return TestClient(app)


# ==================== ENDPOINT EXISTENCE & AUTH ====================

def test_admin_dashboard_metrics_endpoint_exists(client):
    """Test that superadmin metrics endpoint exists without auth (should return 401)."""
    response = client.get("/api/v1/admin/dashboard/metrics")
    assert response.status_code == 401


def test_hospital_admin_dashboard_metrics_endpoint_exists(client):
    """Test that hospital admin metrics endpoint exists without auth (should return 401)."""
    response = client.get("/api/v1/admin/hospital-admin/dashboard/metrics")
    assert response.status_code == 401


def test_admin_endpoints_with_invalid_token(client):
    """Test that endpoints reject invalid tokens."""
    response = client.get(
        "/api/v1/admin/dashboard/metrics",
        headers={"Authorization": "Bearer invalid_token_12345"}
    )
    assert response.status_code in [401, 403]  # Either invalid or forbidden

    response = client.get(
        "/api/v1/admin/hospital-admin/dashboard/metrics",
        headers={"Authorization": "Bearer invalid_token_12345"}
    )
    assert response.status_code in [401, 403]
