"""
API Key Authentication Tests
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
from datetime import datetime, timezone, timedelta

from app.main import app
from app.core.config import settings
from app.domain.integration.services import api_key_service
from app.core.database import get_async_session
from tests.conftest import get_test_db

client = TestClient(app)


class TestAPIKeyService:
    """Test APIKeyService functionality."""

    @pytest.mark.asyncio
    async def test_create_api_key(self, db: AsyncSession = get_test_db()):
        """Test creating a new API key."""
        from app.domain.tenants.models import Hospital
        from app.domain.users.models import User

        # Get or create test hospital
        hospitals = await db.execute("SELECT id FROM hospitals LIMIT 1")
        hospital = hospitals.fetchone()
        if not hospital:
            pytest.skip("No hospital in database")

        # Get or create test user
        users = await db.execute("SELECT id FROM users WHERE email = 'admin@hospital.com' LIMIT 1")
        user = users.fetchone()
        if not user:
            pytest.skip("No test user in database")

        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name="Test Integration",
            hospital_id=hospital[0],
            permissions=["licenses:validate", "webhooks:read"],
            created_by=user[0],
            expires_days=30
        )

        assert api_key.id is not None
        assert api_key.key_hash is not None
        assert api_key.key_prefix == plaintext[:8]
        assert api_key.hospital_id == hospital[0]
        assert api_key.permissions == ["licenses:validate", "webhooks:read"]
        assert api_key.is_active is True
        assert api_key.expires_at is not None

        # Plaintext should be returned only on creation
        assert api_key.key_hash != plaintext
        assert len(plaintext) >= 32

    @pytest.mark.asyncio
    async def test_verify_api_key(self, db: AsyncSession = get_test_db()):
        """Test API key verification."""
        from app.domain.tenants.models import Hospital
        from app.domain.users.models import User

        hospitals = await db.execute("SELECT id FROM hospitals LIMIT 1")
        hospital = hospitals.fetchone()
        if not hospital:
            pytest.skip("No hospital in database")

        users = await db.execute("SELECT id FROM users WHERE email = 'admin@hospital.com' LIMIT 1")
        user = users.fetchone()
        if not user:
            pytest.skip("No test user in database")

        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name="Test Verification",
            hospital_id=hospital[0],
            permissions=["sso:read"],
            created_by=user[0]
        )
        await db.commit()

        # Verify correct key
        verified = await api_key_service.verify_key_by_prefix(db, plaintext)
        assert verified is not None
        assert verified.id == api_key.id

        # Verify wrong key
        wrong = await api_key_service.verify_key_by_prefix(db, "wrong-key-12345678")
        assert wrong is None

    @pytest.mark.asyncio
    async def test_revoke_api_key(self, db: AsyncSession = get_test_db()):
        """Test revoking an API key."""
        from app.domain.tenants.models import Hospital
        from app.domain.users.models import User

        hospitals = await db.execute("SELECT id FROM hospitals LIMIT 1")
        hospital = hospitals.fetchone()
        if not hospital:
            pytest.skip("No hospital in database")

        users = await db.execute("SELECT id FROM users WHERE email = 'admin@hospital.com' LIMIT 1")
        user = users.fetchone()
        if not user:
            pytest.skip("No test user in database")

        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name="Test Revoke",
            hospital_id=hospital[0],
            permissions=["webhooks:write"],
            created_by=user[0]
        )
        await db.commit()

        # Verify key is active
        verified = await api_key_service.verify_key_by_prefix(db, plaintext)
        assert verified is not None
        assert verified.is_active is True

        # Revoke
        success = await api_key_service.revoke_key(db, api_key.id)
        assert success is True
        await db.commit()

        # Verify key is no longer valid
        verified = await api_key_service.verify_key_by_prefix(db, plaintext)
        assert verified is None

    @pytest.mark.asyncio
    async def test_rotate_api_key(self, db: AsyncSession = get_test_db()):
        """Test API key rotation."""
        from app.domain.tenants.models import Hospital
        from app.domain.users.models import User

        hospitals = await db.execute("SELECT id FROM hospitals LIMIT 1")
        hospital = hospitals.fetchone()
        if not hospital:
            pytest.skip("No hospital in database")

        users = await db.execute("SELECT id FROM users WHERE email = 'admin@hospital.com' LIMIT 1")
        user = users.fetchone()
        if not user:
            pytest.skip("No test user in database")

        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name="Rotate Test",
            hospital_id=hospital[0],
            permissions=["licenses:validate"],
            created_by=user[0]
        )
        await db.commit()

        # Rotate
        new_key, new_plaintext = await api_key_service.rotate_key(
            db=db,
            api_key_id=api_key.id,
            created_by=user[0]
        )
        await db.commit()

        # Old key should be revoked
        old_verified = await api_key_service.verify_key_by_prefix(db, plaintext)
        assert old_verified is None

        # New key should be valid with same permissions
        new_verified = await api_key_service.verify_key_by_prefix(db, new_plaintext)
        assert new_verified is not None
        assert new_verified.permissions == api_key.permissions
        assert new_verified.hospital_id == hospital[0]


class TestAPIKeyEndpoints:
    """Test API key protected endpoints."""

    @pytest.mark.asyncio
    async def test_license_validation_with_api_key(self, db: AsyncSession = get_test_db()):
        """Test license validation endpoint using API key."""
        from app.domain.tenants.models import Hospital
        from app.domain.users.models import User

        hospitals = await db.execute("SELECT id FROM hospitals LIMIT 1")
        hospital = hospitals.fetchone()
        if not hospital:
            pytest.skip("No hospital in database")

        users = await db.execute("SELECT id FROM users WHERE email = 'admin@hospital.com' LIMIT 1")
        user = users.fetchone()
        if not user:
            pytest.skip("No test user in database")

        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name="License Check",
            hospital_id=hospital[0],
            permissions=["licenses:validate"],
            created_by=user[0]
        )
        await db.commit()

        response = client.post(
            f"{settings.API_V1_STR}/integration/licenses/validate",
            json={"user_id": str(uuid4()), "product_code": "emr"},
            headers={"X-API-Key": plaintext}
        )

        # Should return 200 even if license invalid
        assert response.status_code == 200
        data = response.json()
        assert "valid" in data

    def test_license_validation_without_api_key(self):
        """Test license validation fails without API key."""
        response = client.post(
            f"{settings.API_V1_STR}/integration/licenses/validate",
            json={"user_id": str(uuid4()), "product_code": "emr"}
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_license_validation_wrong_permission(self, db: AsyncSession = get_test_db()):
        """Test license validation fails with wrong permission."""
        from app.domain.tenants.models import Hospital
        from app.domain.users.models import User

        hospitals = await db.execute("SELECT id FROM hospitals LIMIT 1")
        hospital = hospitals.fetchone()
        if not hospital:
            pytest.skip("No hospital in database")

        users = await db.execute("SELECT id FROM users WHERE email = 'admin@hospital.com' LIMIT 1")
        user = users.fetchone()
        if not user:
            pytest.skip("No test user in database")

        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name="No Perms",
            hospital_id=hospital[0],
            permissions=["webhooks:read"],  # NOT licenses:validate
            created_by=user[0]
        )
        await db.commit()

        response = client.post(
            f"{settings.API_V1_STR}/integration/licenses/validate",
            json={"user_id": str(uuid4()), "product_code": "emr"},
            headers={"X-API-Key": plaintext}
        )

        assert response.status_code == 403
        assert "lacks" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_sso_credentials_with_api_key(self, db: AsyncSession = get_test_db()):
        """Test SSO credentials endpoint with API key."""
        from app.domain.tenants.models import Hospital
        from app.domain.users.models import User

        hospitals = await db.execute("SELECT id, code FROM hospitals LIMIT 1")
        hospital = hospitals.fetchone()
        if not hospital:
            pytest.skip("No hospital in database")

        hospital_id = hospital[0]
        hospital_code = hospital[1]

        users = await db.execute("SELECT id FROM users WHERE email = 'admin@hospital.com' LIMIT 1")
        user = users.fetchone()
        if not user:
            pytest.skip("No test user in database")

        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name="SSO Access",
            hospital_id=hospital_id,
            permissions=["sso:read"],
            created_by=user[0]
        )
        await db.commit()

        response = client.get(
            f"{settings.API_V1_STR}/sso/credentials",
            params={"hospital_id": str(hospital_id)},
            headers={"X-API-Key": plaintext}
        )

        assert response.status_code == 200
        # Should return array of user credentials
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_webhook_events_access(self, db: AsyncSession = get_test_db()):
        """Test webhook events list with API key."""
        from app.domain.tenants.models import Hospital
        from app.domain.users.models import User

        hospitals = await db.execute("SELECT id FROM hospitals LIMIT 1")
        hospital = hospitals.fetchone()
        if not hospital:
            pytest.skip("No hospital in database")

        users = await db.execute("SELECT id FROM users WHERE email = 'admin@hospital.com' LIMIT 1")
        user = users.fetchone()
        if not user:
            pytest.skip("No test user in database")

        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name="Webhook Monitor",
            hospital_id=hospital[0],
            permissions=["webhooks:read"],
            created_by=user[0]
        )
        await db.commit()

        response = client.get(
            f"{settings.API_V1_STR}/integration/webhooks/events",
            headers={"X-API-Key": plaintext}
        )

        assert response.status_code == 200
        assert "events" in response.json()


class TestTenantRateLimiting:
    """Test per-tenant rate limiting isolation."""

    @pytest.mark.asyncio
    async def test_tenant_isolation_in_rate_limits(self):
        """Verify that rate limits are isolated between tenants."""
        pytest.skip("Requires multiple hospitals - run manually")
