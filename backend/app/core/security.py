from datetime import datetime, timedelta, timezone
from typing import Any, Union
from jose import jwt, JWTError, ExpiredSignatureError
import logging
import bcrypt
from app.core.config import settings

logger = logging.getLogger(__name__)

def _get_jwt_secret(is_refresh: bool = False) -> str:
    """Helper to get the appropriate JWT secret based on configuration."""
    if is_refresh and hasattr(settings, 'REFRESH_SECRET_KEY') and settings.REFRESH_SECRET_KEY:
        return settings.REFRESH_SECRET_KEY
    
    # Priority 1: Supabase secret if using Supabase
    if settings.AUTH_PROVIDER.lower() == "supabase" and settings.SUPABASE_JWT_SECRET:
        return settings.SUPABASE_JWT_SECRET
        
    # Priority 2: Local secret key
    if settings.SECRET_KEY:
        return settings.SECRET_KEY
        
    # Fallback/Default for development
    return "development_secret_key_change_me"

def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False
    password_bytes = plain_password.encode('utf-8')
    hash_bytes = hashed_password.encode('utf-8')
    return bcrypt.checkpw(password_bytes, hash_bytes)

def get_password_hash(password: str) -> str:
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed_password_bytes = bcrypt.hashpw(password_bytes, salt)
    return hashed_password_bytes.decode('utf-8')

def create_access_token(
    subject: Union[str, Any],
    hospital_id: Union[str, Any] = None,
    roles: list[str] | None = None,
    permissions: list[str] | None = None,
    hospital_features: dict | None = None,
    expires_delta: timedelta | None = None
) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

    now = datetime.now(timezone.utc)
    to_encode = {
        "exp": expire,
        "iat": now,
        "sub": str(subject),
        "hospital_id": str(hospital_id) if hospital_id else None,
        "roles": roles or ["user"],
        "permissions": permissions or [],
        "hospital_features": hospital_features or {}
    }

    secret = _get_jwt_secret(is_refresh=False)
    encoded_jwt = jwt.encode(to_encode, secret, algorithm=settings.ALGORITHM)
    return encoded_jwt

def create_refresh_token(
    subject: Union[str, Any],
    hospital_id: Union[str, Any] = None,
    expires_delta: timedelta | None = None
) -> str:
    """Create a refresh token with longer expiry (default 7 days)."""
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    to_encode = {
        "exp": expire,
        "iat": now,
        "sub": str(subject),
        "hospital_id": str(hospital_id) if hospital_id else None,
        "type": "refresh"
    }

    # Refresh tokens use a different secret for added security if configured
    secret = _get_jwt_secret(is_refresh=True)
    encoded_jwt = jwt.encode(to_encode, secret, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> dict | None:
    """Decode and validate access token. Returns payload if valid, None if invalid or expired.

    Note: This function distinguishes between expired and invalid tokens by logging.
    Caller receives None in all failure cases but system logs provide diagnostics.

    Returns:
        dict: The token payload if valid
        None: If token is expired, invalid signature, or malformed
    """
    try:
        secret = _get_jwt_secret(is_refresh=False)
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.ALGORITHM],
            options={"verify_exp": True}
        )
        return payload
    except ExpiredSignatureError:
        logger.warning("Access token has expired")
        return None
    except JWTError as e:
        logger.warning(f"Invalid access token: {e}")
        return None

async def verify_refresh_token(token: str, redis_client=None) -> dict | None:
    """
    Verify refresh token and mark it as used (one-time use).
    Returns payload if valid, None if invalid or already used.
    """
    try:
        # Decode token
        secret = _get_jwt_secret(is_refresh=True)
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.ALGORITHM],
            options={"verify_exp": True}
        )

        # Check token type
        if payload.get("type") != "refresh":
            return None

        # Check if token has been used (blacklisted)
        if redis_client:
            token_hash = hash_token(token)
            redis_key = f"refresh_token_blacklist:{token_hash}"
            exists = await redis_client.exists(redis_key)
            if exists:
                return None  # Token already used

            # Mark token as used (store hash with TTL = refresh token expiry)
            ttl = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
            await redis_client.setex(redis_key, ttl, "1")

        return payload

    except ExpiredSignatureError:
        logger.warning("Refresh token has expired")
        return None
    except JWTError as e:
        logger.warning(f"Invalid refresh token: {e}")
        return None

def hash_token(token: str) -> str:
    """Create a hash of token for storage (SHA256)."""
    import hashlib
    return hashlib.sha256(token.encode()).hexdigest()
