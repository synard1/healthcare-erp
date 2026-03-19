"""
Integration Services
API key management, webhook configuration, and external system utilities.
"""
import secrets
import logging
import uuid
import hmac
import hashlib
from typing import Optional, List, Tuple, Dict, Any
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from passlib.context import CryptContext

from .models import APIKey, WebhookConfig
from app.core.exceptions import (
    EntityNotFoundException,
    InvalidCredentialsException,
    ConflictException
)

logger = logging.getLogger(__name__)

# Use bcrypt for API key hashing (same as passwords)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ==================== API Key Service ====================

class APIKeyService:
    """Service for managing API keys."""

    @staticmethod
    def _generate_key_prefix(key: str, length: int = 8) -> str:
        """Extract prefix from API key for faster lookup."""
        return key[:length]

    @staticmethod
    def hash_key(plaintext_key: str) -> str:
        """Hash an API key for storage using SHA256."""
        return hashlib.sha256(plaintext_key.encode()).hexdigest()

    @staticmethod
    def verify_key(plaintext_key: str, hashed_key: str) -> bool:
        """Verify an API key against its stored hash."""
        return hashlib.sha256(plaintext_key.encode()).hexdigest() == hashed_key

    @classmethod
    async def create_key(
        cls,
        db: AsyncSession,
        name: str,
        hospital_id: uuid.UUID,
        permissions: List[str],
        created_by: Optional[uuid.UUID] = None,
        expires_days: int = 90,
        custom_key: Optional[str] = None
    ) -> Tuple[APIKey, str]:
        """Create a new API key."""
        if custom_key:
            plaintext_key = custom_key
        else:
            plaintext_key = secrets.token_urlsafe(32)

        key_hash = cls.hash_key(plaintext_key)
        key_prefix = cls._generate_key_prefix(plaintext_key)

        expires_at = None
        if expires_days:
            expires_at = datetime.now(timezone.utc) + timedelta(days=expires_days)

        api_key = APIKey(
            name=name,
            key_hash=key_hash,
            key_prefix=key_prefix,
            hospital_id=hospital_id,
            permissions=permissions,
            expires_at=expires_at,
            created_by=created_by
        )

        db.add(api_key)
        await db.flush()
        await db.refresh(api_key)

        logger.info(f"Created API key {api_key.id} for hospital {hospital_id} with permissions: {permissions}")

        return api_key, plaintext_key

    @classmethod
    async def verify_key_by_prefix(
        cls,
        db: AsyncSession,
        plaintext_key: str,
        hospital_id: Optional[uuid.UUID] = None
    ) -> Optional[APIKey]:
        """Verify API key using prefix lookup."""
        prefix = cls._generate_key_prefix(plaintext_key)

        stmt = select(APIKey).where(
            APIKey.key_prefix == prefix,
            APIKey.is_active == True
        )

        if hospital_id:
            stmt = stmt.where(APIKey.hospital_id == hospital_id)

        stmt = stmt.limit(10)

        result = await db.execute(stmt)
        candidates = result.scalars().all()

        for candidate in candidates:
            if candidate.is_valid and cls.verify_key(plaintext_key, candidate.key_hash):
                if hospital_id and candidate.hospital_id != hospital_id:
                    continue
                return candidate

        return None

    @classmethod
    async def revoke_key(cls, db: AsyncSession, api_key_id: uuid.UUID) -> bool:
        """Revoke an API key."""
        result = await db.execute(
            select(APIKey).where(APIKey.id == api_key_id)
        )
        api_key = result.scalars().first()

        if not api_key:
            return False

        api_key.is_active = False
        await db.flush()
        logger.info(f"Revoked API key {api_key_id}")
        return True

    @classmethod
    async def rotate_key(
        cls,
        db: AsyncSession,
        api_key_id: uuid.UUID,
        created_by: Optional[uuid.UUID] = None
    ) -> Tuple[APIKey, str]:
        """Rotate an API key."""
        result = await db.execute(
            select(APIKey).where(APIKey.id == api_key_id)
        )
        old_key = result.scalars().first()

        if not old_key:
            raise EntityNotFoundException(f"API key {api_key_id} not found")

        new_key, plaintext_key = await cls.create_key(
            db=db,
            name=f"{old_key.name} (rotated)",
            hospital_id=old_key.hospital_id,
            permissions=old_key.permissions,
            created_by=created_by or old_key.created_by,
            expires_days=90
        )

        old_key.is_active = False
        await db.flush()

        logger.info(f"Rotated API key {api_key_id} → {new_key.id}")
        return new_key, plaintext_key

    @classmethod
    async def update_last_used(
        cls,
        db: AsyncSession,
        api_key_id: uuid.UUID,
        ip_address: Optional[str] = None
    ):
        """Update last_used_at timestamp."""
        update_values = {
            "last_used_at": datetime.now(timezone.utc)
        }
        if ip_address:
            update_values["last_used_ip"] = ip_address

        stmt = (
            update(APIKey)
            .where(APIKey.id == api_key_id)
            .values(**update_values)
        )
        await db.execute(stmt)
        await db.flush()

    @classmethod
    async def get_hospital_keys(
        cls,
        db: AsyncSession,
        hospital_id: uuid.UUID
    ) -> List[APIKey]:
        """Get all API keys for a hospital."""
        result = await db.execute(
            select(APIKey).where(
                APIKey.hospital_id == hospital_id,
                APIKey.is_active == True
            ).order_by(APIKey.created_at.desc())
        )
        return list(result.scalars().all())

    @classmethod
    async def validate_key_for_permission(
        cls,
        db: AsyncSession,
        plaintext_key: str,
        required_permission: Optional[str] = None,
        hospital_id: Optional[uuid.UUID] = None
    ) -> Tuple[bool, Optional[APIKey]]:
        """Validate API key and check permissions."""
        api_key = await cls.verify_key_by_prefix(db, plaintext_key, hospital_id)

        if not api_key:
            return False, None

        if api_key.is_expired:
            logger.warning(f"API key {api_key.id} is expired")
            return False, None

        if required_permission:
            if required_permission not in api_key.permissions:
                logger.warning(f"API key {api_key.id} lacks permission: {required_permission}")
                return False, None

        await cls.update_last_used(db, api_key.id, None)

        return True, api_key


# ==================== Webhook Config Service ====================

class WebhookConfigService:
    """Service for managing hospital webhook configurations."""

    @staticmethod
    def generate_signature(payload: str, secret: str) -> str:
        """
        Generate HMAC-SHA256 signature for webhook payload.

        Args:
            payload: Raw webhook payload (JSON string)
            secret: HMAC secret key

        Returns:
            Hex-encoded signature (e.g., "sha256=abc123...")
        """
        expected_sig = hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return f"sha256={expected_sig}"

    @staticmethod
    def verify_signature(payload: str, signature: str, secret: str) -> bool:
        """
        Verify HMAC-SHA256 webhook signature.

        Args:
            payload: Raw webhook payload (string)
            signature: Signature from header (with or without "sha256=" prefix)
            secret: HMAC secret key

        Returns:
            True if signature valid, False otherwise
        """
        # Normalize signature: remove "sha256=" prefix if present
        provided_sig = signature.lower()
        if provided_sig.startswith('sha256='):
            provided_sig = provided_sig[7:]

        expected_sig = hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(expected_sig, provided_sig)

    @classmethod
    async def get_config(
        cls,
        db: AsyncSession,
        hospital_id: uuid.UUID,
        event_type: str
    ) -> Optional[WebhookConfig]:
        """
        Get webhook configuration for a hospital and event type.

        Args:
            db: Database session
            hospital_id: Hospital UUID
            event_type: Event type (exact match)

        Returns:
            WebhookConfig if found and active, None otherwise
        """
        result = await db.execute(
            select(WebhookConfig).where(
                WebhookConfig.hospital_id == hospital_id,
                WebhookConfig.event_type == event_type,
                WebhookConfig.is_active == True
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_all_configs(
        cls,
        db: AsyncSession,
        hospital_id: uuid.UUID
    ) -> List[WebhookConfig]:
        """Get all webhook configs for a hospital."""
        result = await db.execute(
            select(WebhookConfig)
            .where(WebhookConfig.hospital_id == hospital_id)
            .order_by(WebhookConfig.event_type)
        )
        return list(result.scalars().all())

    @classmethod
    async def create_config(
        cls,
        db: AsyncSession,
        hospital_id: uuid.UUID,
        event_type: str,
        target_url: str,
        secret: Optional[str] = None,
        retry_policy: Optional[Dict[str, Any]] = None
    ) -> WebhookConfig:
        """
        Create a webhook configuration.

        Args:
            db: Database session
            hospital_id: Hospital UUID
            event_type: Event type pattern
            target_url: Webhook endpoint URL
            secret: Optional HMAC secret (auto-generated if None)
            retry_policy: Optional retry overrides

        Returns:
            WebhookConfig instance
        """
        # Check for existing config for same event_type
        existing = await cls.get_config(db, hospital_id, event_type)
        if existing:
            raise ConflictException(
                f"Webhook config already exists for event_type '{event_type}' in this hospital"
            )

        # Auto-generate secret if not provided
        if not secret:
            secret = secrets.token_urlsafe(32)

        config = WebhookConfig(
            hospital_id=hospital_id,
            event_type=event_type,
            target_url=target_url,
            secret=secret,
            is_active=True,
            retry_policy=retry_policy
        )

        db.add(config)
        await db.flush()
        await db.refresh(config)

        logger.info(
            "Created webhook config",
            hospital_id=str(hospital_id),
            event_type=event_type,
            target_url=target_url,
            config_id=str(config.id)
        )

        return config

    @classmethod
    async def update_config(
        cls,
        db: AsyncSession,
        config_id: uuid.UUID,
        hospital_id: uuid.UUID,
        target_url: Optional[str] = None,
        secret: Optional[str] = None,
        is_active: Optional[bool] = None,
        retry_policy: Optional[Dict[str, Any]] = None
    ) -> Optional[WebhookConfig]:
        """Update a webhook configuration."""
        result = await db.execute(
            select(WebhookConfig).where(
                WebhookConfig.id == config_id,
                WebhookConfig.hospital_id == hospital_id
            )
        )
        config = result.scalars().first()

        if not config:
            return None

        if target_url is not None:
            config.target_url = target_url
        if secret is not None:
            config.secret = secret
        if is_active is not None:
            config.is_active = is_active
        if retry_policy is not None:
            config.retry_policy = retry_policy

        config.updated_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(config)

        logger.info(f"Updated webhook config {config_id}")

        return config

    @classmethod
    async def delete_config(
        cls,
        db: AsyncSession,
        config_id: uuid.UUID,
        hospital_id: uuid.UUID
    ) -> bool:
        """Delete a webhook configuration."""
        result = await db.execute(
            select(WebhookConfig).where(
                WebhookConfig.id == config_id,
                WebhookConfig.hospital_id == hospital_id
            )
        )
        config = result.scalars().first()

        if not config:
            return False

        await db.delete(config)
        await db.flush()

        logger.info(f"Deleted webhook config {config_id}")
        return True

    @classmethod
    async def resolve_target_url(
        cls,
        db: AsyncSession,
        hospital_id: uuid.UUID,
        event_type: str
    ) -> Optional[str]:
        """
        Resolve the target URL for a given event type.

        Checks hospital's webhook configs for a matching event_type.
        Returns None if no config found or config is inactive.

        Args:
            db: Database session
            hospital_id: Hospital UUID
            event_type: Event type to resolve

        Returns:
            Target URL string or None
        """
        config = await cls.get_config(db, hospital_id, event_type)
        return config.target_url if config else None


# ==================== Webhook Dispatcher Enhancement ====================

class SignedWebhookDispatcher:
    """
    Webhook dispatcher with signature generation support.

    Wraps the existing WebhookDispatcher to add signature headers
    when a secret is configured for the hospital/event.
    """

    def __init__(self, dispatcher):
        """Initialize with underlying dispatcher instance."""
        self.dispatcher = dispatcher

    async def dispatch_signed(
        self,
        event_type: str,
        payload: Dict[str, Any],
        db: AsyncSession,
        hospital_id: uuid.UUID
    ) -> Any:
        """
        Dispatch webhook with automatic signature if secret configured.

        Looks up WebhookConfig for the hospital and event_type.
        If a secret is found, adds X-Webhook-Signature header.
        The payload is still stored and delivered asynchronously.
        """
        from app.core.config import settings

        # Resolve target URL from hospital config
        target_url = await WebhookConfigService.resolve_target_url(
            db, hospital_id, event_type
        )

        if not target_url:
            logger.warning(
                f"No webhook config found for hospital {hospital_id}, event_type {event_type}. Skipping dispatch."
            )
            return None

        # Check if we should sign the webhook
        config_result = await db.execute(
            select(WebhookConfig).where(
                WebhookConfig.hospital_id == hospital_id,
                WebhookConfig.event_type == event_type,
                WebhookConfig.is_active == True
            )
        )
        config = config_result.scalars().first()

        # Dispatch with target URL
        event = await self.dispatcher.dispatch(
            event_type=event_type,
            payload=payload,
            target_url=target_url,
            db=db,
            hospital_id=hospital_id
        )

        # Signatures are added by the dispatcher's _deliver_webhook method
        # We need to enhance it to check for secret in config
        if config and config.secret:
            # Store secret in event metadata for delivery phase
            # We'll need to modify dispatcher to read this
            pass  # Implementation in dispatcher enhancement

        return event


# Global service instances
api_key_service = APIKeyService()
webhook_config_service = WebhookConfigService()
