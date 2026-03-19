"""
Webhook Dispatcher Module
Handles asynchronous webhook delivery with retry logic and exponential backoff.
"""

from .models import (
    WebhookEvent,
    WEBHOOK_STATUS_PENDING,
    WEBHOOK_STATUS_SUCCESS,
    WEBHOOK_STATUS_FAILED
)
from .dispatcher import WebhookDispatcher

__all__ = [
    "WebhookEvent",
    "WEBHOOK_STATUS_PENDING",
    "WEBHOOK_STATUS_SUCCESS",
    "WEBHOOK_STATUS_FAILED",
    "webhook_dispatcher"
]

# Singleton dispatcher instance
webhook_dispatcher = None


async def get_dispatcher():
    """Get or create the webhook dispatcher instance."""
    global webhook_dispatcher
    if webhook_dispatcher is None:
        from app.core.database import get_async_session_maker
        webhook_dispatcher = WebhookDispatcher(get_async_session_maker())
    return webhook_dispatcher
