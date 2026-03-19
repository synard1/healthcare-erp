"""
WebhookEvent Model
Persistent webhook event queue with retry logic and dead letter queue support.
"""
import uuid
from datetime import datetime, timezone, timedelta
from typing import TYPE_CHECKING, Optional
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, JSON, Index, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.domain.tenants.models import Tenant
    from app.domain.users.models import User


# Status constants
WEBHOOK_STATUS_PENDING = 'pending'
WEBHOOK_STATUS_PROCESSING = 'processing'
WEBHOOK_STATUS_DELIVERED = 'delivered'
WEBHOOK_STATUS_SUCCESS = 'delivered'  # Alias for compatibility
WEBHOOK_STATUS_FAILED = 'failed'
WEBHOOK_STATUS_CANCELLED = 'cancelled'


class WebhookEvent(Base):
    """
    Represents a webhook event that needs to be delivered to an external endpoint.
    Supports idempotency, exponential backoff retry, and dead letter queue.
    """
    __tablename__ = "webhook_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type = Column(String(100), nullable=False, index=True)  # e.g., "order.created", "invoice.paid"
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)

    # Payload (JSONB for flexibility)
    payload = Column(JSON, nullable=False)

    # Target webhook URL (must be provided)
    target_url = Column(String(500), nullable=False)

    # Idempotency key to prevent duplicate deliveries
    event_id = Column(String(100), nullable=False, unique=True, index=True)

    # Delivery status: pending, processing, delivered, failed, cancelled
    status = Column(String(20), nullable=False, default=WEBHOOK_STATUS_PENDING, index=True)

    # Retry configuration
    max_retries = Column(Integer, nullable=False, default=5)
    retry_count = Column(Integer, nullable=False, default=0, server_default="0")
    last_attempt_at = Column(DateTime(timezone=True), nullable=True)
    next_retry_at = Column(DateTime(timezone=True), nullable=True, index=True)  # For scheduling retries

    # Response tracking
    last_response_status = Column(Integer, nullable=True)  # HTTP status from last attempt
    last_response_body = Column(Text, nullable=True)  # Response body (truncated if needed)
    last_error = Column(Text, nullable=True)  # Error message from last attempt

    # Dead letter queue
    dead_letter_reason = Column(Text, nullable=True)
    dead_lettered_at = Column(DateTime(timezone=True), nullable=True)

    # Delivery performance tracking
    delivery_duration_ms = Column(Integer, nullable=True)  # Total time from creation to final status
    first_attempt_at = Column(DateTime(timezone=True), nullable=True)  # First delivery attempt timestamp

    # Webhook signature support
    # Optional secret used to generate X-Webhook-Signature header during delivery
    signature_secret = Column(String(255), nullable=True)

    # Audit
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="webhook_events")

    __table_args__ = (
        Index('idx_webhook_status_next_retry', 'status', 'next_retry_at'),
        Index('idx_webhook_tenant_event', 'tenant_id', 'event_type'),
        CheckConstraint("status IN ('pending', 'processing', 'delivered', 'failed', 'cancelled')", name='chk_webhook_status'),
    )

    def __repr__(self) -> str:
        return f"<WebhookEvent(id={self.id}, event_type={self.event_type}, status={self.status})>"

    @property
    def is_retryable(self) -> bool:
        """Check if event can be retried (not dead lettered and under max retries)."""
        if self.status in ('delivered', 'cancelled'):
            return False
        if self.dead_lettered_at is not None:
            return False
        return self.retry_count < self.max_retries

    @property
    def next_retry_delay(self) -> timedelta:
        """
        Calculate exponential backoff delay for next retry.

        Formula: delay = base_delay * (2^retry_count) + random_jitter
        Min: 5 seconds, Max: 1 hour
        """
        base_delay = 5  # seconds
        max_delay = 3600  # 1 hour
        delay = min(base_delay * (2 ** self.retry_count), max_delay)

        # Add random jitter (±10%) to prevent thundering herd
        import random
        jitter = delay * 0.1 * random.choice([-1, 1])
        return timedelta(seconds=int(delay + jitter))

    def calculate_next_retry(self) -> datetime:
        """Calculate the next retry timestamp based on exponential backoff."""
        return datetime.now(timezone.utc) + self.next_retry_delay

    def mark_attempt_start(self):
        """Mark that delivery has started (first attempt)."""
        if not self.first_attempt_at:
            self.first_attempt_at = datetime.now(timezone.utc)
        self.status = WEBHOOK_STATUS_PROCESSING
        self.last_attempt_at = datetime.now(timezone.utc)

    def mark_success(self, duration_ms: Optional[int] = None):
        """
        Mark webhook as successfully delivered.

        Args:
            duration_ms: Optional delivery duration in milliseconds.
                        If not provided, calculates from created_at or first_attempt_at.
        """
        self.status = WEBHOOK_STATUS_DELIVERED

        # Calculate duration if not provided
        if duration_ms is None and self.created_at:
            end_time = datetime.now(timezone.utc)
            if self.first_attempt_at:
                duration = end_time - self.first_attempt_at
            else:
                duration = end_time - self.created_at
            duration_ms = int(duration.total_seconds() * 1000)

        self.delivery_duration_ms = duration_ms
        self.updated_at = datetime.now(timezone.utc)

    def mark_failure(self, error_message: str, mark_dead_letter: bool = None):
        """
        Mark webhook as failed.

        Args:
            error_message: Error message describing the failure
            mark_dead_letter: If True, immediately move to DLQ. If None, auto-determine based on retry_count
        """
        self.status = WEBHOOK_STATUS_FAILED
        self.last_error = error_message
        self.updated_at = datetime.now(timezone.utc)

        # Determine if should be dead lettered
        if mark_dead_letter is None:
            mark_dead_letter = self.retry_count >= self.max_retries

        if mark_dead_letter:
            self.dead_letter_reason = f"Max retries ({self.max_retries}) exceeded: {error_message}"
            self.dead_lettered_at = datetime.now(timezone.utc)

    def mark_retry_scheduled(self, next_retry_at: datetime):
        """Schedule next retry attempt."""
        self.next_retry_at = next_retry_at
        self.retry_count += 1
        self.updated_at = datetime.now(timezone.utc)

    @staticmethod
    def generate_signature(payload: str, secret: str) -> str:
        """
        Generate HMAC-SHA256 signature for webhook payload.

        Args:
            payload: Raw webhook payload (JSON string)
            secret: HMAC secret key

        Returns:
            Signature string with sha256= prefix
        """
        import hmac
        import hashlib
        signature = hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return f"sha256={signature}"

    @staticmethod
    def verify_signature(payload: str, signature: str, secret: str) -> bool:
        """
        Verify HMAC-SHA256 webhook signature.

        Args:
            payload: Raw webhook payload (string)
            signature: Signature from header (with or without sha256= prefix)
            secret: HMAC secret key

        Returns:
            True if signature is valid, False otherwise
        """
        import hmac
        import hashlib
        # Normalize: strip sha256= prefix if present
        provided = signature.lower()
        if provided.startswith('sha256='):
            provided = provided[7:]

        expected = hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(expected, provided)

