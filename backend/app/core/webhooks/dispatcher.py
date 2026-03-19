"""
Webhook Dispatcher - Background processor for reliable webhook delivery.
Manages a persistent queue with exponential backoff retry and dead letter queue.
"""
import asyncio
import logging
import uuid
from typing import Optional, Dict, Any, Callable
from datetime import datetime, timedelta, timezone
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from .models import (
    WebhookEvent,
    WEBHOOK_STATUS_PENDING,
    WEBHOOK_STATUS_PROCESSING,
    WEBHOOK_STATUS_DELIVERED,
    WEBHOOK_STATUS_FAILED,
    WEBHOOK_STATUS_CANCELLED
)

logger = logging.getLogger(__name__)

# Global dispatcher instance (initialized in main.py)
_webhook_dispatcher: Optional['WebhookDispatcher'] = None


def get_webhook_dispatcher() -> 'WebhookDispatcher':
    """Get the global webhook dispatcher instance."""
    global _webhook_dispatcher
    if _webhook_dispatcher is None:
        raise RuntimeError("Webhook dispatcher not initialized. Call start() first.")
    return _webhook_dispatcher


class WebhookDispatcher:
    """
    Dispatches webhook events asynchronously with retry logic and exponential backoff.
    """

    def __init__(self, session_factory: Optional[Callable[[], AsyncSession]] = None):
        """
        Initialize the dispatcher.

        Args:
            session_factory: Callable that returns an AsyncSession (optional).
                           If not provided, will use get_async_session_maker().
        """
        self.session_factory = session_factory
        self._background_task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self):
        """Start the background webhook processing loop."""
        if self._running:
            return

        self._running = True
        self._background_task = asyncio.create_task(self._process_loop())
        logger.info("Webhook dispatcher started")

    async def stop(self):
        """Stop the background webhook processing loop."""
        self._running = False
        if self._background_task:
            self._background_task.cancel()
            try:
                await self._background_task
            except asyncio.CancelledError:
                pass
        logger.info("Webhook dispatcher stopped")

    async def _process_loop(self):
        """Background task that continuously processes pending webhooks."""
        while self._running:
            try:
                await self.process_pending_webhooks(batch_size=10)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in webhook processing loop: {e}")

            # Wait before next batch
            await asyncio.sleep(5)

    async def dispatch(
        self,
        event_type: str,
        payload: dict,
        target_url: Optional[str] = None,
        db: Optional[AsyncSession] = None,
        hospital_id: Optional[UUID] = None,
        signature_secret: Optional[str] = None
    ) -> WebhookEvent:
        """
        Create and persist a webhook event for delivery.

        Args:
            event_type: Type of event (e.g., 'order.created')
            payload: Event data (will be JSON encoded)
            target_url: Webhook endpoint URL (if None, uses default)
            db: Database session (creates own if None)
            hospital_id: Hospital ID (extracted from payload if not provided)
            signature_secret: Optional HMAC secret for signing the webhook.
                If not provided but hospital_id is available, will look up
                from WebhookConfig for the event_type.

        Returns:
            WebhookEvent instance
        """
        from app.core.config import settings
        import json

        target_url = target_url or getattr(settings, 'WEBHOOK_DEFAULT_URL', None)

        # Extract hospital_id from payload if not explicitly provided
        if hospital_id is None:
            hospital_id = payload.get('hospital_id')

        # Auto-resolve signature secret from config if not provided and hospital_id available
        if signature_secret is None and hospital_id and db:
            try:
                from app.domain.integration.services import webhook_config_service
                config = await webhook_config_service.get_config(
                    db=db,
                    hospital_id=hospital_id,
                    event_type=event_type
                )
                if config and config.secret:
                    signature_secret = config.secret
            except Exception as e:
                logger.warning(f"Failed to look up webhook config for signature: {e}")

        event = WebhookEvent(
            event_type=event_type,
            hospital_id=hospital_id,
            payload=payload,
            target_url=target_url,
            event_id=str(uuid.uuid4()),
            signature_secret=signature_secret
        )

        should_commit = False
        if db is None:
            async with self._get_session() as new_db:
                new_db.add(event)
                await new_db.flush()
                await new_db.refresh(event)
                await new_db.commit()
                should_commit = False
        else:
            db.add(event)
            await db.flush()
            await db.refresh(event)
            should_commit = True

        return event

    async def process_pending_webhooks(self, batch_size: int = 10):
        """
        Process pending webhook events that are ready for delivery.

        Args:
            batch_size: Maximum number of events to process in one batch
        """
        async with self._get_session() as db:
            # Find pending events that are ready (next_retry_at <= now or null for first attempt)
            now = datetime.now(timezone.utc)
            stmt = (
                select(WebhookEvent)
                .where(
                    WebhookEvent.status == WEBHOOK_STATUS_PENDING,
                    (WebhookEvent.next_retry_at.is_(None)) |
                    (WebhookEvent.next_retry_at <= now)
                )
                .order_by(WebhookEvent.created_at.asc())
                .limit(batch_size)
            )

            result = await db.execute(stmt)
            events = result.scalars().all()

            if not events:
                return

            logger.debug(f"Processing {len(events)} pending webhook events")

            for event in events:
                try:
                    await self._deliver_webhook(event, db)
                except Exception as e:
                    logger.error(f"Unexpected error delivering webhook {event.id}: {e}")

            await db.commit()

    async def _deliver_webhook(self, event: WebhookEvent, db: AsyncSession):
        """
        Deliver a single webhook event.

        Args:
            event: The WebhookEvent to deliver
            db: Database session
        """
        import time
        start_time = time.time()

        if not event.target_url:
            event.mark_failure("No target URL configured")
            await db.commit()
            return

        # Mark that delivery is starting
        event.mark_attempt_start()
        await db.flush()

        # Build headers
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "HospitalERP-Webhook/1.0",
            "X-Webhook-Event": event.event_type,
            "X-Webhook-ID": str(event.id)
        }

        # Add signature if secret is configured
        if event.signature_secret:
            try:
                import json
                payload_str = json.dumps(event.payload, separators=(',', ':'), sort_keys=True)
                signature = WebhookEvent.generate_signature(payload_str, event.signature_secret)
                headers["X-Webhook-Signature"] = signature
                # Store the normalized payload for signature verification consistency
                event.payload = payload_str  # Update payload to canonical JSON
            except Exception as e:
                logger.warning(f"Failed to generate webhook signature: {e}")

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    event.target_url,
                    json=event.payload,
                    headers=headers
                )
                response.raise_for_status()

                # Calculate duration
                duration_ms = int((time.time() - start_time) * 1000)

                # Success
                event.mark_success(duration_ms)
                await db.flush()
                await db.commit()
                logger.info(f"Webhook {event.id} delivered successfully to {event.target_url} in {duration_ms}ms")

        except httpx.HTTPStatusError as e:
            duration_ms = int((time.time() - start_time) * 1000)
            error_msg = f"HTTP {e.response.status_code}: {e.response.text[:200]}"

            # Increment retry count and schedule next attempt if retryable
            old_retry_count = event.retry_count
            event.mark_failure(error_msg)
            event.retry_count = old_retry_count  # Restore retry_count as mark_failure doesn't increment

            if event.is_retryable:
                next_retry = event.calculate_next_retry()
                event.next_retry_at = next_retry
                logger.warning(f"Webhook {event.id} failed (retry {event.retry_count + 1}/{event.max_retries}): {error_msg}. Next attempt: {next_retry}")
            else:
                logger.error(f"Webhook {event.id} failed and dead lettered: {error_msg}")

            await db.flush()
            await db.commit()

        except httpx.RequestError as e:
            duration_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Request error: {str(e)}"

            old_retry_count = event.retry_count
            event.mark_failure(error_msg)
            event.retry_count = old_retry_count

            if event.is_retryable:
                next_retry = event.calculate_next_retry()
                event.next_retry_at = next_retry
                logger.warning(f"Webhook {event.id} failed (retry {event.retry_count + 1}/{event.max_retries}): {error_msg}. Next attempt: {next_retry}")
            else:
                logger.error(f"Webhook {event.id} failed and dead lettered: {error_msg}")

            await db.flush()
            await db.commit()

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Unexpected error: {str(e)}"
            event.mark_failure(error_msg)
            logger.error(f"Webhook {event.id} failed: {error_msg}")
            await db.flush()
            await db.commit()

    def _get_session(self) -> AsyncSession:
        """Get a database session."""
        from app.core.database import get_async_session_maker

        if self.session_factory:
            # session_factory should be a callable that returns an AsyncSession
            session_or_maker = self.session_factory()
            # Check if it's already an AsyncSession (has async context manager)
            if hasattr(session_or_maker, '__aenter__'):
                return session_or_maker
            # If it's a sessionmaker, call it to get session
            return session_or_maker()
        else:
            session_maker = get_async_session_maker()
            # session_maker is async_sessionmaker, call it to get session
            return session_maker()


# Global singleton dispatcher instance
# This will be initialized in startup_event with database session factory
webhook_dispatcher: Optional[WebhookDispatcher] = None
