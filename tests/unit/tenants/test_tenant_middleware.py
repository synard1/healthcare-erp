"""
Tests for TenantIsolationMiddleware.

Tests that the middleware correctly:
- Sets tenant context from authenticated user's hospital_id
- Raises 403 when tenant is missing on protected endpoints
- Skips middleware for public/auth endpoints
- Handles superadmin users properly
"""
import pytest
from unittest.mock import MagicMock, patch
from fastapi import Request, HTTPException
from starlette.testclient import TestClient
from app.core.middleware.tenant_isolation import TenantIsolationMiddleware
from app.core.tenant import TenantContext, get_current_tenant
from app.domain.users.models import User


@pytest.fixture
def mock_app():
    """Create a mock ASGI app."""
    async def app(scope, receive, send):
        pass
    return app


@pytest.fixture
def middleware(mock_app):
    """Create middleware instance."""
    return TenantIsolationMiddleware(mock_app)


@pytest.fixture
def request_factory():
    """Factory to create Request objects."""
    def _create(path: str = "/api/v1/protected", user=None):
        request = Request({
            "type": "http",
            "method": "GET",
            "path": path,
            "headers": [],
            "query_string": b"",
        })
        request.state.user = user
        return request
    return _create


def test_middleware_sets_tenant_context(middleware, request_factory):
    """
    Verify that middleware sets TenantContext from user's hospital_id.
    """
    # Mock user with hospital_id
    mock_user = MagicMock()
    mock_user.hospital_id = "123e4567-e89b-12d3-a456-426614174000"

    request = request_factory(path="/api/v1/protected", user=mock_user)
    request.state.user = mock_user

    # Create a simple call_next that returns a response
    async def call_next(req):
        # Inside the endpoint, TenantContext should be set
        current_tenant = TenantContext.get_optional()
        assert current_tenant is not None
        assert current_tenant == str(mock_user.hospital_id)
        response = MagicMock()
        return response

    # Run the middleware
    import asyncio
    asyncio.run(middleware.dispatch(request, call_next))


def test_middleware_requires_tenant(middleware, request_factory):
    """
    Verify that middleware raises 403 when user has no hospital_id on protected endpoint.
    """
    # Mock user without hospital_id (non-superadmin)
    mock_user = MagicMock()
    mock_user.hospital_id = None
    mock_user.roles = []  # Not superadmin

    request = request_factory(path="/api/v1/protected", user=mock_user)
    request.state.user = mock_user

    async def call_next(req):
        # Should not reach here
        raise AssertionError("Should have been blocked")

    # Run the middleware and expect HTTPException 403
    import asyncio
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(middleware.dispatch(request, call_next))

    assert exc_info.value.status_code == 403
    assert "Tenant isolation required" in exc_info.value.detail


def test_middleware_skips_auth_endpoints(middleware, request_factory):
    """
    Verify that middleware skips tenant checks for auth/login endpoint.
    """
    mock_user = MagicMock()
    mock_user.hospital_id = None

    # Request to login endpoint
    request = request_factory(path="/api/v1/auth/login", user=mock_user)
    request.state.user = mock_user

    # call_next should succeed without setting tenant context
    async def call_next(req):
        # Tenant context should NOT be set for login
        assert TenantContext.get_optional() is None
        response = MagicMock()
        return response

    import asyncio
    asyncio.run(middleware.dispatch(request, call_next))


def test_middleware_allows_superadmin_without_hospital(middleware, request_factory):
    """
    Verify that superadmin users can access protected endpoints without hospital_id.
    """
    mock_user = MagicMock()
    mock_user.hospital_id = None
    mock_user.email = "superadmin@example.com"
    # Mock roles with a superadmin role
    superadmin_role = MagicMock()
    superadmin_role.name = "superadmin"
    mock_user.roles = [superadmin_role]

    request = request_factory(path="/api/v1/hospitals/", user=mock_user)
    request.state.user = mock_user

    async def call_next(req):
        # Should succeed, tenant context may or may not be set
        response = MagicMock()
        return response

    import asyncio
    asyncio.run(middleware.dispatch(request, call_next))


def test_middleware_clears_context_after_request(middleware, request_factory):
    """
    Verify that tenant context is cleared after request completes.
    """
    mock_user = MagicMock()
    mock_user.hospital_id = "123e4567-e89b-12d3-a456-426614174000"

    request = request_factory(path="/api/v1/protected", user=mock_user)
    request.state.user = mock_user

    call_count = 0

    async def call_next(req):
        nonlocal call_count
        call_count += 1
        # On first call, context should be set
        if call_count == 1:
            assert TenantContext.get_optional() is not None
        response = MagicMock()
        return response

    import asyncio
    asyncio.run(middleware.dispatch(request, call_next))

    # After dispatch, context should be cleared
    assert TenantContext.get_optional() is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
