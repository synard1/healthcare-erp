"""
Integration Domain Models
Handles API keys and external system authentication.
"""
import uuid
from datetime import datetime, timezone, timedelta
from typing import TYPE_CHECKING, Optional, List
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, JSON, Index, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.domain.tenants.models import Tenant
    from app.domain.users.models import User


class WebhookConfig(Base):
    """
    Hospital-specific webhook endpoint configuration.

    Stores webhook target URLs and settings per event type.
    Each hospital can configure multiple webhook endpoints for different events.

    Attributes:
        hospital_id: Tenant this config belongs to
        event_type: Event type pattern (e.g., 'license.activated', 'order.created')
        target_url: Webhook endpoint URL (must be HTTPS in production)
        secret: HMAC secret for signature verification (optional)
        is_active: Whether this webhook is enabled
        retry_policy: Optional overrides for retry count/backoff (JSON)
    """
    __tablename__ = "webhook_configs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)

    # Event type pattern (can include wildcards in future, e.g., '*.activated')
    event_type = Column(String(100), nullable=False)

    # Target endpoint
    target_url = Column(String(500), nullable=False)

    # Security: HMAC-SHA256 secret for signature verification
    # If set, outgoing webhooks will include X-Webhook-Signature header
    # If set, incoming webhook validations will verify signature
    secret = Column(String(255), nullable=True)

    # State
    is_active = Column(Boolean, nullable=False, default=True)

    # Optional retry policy overrides (JSON)
    # Example: {"max_retries": 10, "backoff_factor": 2}
    retry_policy = Column(JSON, nullable=True)

    # Audit
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="webhook_configs")

    __table_args__ = (
        Index('idx_webhook_configs_tenant_event', 'tenant_id', 'event_type'),
        UniqueConstraint('tenant_id', 'event_type', name='uq_tenant_event_type'),
    )

    def __repr__(self) -> str:
        return f"<WebhookConfig(id={self.id}, event_type={self.event_type}, url={self.target_url})>"


class APIKey(Base):
    """
    API key for external system authentication.

    Stores hashed key for security. Plaintext key is only available on creation.

    Attributes:
        key_hash: Bcrypt hash of the API key
        name: Human-readable name for this key (e.g., "RIS/PACS Integration")
        hospital_id: Tenant this key belongs to
        permissions: List of permission strings (e.g., ["licenses:validate", "webhooks:read"])
        is_active: Whether key is currently usable
        expires_at: Optional expiry date
        last_used_at: Timestamp of last successful use
    """
    __tablename__ = "api_keys"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)

    # Hashed API key (never store plaintext!)
    key_hash = Column(String(255), nullable=False, unique=True)

    # Key prefix (first 8 chars) for faster lookup - indexed
    key_prefix = Column(String(8), nullable=False, index=True)

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    permissions = Column(JSON, nullable=False, default=list)  # List of permission strings
    is_active = Column(Boolean, nullable=False, default=True)

    # Expiry
    expires_at = Column(DateTime(timezone=True), nullable=True)

    # Usage tracking
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    last_used_ip = Column(String(45), nullable=True)  # IPv4 or IPv6

    # Auditing
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="api_keys")
    created_by_user = relationship("User", foreign_keys=[created_by])

    __table_args__ = (
        Index('idx_api_keys_tenant_active', 'tenant_id', 'is_active'),
    )

    def __repr__(self) -> str:
        return f"<APIKey(id={self.id}, name={self.name}, prefix={self.key_prefix})>"

    @property
    def is_expired(self) -> bool:
        """Check if key has expired."""
        if self.expires_at is None:
            return False
        now = datetime.now(timezone.utc)
        # Handle naive datetimes (SQLite) vs aware (PostgreSQL)
        if self.expires_at.tzinfo is None:
            expires_at = self.expires_at.replace(tzinfo=timezone.utc)
        else:
            expires_at = self.expires_at
        return now > expires_at

    @property
    def is_valid(self) -> bool:
        """Check if key is active and not expired."""
        return self.is_active and not self.is_expired
