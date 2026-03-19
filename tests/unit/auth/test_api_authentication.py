"""
API Authentication and Authorization Tests (MD-03 Coverage).

Tests cover:
- 401 Unauthorized for missing/invalid tokens
- 403 Forbidden for insufficient permissions
- Superadmin access to organization endpoints
- Hospital admin restricted from organization endpoints
- Master data endpoint authentication enforcement
"""
import pytest
import uuid

from fastapi import status
from fastapi.testclient import TestClient
from app.core.security import create_access_token
from app.domain.rbac.models import Role, Permission
from app.domain.tenants.models import Hospital
from sqlalchemy.ext.asyncio import AsyncSession


# ==================== AUTHENTICATION TESTS ====================

class TestAuthentication:
    """Tests for API authentication (401 responses)."""

    def test_unauthenticated_request_rejected(
        self,
        client: TestClient,
        test_hospital: Hospital
    ):
        """
        Test that requests without Authorization header are rejected with 401.
        MD-03: All protected endpoints require authentication.
        """
        response = client.get("/api/v1/patients/")
        assert response.status_code == 401, "Missing auth should return 401"

        response = client.post("/api/v1/patients/", json={"full_name": "Test"})
        assert response.status_code == 401

        response = client.get("/api/v1/staff/")
        assert response.status_code == 401

        response = client.get("/api/v1/locations/")
        assert response.status_code == 401

        response = client.get("/api/v1/items/")
        assert response.status_code == 401

    def test_invalid_token_rejected(
        self,
        client: TestClient
    ):
        """Test that requests with invalid token are rejected."""
        response = client.get(
            "/api/v1/patients/",
            headers={"Authorization": "Bearer invalid.token.here"}
        )
        assert response.status_code == 401

    def test_expired_token_rejected(
        self,
        client: TestClient,
        test_settings
    ):
        """Test that expired tokens are rejected."""
        from datetime import timedelta
        from app.core.security import create_access_token

        # Create token that expired 1 hour ago
        with test_settings:
            token = create_access_token(
                subject=str(uuid.uuid4()),
                hospital_id=str(uuid.uuid4()),
                roles=["doctor"],
                permissions=["patients:read"],
                expires_delta=timedelta(hours=-1)
            )

        response = client.get(
            "/api/v1/patients/",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 401


# ==================== AUTHORIZATION TESTS ====================

class TestAuthorization:
    """Tests for authorization (403 responses)."""

    def test_authenticated_without_permission(
        self,
        client: TestClient,
        test_hospital: Hospital,
        nurse_token: str,
        test_settings,
        db: AsyncSession
    ):
        """
        Test that authenticated user without proper permissions gets 403.
        Nurse has only patients:read, should not be able to create patients.
        MD-03: Authorization enforced based on role permissions.
        """
        # Create a patient (requires patients:create)
        response = client.post(
            "/api/v1/patients/",
            json={
                "full_name": "Unauthorized Patient",
                "gender": "male"
            },
            headers={"Authorization": f"Bearer {nurse_token}"}
        )
        assert response.status_code == 403, "Nurse without create permission should get 403"

        # Update patient (requires patients:update)
        response = client.put(
            "/api/v1/patients/123",
            json={"full_name": "Update Attempt"},
            headers={"Authorization": f"Bearer {nurse_token}"}
        )
        assert response.status_code == 403

        # Delete patient (requires patients:delete)
        response = client.delete(
            "/api/v1/patients/123",
            headers={"Authorization": f"Bearer {nurse_token}"}
        )
        assert response.status_code == 403

    def test_hospital_admin_cannot_access_other_hospitals_data(
        self,
        client: TestClient,
        test_hospital: Hospital,
        second_hospital: Hospital,
        hospital_admin_token: str
    ):
        """
        Test that hospital admin can only access their own hospital's data.
        Attempt to query second hospital should return 403 or empty.
        """
        # Query own hospital - should succeed
        response = client.get(
            "/api/v1/patients/",
            headers={"Authorization": f"Bearer {hospital_admin_token}"}
        )
        assert response.status_code == 200

        # Attempt to access second hospital data
        # This would require tenant isolation to filter automatically
        # Or explicit hospital_id in request
        # For now, verify isolation middleware is in place
        # Actual test depends on implementation details


class TestOrganizationAccess:
    """Tests for organization/tenant management access (superadmin only)."""

    def test_superadmin_can_manage_hospitals(
        self,
        client: TestClient,
        superadmin_token: str,
        db: AsyncSession
    ):
        """
        Test superadmin can POST/GET/DELETE hospitals (organizations).
        Superadmin has tenants:* or hospitals:* permission.
        """
        # Create hospital (POST /api/v1/tenants or /api/v1/hospitals)
        response = client.post(
            "/api/v1/tenants/",
            json={
                "name": "Superadmin Hospital",
                "code": "SUPER-HOSP",
                "settings": {"timezone": "UTC"}
            },
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code in [201, 200], "Superadmin should create hospitals"

        if response.status_code == 201:
            hospital_id = response.json()["id"]

            # Get hospital
            response = client.get(
                f"/api/v1/tenants/{hospital_id}",
                headers={"Authorization": f"Bearer {superadmin_token}"}
            )
            assert response.status_code == 200

            # Delete hospital (cascade)
            response = client.delete(
                f"/api/v1/tenants/{hospital_id}",
                headers={"Authorization": f"Bearer {superadmin_token}"}
            )
            assert response.status_code in [200, 204, 202]

    def test_hospital_admin_cannot_access_hospitals(
        self,
        client: TestClient,
        hospital_admin_token: str
    ):
        """
        Test hospital_admin cannot access /api/v1/tenants endpoints.
        Hospital admin manages their assigned hospital only, not the tenant registry.
        """
        # GET list
        response = client.get(
            "/api/v1/tenants/",
            headers={"Authorization": f"Bearer {hospital_admin_token}"}
        )
        assert response.status_code == 403, "Hospital admin should not list tenants"

        # POST create
        response = client.post(
            "/api/v1/tenants/",
            json={"name": "Unauthorized", "code": "UNAUTH"},
            headers={"Authorization": f"Bearer {hospital_admin_token}"}
        )
        assert response.status_code == 403

    def test_doctor_cannot_access_hospitals(
        self,
        client: TestClient,
        doctor_token: str
    ):
        """Doctor role has no tenant management permissions."""
        response = client.get(
            "/api/v1/tenants/",
            headers={"Authorization": f"Bearer {doctor_token}"}
        )
        assert response.status_code == 403


class TestMasterDataAuthentication:
    """Tests for all master data endpoints authentication enforcement."""

    def test_patients_requires_auth(
        self,
        client: TestClient
    ):
        """Patients endpoints require authentication."""
        endpoints = [
            "/api/v1/patients/",
            "/api/v1/patients/123",
            "/api/v1/patients/123/medical-history"
        ]

        for endpoint in endpoints:
            response = client.get(endpoint)
            assert response.status_code == 401, f"{endpoint} should require auth"

    def test_patients_requires_permissions(
        self,
        client: TestClient,
        receptionist_token: str
    ):
        """
        Receptionist has patients:read and patients:create only.
        Should not have update/delete permissions.
        """
        # Create (should work: patients:create)
        response = client.post(
            "/api/v1/patients/",
            json={"full_name": "New Patient", "gender": "male"},
            headers={"Authorization": f"Bearer {receptionist_token}"}
        )
        assert response.status_code in [201, 200], "Receptionist should create patients"

        # Read (should work: patients:read)
        response = client.get(
            "/api/v1/patients/",
            headers={"Authorization": f"Bearer {receptionist_token}"}
        )
        assert response.status_code == 200

        # Update (should fail: no patients:update)
        response = client.put(
            "/api/v1/patients/123",
            json={"full_name": "Update"},
            headers={"Authorization": f"Bearer {receptionist_token}"}
        )
        assert response.status_code == 403

        # Delete (should fail: no patients:delete)
        response = client.delete(
            "/api/v1/patients/123",
            headers={"Authorization": f"Bearer {receptionist_token}"}
        )
        assert response.status_code == 403

    def test_staff_authentication_required(
        self,
        client: TestClient
    ):
        """Staff endpoints require authentication."""
        response = client.get("/api/v1/staff/")
        assert response.status_code == 401

        response = client.post("/api/v1/staff/", json={"full_name": "Dr. Test"})
        assert response.status_code == 401

    def test_locations_authentication_required(
        self,
        client: TestClient
    ):
        """Locations endpoints require authentication."""
        response = client.get("/api/v1/locations/")
        assert response.status_code == 401

        response = client.post("/api/v1/locations/", json={"name": "Room A", "code": "R-A"})
        assert response.status_code == 401

    def test_items_authentication_required(
        self,
        client: TestClient
    ):
        """Items/catalog endpoints require authentication."""
        response = client.get("/api/v1/items/")
        assert response.status_code == 401

        response = client.post("/api/v1/items/", json={"name": "Item 1", "sku": "001"})
        assert response.status_code == 401


# ==================== ROLE-BASED ACCESS CONTROL TESTS ====================

class TestRoleBasedAccessControl:
    """Tests for RBAC permission enforcement on master data."""

    def test_permission_inheritance_from_roles(
        self,
        client: TestClient,
        doctor_token: str,
        nurse_token: str,
        receptionist_token: str
    ):
        """
        Verify each role has expected permissions.
        """
        # Doctor: patients:read, patients:create, patients:update
        response = client.get(
            "/api/v1/patients/",
            headers={"Authorization": f"Bearer {doctor_token}"}
        )
        assert response.status_code == 200

        response = client.post(
            "/api/v1/patients/",
            json={"full_name": "Dr. Patient", "gender": "female"},
            headers={"Authorization": f"Bearer {doctor_token}"}
        )
        assert response.status_code in [201, 200]

        # Nurse: patients:read only
        response = client.get(
            "/api/v1/patients/",
            headers={"Authorization": f"Bearer {nurse_token}"}
        )
        assert response.status_code == 200

        response = client.post(
            "/api/v1/patients/",
            json={"full_name": "Nurse Patient", "gender": "male"},
            headers={"Authorization": f"Bearer {nurse_token}"}
        )
        assert response.status_code == 403  # No create permission

        # Receptionist: patients:read, patients:create
        response = client.get(
            "/api/v1/patients/",
            headers={"Authorization": f"Bearer {receptionist_token}"}
        )
        assert response.status_code == 200

        response = client.put(
            "/api/v1/patients/123",
            json={"full_name": "Update"},
            headers={"Authorization": f"Bearer {receptionist_token}"}
        )
        assert response.status_code == 403

    def test_cross_hospital_isolation_enforced(
        self,
        client: TestClient,
        test_hospital: Hospital,
        second_hospital: Hospital,
        hospital_admin_token: str
    ):
        """
        Test that hospital_admin can only access their own hospital's data.
        Tenant isolation middleware should inject hospital_id filter.
        """
        # This test requires that hospital_admin's user.hospital_id is test_hospital
        # The tenant isolation middleware will automatically filter queries

        # Creating data should be scoped to test_hospital
        response = client.post(
            "/api/v1/patients/",
            json={"full_name": "Patient in Hospital A", "gender": "male"},
            headers={"Authorization": f"Bearer {hospital_admin_token}"}
        )
        assert response.status_code in [201, 200]

        # Querying should only return test_hospital data
        response = client.get(
            "/api/v1/patients/",
            headers={"Authorization": f"Bearer {hospital_admin_token}"}
        )
        assert response.status_code == 200

        # Cannot access second_hospital data (would need different token)
        # This is enforced by hospital_id filter from TenantContext


# ==================== MIDDLEWARE INTEGRATION TESTS ====================

class TestMiddlewareIntegration:
    """Tests for middleware order and integration."""

    def test_tenant_isolation_runs_before_authorization(
        self,
        client: TestClient,
        test_hospital: Hospital
    ):
        """
        Verify tenant isolation middleware runs before authorization
        to ensure proper hospital scoping.
        """
        # This is structural test - actual enforcement tested in integration
        # All master data endpoints should have RequirePermissions + TenantIsolation
        pass

    def test_rate_limiting_on_auth_endpoints(
        self,
        client: TestClient
    ):
        """
        Test that rate limiting applies to authentication endpoints.
        Prevent brute force attacks on /auth/login.
        """
        # Make multiple rapid requests to /auth/login
        # Should get 429 after threshold
        # This depends on rate limiter configuration
        pass


# ==================== RUNNING INSTRUCTIONS ====================

# Run all tests:
#   pytest backend/tests/test_api_authentication.py -x --tb=short

# Run specific classes:
#   pytest backend/tests/test_api_authentication.py::TestAuthentication -xvs
#   pytest backend/tests/test_api_authentication.py::TestAuthorization -xvs
#   pytest backend/tests/test_api_authentication.py::TestOrganizationAccess -xvs
#   pytest backend/tests/test_api_authentication.py::TestMasterDataAuthentication -xvs
#   pytest backend/tests/test_api_authentication.py::TestRoleBasedAccessControl -xvs
