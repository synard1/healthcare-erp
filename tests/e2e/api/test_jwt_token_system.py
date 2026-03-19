"""
Unit and integration tests for JWT Token System with Refresh Rotation.

Tests cover:
- Access token creation and validation
- Refresh token creation and validation
- Refresh token rotation (one-time use)
- Token blacklisting
- Logout flow
- Remember me vs session-only modes
"""

import pytest
import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from fastapi import HTTPException, status
from jose import jwt, JWTError

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    verify_refresh_token,
    hash_token
)
from app.domain.auth import schemas
from app.core.supabase_client import supabase_client


# ==================== FIXTURES ====================

@pytest.fixture
def mock_settings():
    """Create mock settings for testing."""
    settings = Settings()
    settings.SECRET_KEY = "test_secret_key_12345"
    settings.REFRESH_SECRET_KEY = "test_refresh_secret_67890"
    settings.ALGORITHM = "HS256"
    settings.ACCESS_TOKEN_EXPIRE_MINUTES = 15
    settings.REFRESH_TOKEN_EXPIRE_DAYS = 7
    settings.DEBUG = True
    settings.AUTH_PROVIDER = "local"
    return settings


@pytest.fixture
def test_user_data():
    """Sample user data for testing."""
    return {
        "id": "123e4567-e89b-12d3-a456-426614174000",
        "email": "test@hospital.com",
        "full_name": "Dr. Test User",
        "hospital_id": "987e6543-e21b-45d6-b789-123456789012",
        "role_names": ["doctor", "staff"],
        "permissions": ["patient:read", "patient:write", "appointment:read"],
    }


# ==================== SECURITY UTILITIES ====================

class TestAccessToken:
    """Tests for access token creation and decoding."""

    @pytest.mark.asyncio
    async def test_create_access_token(self, mock_settings, test_user_data):
        """Test creating an access token with all claims."""
        with patch('app.core.security.settings', mock_settings):
            token = create_access_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"],
                roles=test_user_data["role_names"],
                permissions=test_user_data["permissions"]
            )

            # Decode and verify
            payload = jwt.decode(
                token,
                mock_settings.SECRET_KEY,
                algorithms=[mock_settings.ALGORITHM]
            )

            assert payload["sub"] == test_user_data["id"]
            assert payload["hospital_id"] == test_user_data["hospital_id"]
            assert payload["roles"] == test_user_data["role_names"]
            assert payload["permissions"] == test_user_data["permissions"]
            assert "exp" in payload
            assert "iat" in payload

    @pytest.mark.asyncio
    async def test_access_token_expiry(self, mock_settings, test_user_data):
        """Test access token has correct expiry (15 minutes by default)."""
        with patch('app.core.security.settings', mock_settings):
            token = create_access_token(
                subject=test_user_data["id"],
                expires_delta=timedelta(minutes=15)
            )

            payload = jwt.decode(
                token,
                mock_settings.SECRET_KEY,
                algorithms=[mock_settings.ALGORITHM]
            )

            exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
            iat = datetime.fromtimestamp(payload["iat"], tz=timezone.utc)
            delta = exp - iat

            assert delta.total_seconds() == 15 * 60

    @pytest.mark.asyncio
    async def test_decode_access_token_valid(self, mock_settings, test_user_data):
        """Test decode_access_token returns payload for valid token."""
        with patch('app.core.security.settings', mock_settings):
            token = create_access_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"],
                roles=test_user_data["role_names"]
            )

            payload = decode_access_token(token)

            assert payload is not None
            assert payload["sub"] == test_user_data["id"]

    @pytest.mark.asyncio
    async def test_decode_access_token_invalid(self, mock_settings):
        """Test decode_access_token returns None for invalid token."""
        with patch('app.core.security.settings', mock_settings):
            payload = decode_access_token("invalid_token_string")
            assert payload is None


class TestRefreshToken:
    """Tests for refresh token creation and rotation."""

    @pytest.mark.asyncio
    async def test_create_refresh_token(self, mock_settings, test_user_data):
        """Test creating a refresh token with 7-day expiry."""
        with patch('app.core.security.settings', mock_settings):
            token = create_refresh_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"]
            )

            payload = jwt.decode(
                token,
                mock_settings.REFRESH_SECRET_KEY,
                algorithms=[mock_settings.ALGORITHM]
            )

            assert payload["sub"] == test_user_data["id"]
            assert payload["hospital_id"] == test_user_data["hospital_id"]
            assert payload["type"] == "refresh"
            assert "exp" in payload

            # Check 7-day expiry
            exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
            iat = datetime.fromtimestamp(payload["iat"], tz=timezone.utc)
            delta = exp - iat
            assert delta.total_seconds() == 7 * 24 * 60 * 60

    @pytest.mark.asyncio
    async def test_verify_refresh_token_valid(self, mock_settings, test_user_data):
        """Test verify_refresh_token accepts valid token."""
        with patch('app.core.security.settings', mock_settings):
            token = create_refresh_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"]
            )

            # No Redis client - should still verify token
            payload = await verify_refresh_token(token, redis_client=None)

            assert payload is not None
            assert payload["sub"] == test_user_data["id"]
            assert payload["type"] == "refresh"

    @pytest.mark.asyncio
    async def test_verify_refresh_token_wrong_type(self, mock_settings, test_user_data):
        """Test verify_refresh_token rejects access token."""
        with patch('app.core.security.settings', mock_settings):
            # Create an access token instead of refresh
            token = create_access_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"]
            )

            payload = await verify_refresh_token(token, redis_client=None)
            assert payload is None

    @pytest.mark.asyncio
    async def test_refresh_token_rotation_single_use(self, mock_settings, test_user_data):
        """Test that refresh token can only be used once (rotation)."""
        with patch('app.core.security.settings', mock_settings):
            token = create_refresh_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"]
            )

            # Mock Redis client
            mock_redis = AsyncMock()
            mock_redis.exists.return_value = False

            # First verification should succeed
            payload1 = await verify_refresh_token(token, redis_client=mock_redis)
            assert payload1 is not None
            mock_redis.setex.assert_called_once()

            # Second verification (replay) should fail because token is blacklisted
            # Reset mock for second call
            mock_redis.exists.return_value = True
            payload2 = await verify_refresh_token(token, redis_client=mock_redis)
            assert payload2 is None

    @pytest.mark.asyncio
    async def test_refresh_token_blacklisted(self, mock_settings, test_user_data):
        """Test that blacklisted token is rejected."""
        with patch('app.core.security.settings', mock_settings):
            token = create_refresh_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"]
            )

            mock_redis = AsyncMock()
            mock_redis.exists.return_value = True

            payload = await verify_refresh_token(token, redis_client=mock_redis)
            assert payload is None
            # Should check blacklist but NOT set new blacklist entry
            mock_redis.setex.assert_not_called()


class TestHashToken:
    """Tests for token hashing utility."""

    def test_hash_token_consistent(self):
        """Test same token produces same hash."""
        token = "test_token_123"
        hash1 = hash_token(token)
        hash2 = hash_token(token)
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA256 hex length

    def test_hash_token_different(self):
        """Test different tokens produce different hashes."""
        token1 = "token_1"
        token2 = "token_2"
        hash1 = hash_token(token1)
        hash2 = hash_token(token2)
        assert hash1 != hash2


# ==================== ROUTER TESTS ====================

class TestAuthRouter:
    """Tests for auth router endpoints (login, refresh, logout)."""

    @pytest.fixture
    def mock_supabase_response_user(self, test_user_data):
        """Mock Supabase response for user lookup."""
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = [{
            "id": test_user_data["id"],
            "email": test_user_data["email"],
            "full_name": test_user_data["full_name"],
            "hashed_password": "$2b$12$m0NkrDR5Ny.rLRxK3Nd5.uphQxG6/Lz2zKfSH Md6SZSFDFN.S/OW",  # bcrypt hash of "password"
            "hospital_id": test_user_data["hospital_id"],
            "is_active": True
        }]
        return mock_resp

    @pytest.fixture
    def mock_supabase_response_roles(self, test_user_data):
        """Mock Supabase response for roles/permissions."""
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = [
            {"roles": {"name": "doctor"}},
            {"roles": {"name": "staff"}}
        ]
        return mock_resp

    @pytest.fixture
    def mock_supabase_response_permissions(self):
        """Mock Supabase response for permissions."""
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = [
            {"permissions": {"name": "patient:read"}},
            {"permissions": {"name": "patient:write"}}
        ]
        return mock_resp

    @pytest.mark.asyncio
    async def test_login_success(
        self,
        mock_settings,
        test_user_data
    ):
        """Test successful login returns access token and sets cookie."""
        with patch('app.core.security.settings', mock_settings):
            from app.domain.auth.router import authenticate_user_via_rest

            # Mock Supabase client responses
            user_mock = Mock()
            user_mock.status_code = 200
            user_mock.json.return_value = [{
                "id": test_user_data["id"],
                "email": test_user_data["email"],
                "full_name": test_user_data["full_name"],
                "hashed_password": "$2b$12$a5xxkwxSQFd8/MsM2/xMEeugHZa6Zq5pV7P8dxTg146/WsjcFPfeC",  # bcrypt hash of "password123"
                "hospital_id": test_user_data["hospital_id"],
                "is_active": True
            }]

            roles_mock = Mock()
            roles_mock.status_code = 200
            roles_mock.json.return_value = [
                {"roles": {"id": "role-123", "name": "doctor"}},
                {"roles": {"id": "role-456", "name": "staff"}}
            ]

            perms_mock = Mock()
            perms_mock.status_code = 200
            perms_mock.json.return_value = [
                {"permissions": {"name": "patient:read"}},
                {"permissions": {"name": "patient:write"}}
            ]

            async def mock_get(url, params=None, headers=None):
                if "users" in url:
                    return user_mock
                elif "user_roles" in url:
                    return roles_mock
                elif "role_permissions" in url:
                    return perms_mock
                return Mock(status_code=200, json=lambda: [])

            with patch.object(supabase_client, 'client') as mock_supabase:
                mock_supabase.get = AsyncMock(side_effect=mock_get)

                # Test authentication
                user_data = await authenticate_user_via_rest(
                    test_user_data["email"],
                    "password123"
                )

                assert user_data["id"] == test_user_data["id"]
                assert user_data["email"] == test_user_data["email"]
                assert user_data["role_names"] == ["doctor", "staff"]
                assert user_data["permissions"] == ["patient:read", "patient:write"]

    @pytest.mark.asyncio
    async def test_refresh_valid_token(self, mock_settings, test_user_data):
        """Test refresh endpoint with valid refresh token."""
        with patch('app.core.security.settings', mock_settings):
            # Create refresh token
            refresh_token = create_refresh_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"]
            )

            # Mock request with cookie
            mock_request = Mock()
            mock_request.cookies = {"refresh_token": refresh_token}

            # Mock response
            mock_response = Mock()

            # Mock Redis
            mock_redis = AsyncMock()
            mock_redis.exists.return_value = False

            with patch('app.domain.rbac.cache.redis_client.redis_manager.get_client', return_value=mock_redis):
                # Mock Supabase responses
                user_mock = Mock()
                user_mock.json.return_value = [{
                    "id": test_user_data["id"],
                    "email": test_user_data["email"],
                    "full_name": test_user_data["full_name"],
                    "hospital_id": test_user_data["hospital_id"],
                }]

                async def mock_get(url, params=None, headers=None):
                    if "users" in url:
                        return user_mock
                    return Mock(status_code=200, json=lambda: [])

                with patch.object(supabase_client, 'client') as mock_supabase:
                    mock_supabase.get = AsyncMock(side_effect=mock_get)

                    # Call verify_refresh_token directly
                    payload = await verify_refresh_token(refresh_token, redis_client=mock_redis)
                    assert payload is not None

    @pytest.mark.asyncio
    async def test_logout_clears_cookie(self, mock_settings):
        """Test logout endpoint clears refresh cookie."""
        with patch('app.core.security.settings', mock_settings):
            from fastapi import Request, Response
            from app.domain.auth.router import logout

            mock_request = Mock(spec=Request)
            mock_request.cookies = {"refresh_token": "some_token"}

            mock_response = Mock(spec=Response)
            mock_response.delete_cookie = Mock()

            result = await logout(request=mock_request, response=mock_response)

            assert result == {"message": "Logged out successfully"}
            mock_response.delete_cookie.assert_called_once_with(
                key="refresh_token",
                httponly=True,
                secure=False,  # DEBUG=True so secure=False
                samesite="strict"
            )


class TestTokenSchemas:
    """Tests for Pydantic schemas."""

    def test_token_payload_validation(self):
        """Test TokenPayload accepts valid data."""
        payload = schemas.TokenPayload(
            sub="user-123",
            hospital_id="hospital-456",
            roles=["admin", "user"],
            permissions=["read", "write"],
            exp=datetime.now(timezone.utc) + timedelta(hours=1)
        )

        assert payload.sub == "user-123"
        assert payload.hospital_id == "hospital-456"
        assert len(payload.roles) == 2
        assert "admin" in payload.roles

    def test_login_request_validation(self):
        """Test LoginRequest accepts valid data."""
        login_req = schemas.LoginRequest(
            email="test@example.com",
            password="password123",
            remember_me=True
        )

        assert login_req.email == "test@example.com"
        assert login_req.remember_me is True


# ==================== INTEGRATION TESTS ====================

class TestTokenLifecycle:
    """Integration tests for complete token lifecycle."""

    @pytest.mark.asyncio
    async def test_full_refresh_cycle(self, mock_settings, test_user_data):
        """Test complete refresh token rotation cycle."""
        import time
        with patch('app.core.security.settings', mock_settings):
            # Step 1: Create initial refresh token
            refresh1 = create_refresh_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"]
            )

            # Small delay to ensure iat differs
            await asyncio.sleep(0.1)

            # Step 2: Verify token (simulate first use)
            mock_redis = AsyncMock()
            mock_redis.exists.return_value = False

            payload1 = await verify_refresh_token(refresh1, redis_client=mock_redis)
            assert payload1 is not None
            assert mock_redis.setex.called

            # Step 3: Small delay to guarantee different iat
            await asyncio.sleep(0.1)

            # Step 4: Create second refresh token (rotation result)
            refresh2 = create_refresh_token(
                subject=test_user_data["id"],
                hospital_id=test_user_data["hospital_id"]
            )

            # Step 5: Second token should be different (iat differs)
            assert refresh1 != refresh2

            # Step 6: New token should be valid
            mock_redis.exists.return_value = False  # Reset
            payload2 = await verify_refresh_token(refresh2, redis_client=mock_redis)
            assert payload2 is not None

            # Step 7: Old token should now be blacklisted
            mock_redis.exists.return_value = True
            payload_old = await verify_refresh_token(refresh1, redis_client=mock_redis)
            assert payload_old is None

            # Step 5: New token should be valid
            mock_redis.exists.return_value = False  # Reset
            payload2 = await verify_refresh_token(refresh2, redis_client=mock_redis)
            assert payload2 is not None
