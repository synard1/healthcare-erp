from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, Dict, Any
from jose import jwt

# from app.database import database  # Comment out untuk sementara
from app.database.router import get_database_session
import os
from datetime import datetime, timedelta

security = HTTPBearer()

# JWT Configuration for Local Auth Mode
# NOTE: This module is for backward compatibility. Production uses Supabase auth.
# If using local auth (AUTH_PROVIDER=local), set JWT_SECRET env var with a strong value.
# Generate: openssl rand -hex 32
_JWT_SECRET = os.getenv("JWT_SECRET", "")


def get_jwt_secret() -> str:
    """Get JWT secret, raising error if not configured."""
    if not _JWT_SECRET:
        raise ValueError(
            "JWT_SECRET environment variable is required for local auth mode. "
            "For production, use Supabase auth (AUTH_PROVIDER=supabase)."
        )
    return _JWT_SECRET


JWT_ALGORITHM = "HS256"
JWT_EXPIRATION = timedelta(hours=24)


class User:
    """Extended user model for SSO with client context"""

    def __init__(
        self,
        id: str,
        email: str,
        hospital_id: str,
        client_config: Optional[Dict[str, Any]] = None,
    ):
        self.id = id
        self.email = email
        self.hospital_id = hospital_id
        self.client_config = client_config or {}

    @property
    def client_id(self) -> Optional[str]:
        return self.client_config.get("client_id")

    @property
    def client_code(self) -> Optional[str]:
        return self.client_config.get("client_code")

    @property
    def database_url(self) -> Optional[str]:
        return self.client_config.get("database_url")

    @property
    def permissions(self) -> list:
        return self.client_config.get("permissions", [])


async def get_db():
    """Database dependency untuk backward compatibility"""
    # TODO: Implement proper database connection
    return None


async def get_client_database():
    """
    Database dependency dengan client context routing
    Mengembalikan session ke database yang sesuai berdasarkan client config
    """
    # TODO: Implement proper database routing
    # Untuk sementara return None
    return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> User:
    """Get current user from JWT token with SSO client context"""
    try:
        token = credentials.credentials

        # Decode JWT token
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])

        # Extract user info dari payload
        user_id = payload.get("sub")
        email = payload.get("email")
        hospital_id = payload.get("hospital_id")
        client_config = payload.get("client_config", {})

        # Validasi required fields
        if not user_id or not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload"
            )

        return User(
            id=user_id,
            email=email,
            hospital_id=hospital_id,
            client_config=client_config,
        )

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication failed"
        )


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Get current active user"""
    # In real implementation, check if user is active in database
    # For now, return the user as is
    return current_user


def create_jwt_token(user_data: Dict[str, Any]) -> str:
    """Create JWT token for SSO authentication"""
    payload = {
        "sub": user_data.get("id"),
        "email": user_data.get("email"),
        "hospital_id": user_data.get("hospital_id"),
        "client_config": user_data.get("client_config", {}),
        "exp": datetime.utcnow() + JWT_EXPIRATION,
        "iat": datetime.utcnow(),
    }

    # Remove None values
    payload = {k: v for k, v in payload.items() if v is not None}

    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


async def authenticate_user(
    email: str, password: str, client_code: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Authenticate user and return user data with client context"""
    from app.core.config import settings

    # Mock authentication is ONLY allowed in DEBUG mode
    # In production, this always returns None (use Supabase auth instead)
    if not settings.DEBUG:
        return None

    # Mock user database (only available in DEBUG mode)
    mock_users = {
        "admin@hospital.com": {
            "id": "user-123",
            "email": "admin@hospital.com",
            "password": "admin123",  # In production, use hashed passwords
            "hospital_id": "hospital-456",
            "full_name": "Administrator",
            "is_active": True,
        },
        "user@client.com": {
            "id": "user-789",
            "email": "user@client.com",
            "password": "user123",
            "hospital_id": "hospital-456",
            "full_name": "Client User",
            "is_active": True,
        },
    }

    # Check if user exists and password matches
    user = mock_users.get(email)
    if not user or user["password"] != password:
        return None

    # Mock client config based on client_code
    client_config = {}
    if client_code == "demo-medical":
        client_config = {
            "client_id": "client-demo-123",
            "client_code": "demo-medical",
            "database_url": None,  # Use main database
            "permissions": ["news:create", "news:edit", "news:delete", "news:publish"],
        }
    elif client_code:
        # Custom client dengan database terpisah
        client_config = {
            "client_id": f"client-{client_code}",
            "client_code": client_code,
            "database_url": f"postgresql://custom-db-{client_code}.com",
            "permissions": ["news:create", "news:view"],
        }
    else:
        # Default permissions untuk main ERP
        client_config = {
            "client_id": None,
            "client_code": None,
            "database_url": None,
            "permissions": ["erp:access"],
        }

    return {
        "id": user["id"],
        "email": user["email"],
        "hospital_id": user["hospital_id"],
        "full_name": user["full_name"],
        "client_config": client_config,
    }


async def verify_permission(permission: str):
    """Verify if user has specific permission"""

    async def permission_checker(current_user: User = Depends(get_current_user)):
        # In real implementation, check against RBAC system
        # For demo, always return True
        return current_user

    return permission_checker


# Radiology-specific permissions
async def require_radiology_permission(permission: str):
    """Require specific radiology permission"""

    async def permission_checker(current_user: User = Depends(get_current_user)):
        # Mock permission check - in real implementation, query RBAC
        allowed_permissions = [
            "radiology:orders:view",
            "radiology:orders:create",
            "radiology:pacs:access",
            "radiology:reports:view",
        ]

        if permission not in allowed_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission}' required",
            )

        return current_user

    return permission_checker
