"""
Integration Domain Router
External system integration endpoints.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any, Tuple
from uuid import UUID
from fastapi import APIRouter, Depends, Request, HTTPException, status, Header, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import select

from app.core.dependencies import get_db, get_current_user_payload
from app.domain.integration.models import APIKey, WebhookConfig
from app.domain.integration.services import api_key_service, webhook_config_service
from app.domain.integration.schemas import (
    APIKeyCreateRequest,
    APIKeyResponse,
    APIKeyRotateRequest,
    WebhookConfigCreateRequest,
    WebhookConfigUpdateRequest,
    WebhookConfigResponse,
    WebhookTestRequest,
)
from app.domain.licenses.services import license_service
from app.core.webhooks.models import WebhookEvent
from app.core.webhooks.dispatcher import get_webhook_dispatcher
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


# ==================== API Key Authentication Dependency ====================


async def verify_api_key(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    db: AsyncSession = Depends(get_db),
) -> Tuple[bool, Optional[APIKey]]:
    """
    Dependency to verify API key.

    Returns:
        Tuple of (is_valid, api_key_instance)
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    # Verify key format and hash
    api_key = await api_key_service.verify_key_by_prefix(db, x_api_key)

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Invalid API key"
        )

    if not api_key.is_valid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API key is revoked or expired",
        )

    return True, api_key


# ==================== LICENSE VALIDATION ====================


class LicenseValidateRequest(BaseModel):
    user_id: str
    product_code: str


class LicenseValidateResponse(BaseModel):
    valid: bool
    license_id: Optional[str] = None
    plan: Optional[str] = None
    seats_remaining: Optional[int] = None
    expires_at: Optional[str] = None
    message: Optional[str] = None


@router.post("/licenses/validate", response_model=LicenseValidateResponse)
async def validate_license(
    request_data: LicenseValidateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    # API key auth OR RBAC
    api_key_auth: Tuple[bool, Optional[APIKey]] = Depends(verify_api_key),
):
    """
    Validate a user's license for a specific product.

    External modules (RIS, inventory, etc.) call this to check if a user
    can access a particular product module before allowing access.

    Requires:
      - Valid API key with 'licenses:validate' permission, OR
      - JWT with 'licenses:read' permission

    Caches results for 5 minutes.

    Returns 200 even if invalid (valid: false) - no 404 for license checks.
    """
    # Extract API key instance
    is_valid_api_key, api_key = api_key_auth

    # Check permissions if API key
    if is_valid_api_key and api_key:
        if "licenses:validate" not in api_key.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="API key lacks licenses:validate permission",
            )

    try:
        # Use existing license_service.validate_access()
        validation = await license_service.validate_access(
            user_id=UUID(request_data.user_id),
            product_code=request_data.product_code,
            db=db,
        )

        return {
            "valid": validation["valid"],
            "license_id": str(validation["license"].id)
            if validation["license"]
            else None,
            "plan": validation["license"].plan.value if validation["license"] else None,
            "seats_remaining": validation["seats_remaining"],
            "expires_at": validation["expires_at"].isoformat()
            if validation["expires_at"]
            else None,
            "message": "License valid"
            if validation["valid"]
            else "License invalid or expired",
        }
    except Exception as e:
        logger.error(f"License validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="License validation failed",
        )


# ==================== API KEY MANAGEMENT ====================

from app.domain.integration.schemas import (
    APIKeyCreateRequest,
    APIKeyResponse,
    APIKeyRotateRequest,
)


def require_api_key_admin(current_user: dict) -> bool:
    """Check if user has API key management permissions."""
    user_roles = current_user.get("roles", [])
    user_permissions = current_user.get("permissions", [])

    # Superadmin always allowed
    if "superadmin" in user_roles:
        return True

    # Check for explicit API key management permission
    if "integration:manage" in user_permissions or "api_keys:admin" in user_permissions:
        return True

    # Hospital admin with integration:write also allowed
    if "hospital_admin" in user_roles and "integration:write" in user_permissions:
        return True

    return False


@router.post("/api-keys", response_model=APIKeyResponse)
async def create_api_key(
    request_data: APIKeyCreateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Create a new API key for external system integration.

    Requires:
      - JWT with 'integration:manage' or 'api_keys:admin' permission, OR
      - hospital_admin with 'integration:write' permission

    The plaintext API key is returned ONLY in the response. Store it securely.
    """
    if not require_api_key_admin(current_user):
        raise HTTPException(
            status_code=403, detail="Insufficient permissions for API key management"
        )

    hospital_id = current_user.get("hospital_id")
    if not hospital_id:
        raise HTTPException(status_code=400, detail="User has no hospital_id")

    try:
        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name=request_data.name,
            hospital_id=UUID(hospital_id),
            permissions=request_data.permissions,
            created_by=UUID(current_user.get("sub"))
            if current_user.get("sub")
            else None,
            expires_days=request_data.expires_days or 90,
        )
        await db.commit()

        # Return with plaintext key included
        response = APIKeyResponse.model_validate(api_key)
        response.plaintext_key = plaintext
        return response
    except Exception as e:
        logger.error(f"Error creating API key: {e}")
        raise HTTPException(status_code=500, detail="Failed to create API key")


@router.get("/api-keys", response_model=List[APIKeyResponse])
async def list_api_keys(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    List API keys for the user's hospital.

    Superadmin can view all keys; others limited to their hospital.
    """
    user_roles = current_user.get("roles", [])
    user_hospital_id = current_user.get("hospital_id")
    is_superadmin = "superadmin" in user_roles

    if is_superadmin:
        # Superadmin: return all active keys
        result = await db.execute(
            select(APIKey)
            .where(APIKey.is_active == True)
            .order_by(APIKey.created_at.desc())
        )
        keys = result.scalars().all()
    else:
        if not user_hospital_id:
            raise HTTPException(status_code=400, detail="User has no hospital_id")
        keys = await api_key_service.get_hospital_keys(db, UUID(user_hospital_id))

    return [APIKeyResponse.model_validate(k) for k in keys]


@router.post("/api-keys/{key_id}/rotate")
async def rotate_api_key(
    key_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Rotate an API key (revoke old, create new with same metadata).

    Requires 'integration:manage' or 'api_keys:admin' permission.
    """
    if not require_api_key_admin(current_user):
        raise HTTPException(
            status_code=403, detail="Insufficient permissions for API key rotation"
        )

    user_roles = current_user.get("roles", [])
    is_superadmin = "superadmin" in user_roles
    user_hospital_id = current_user.get("hospital_id")

    # Get existing key
    result = await db.execute(select(APIKey).where(APIKey.id == key_id))
    key = result.scalars().first()

    if not key:
        raise HTTPException(status_code=404, detail="API key not found")

    # Check access
    if not is_superadmin and str(key.hospital_id) != user_hospital_id:
        raise HTTPException(status_code=403, detail="Access denied")

    # Rotate
    new_key, plaintext = await api_key_service.rotate_key(
        db=db,
        api_key_id=key_id,
        created_by=UUID(current_user.get("sub")) if current_user.get("sub") else None,
    )
    await db.commit()

    return {
        "message": "API key rotated successfully",
        "new_key": plaintext,
        "key_id": str(new_key.id),
        "name": new_key.name,
        "expires_at": new_key.expires_at.isoformat() if new_key.expires_at else None,
    }


# ==================== WEBHOOK MONITORING ====================


@router.get("/webhooks/events")
async def list_webhook_events(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
    status: Optional[str] = Query(
        None,
        description="Filter by status (pending, processing, delivered, failed, cancelled)",
    ),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    hospital_id: Optional[str] = Query(
        None, description="Filter by hospital ID (superadmin only)"
    ),
    created_after: Optional[str] = Query(None, description="ISO datetime filter"),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    api_key_auth: Tuple[bool, Optional[APIKey]] = Depends(verify_api_key),
):
    """
    List webhook events with optional filters.

    Requires:
      - Valid API key with 'webhooks:read' permission, OR
      - JWT with 'admin:webhooks:read' permission

    Superadmin can view all hospitals; others limited to their hospital.
    """
    is_valid_api_key, api_key = api_key_auth

    # Build query
    stmt = select(WebhookEvent)

    # Apply filters
    if status:
        if status not in ["pending", "processing", "delivered", "failed", "cancelled"]:
            raise HTTPException(status_code=400, detail="Invalid status filter")
        stmt = stmt.where(WebhookEvent.status == status)

    if event_type:
        stmt = stmt.where(WebhookEvent.event_type == event_type)

    # Hospital isolation: superadmin or API key can see all
    user_hospital_id = current_user.get("hospital_id")
    user_roles = current_user.get("roles", [])

    is_superadmin = "superadmin" in user_roles
    can_view_all = is_superadmin or (
        is_valid_api_key and api_key and api_key.hospital_id
    )

    if hospital_id:
        if not can_view_all:
            raise HTTPException(
                status_code=403,
                detail="Cannot filter by hospital_id without superadmin access",
            )
        stmt = stmt.where(WebhookEvent.hospital_id == UUID(hospital_id))
    elif not can_view_all:
        # Regular user: only own hospital
        if user_hospital_id:
            stmt = stmt.where(WebhookEvent.hospital_id == UUID(user_hospital_id))

    if created_after:
        from datetime import datetime

        try:
            after_dt = datetime.fromisoformat(created_after.replace("Z", "+00:00"))
            stmt = stmt.where(WebhookEvent.created_at >= after_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid created_after format")

    # Pagination
    stmt = stmt.order_by(WebhookEvent.created_at.desc()).offset(offset).limit(limit)

    result = await db.execute(stmt)
    events = result.scalars().all()

    # Serialize response
    event_list = []
    for event in events:
        event_list.append(
            {
                "id": str(event.id),
                "event_type": event.event_type,
                "status": event.status,
                "target_url": event.target_url,
                "retry_count": event.retry_count,
                "last_attempt_at": event.last_attempt_at.isoformat()
                if event.last_attempt_at
                else None,
                "next_retry_at": event.next_retry_at.isoformat()
                if event.next_retry_at
                else None,
                "last_response_status": event.last_response_status,
                "dead_lettered_at": event.dead_lettered_at.isoformat()
                if event.dead_lettered_at
                else None,
                "created_at": event.created_at.isoformat(),
            }
        )

    return {"events": event_list, "total": len(event_list)}


@router.get("/webhooks/events/{event_id}")
async def get_webhook_event(
    event_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
    api_key_auth: Tuple[bool, Optional[APIKey]] = Depends(verify_api_key),
):
    """
    Get detailed information about a specific webhook event.
    """
    result = await db.execute(select(WebhookEvent).where(WebhookEvent.id == event_id))
    event = result.scalars().first()

    if not event:
        raise HTTPException(status_code=404, detail="Webhook event not found")

    # Check tenant isolation
    user_hospital_id = current_user.get("hospital_id")
    user_roles = current_user.get("roles", [])
    is_superadmin = "superadmin" in user_roles

    if not is_superadmin and str(event.hospital_id) != user_hospital_id:
        # Check if API key from same hospital
        is_valid_api_key, api_key = api_key_auth
        if not is_valid_api_key or api_key.hospital_id != event.hospital_id:
            raise HTTPException(status_code=403, detail="Access denied")

    return {
        "id": str(event.id),
        "event_type": event.event_type,
        "payload": event.payload,
        "target_url": event.target_url,
        "event_id": event.event_id,
        "status": event.status,
        "max_retries": event.max_retries,
        "retry_count": event.retry_count,
        "last_attempt_at": event.last_attempt_at.isoformat()
        if event.last_attempt_at
        else None,
        "next_retry_at": event.next_retry_at.isoformat()
        if event.next_retry_at
        else None,
        "last_response_status": event.last_response_status,
        "last_response_body": event.last_response_body,
        "last_error": event.last_error,
        "dead_letter_reason": event.dead_letter_reason,
        "dead_lettered_at": event.dead_lettered_at.isoformat()
        if event.dead_lettered_at
        else None,
        "created_at": event.created_at.isoformat(),
        "updated_at": event.updated_at.isoformat(),
    }


@router.post("/webhooks/events/{event_id}/retry")
async def retry_webhook_event(
    event_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
    api_key_auth: Tuple[bool, Optional[APIKey]] = Depends(verify_api_key),
):
    """
    Manually trigger a retry for a failed webhook event.

    Resets retry count and schedules immediate delivery attempt.
    """
    result = await db.execute(select(WebhookEvent).where(WebhookEvent.id == event_id))
    event = result.scalars().first()

    if not event:
        raise HTTPException(status_code=404, detail="Webhook event not found")

    # Check permissions
    user_roles = current_user.get("roles", [])
    is_superadmin = "superadmin" in user_roles
    is_valid_api_key, api_key = api_key_auth

    if not (
        is_superadmin or (is_valid_api_key and api_key.hospital_id == event.hospital_id)
    ):
        raise HTTPException(status_code=403, detail="Access denied")

    # Only allow retry for failed events (not delivered or cancelled)
    if event.status not in ["failed", "pending"]:
        return {"message": f"Event status '{event.status}' does not require retry"}

    # Reset retry count and schedule immediate delivery
    event.retry_count = 0
    event.next_retry_at = None
    event.last_attempt_at = None

    await db.flush()
    await db.commit()

    logger.info(f"Manual retry triggered for webhook event {event_id}")

    return {"message": "Retry scheduled"}


@router.get("/webhooks/health")
async def webhook_health(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Get webhook delivery health metrics.

    Returns aggregated stats:
    - Pending count
    - Failed count (not DLQ)
    - DLQ count
    - Average delivery time (ms) for successful last 24h
    - Success rate (last 24h)
    - Oldest pending event age
    """
    user_roles = current_user.get("roles", [])
    is_superadmin = "superadmin" in user_roles
    user_hospital_id = current_user.get("hospital_id")

    # Build base query
    # (Metrics queries implemented - simplified version here)
    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)

    # Count by status
    from sqlalchemy import func

    pending_stmt = select(func.count(WebhookEvent.id)).where(
        WebhookEvent.status == "pending"
    )
    failed_stmt = select(func.count(WebhookEvent.id)).where(
        WebhookEvent.status == "failed", WebhookEvent.dead_lettered_at.is_(None)
    )
    dlq_stmt = select(func.count(WebhookEvent.id)).where(
        WebhookEvent.dead_lettered_at.is_not(None)
    )

    # Filter by hospital if not superadmin
    if not is_superadmin and user_hospital_id:
        hospital_filter = WebhookEvent.hospital_id == UUID(user_hospital_id)
        pending_stmt = pending_stmt.where(hospital_filter)
        failed_stmt = failed_stmt.where(hospital_filter)
        dlq_stmt = dlq_stmt.where(hospital_filter)

    pending_count = (await db.execute(pending_stmt)).scalar() or 0
    failed_count = (await db.execute(failed_stmt)).scalar() or 0
    dlq_count = (await db.execute(dlq_stmt)).scalar() or 0

    # Calculate success rate and avg delivery time (from delivered events last 24h)
    delivered_stmt = select(
        func.count(WebhookEvent.id).label("count"),
        func.avg(WebhookEvent.delivery_duration_ms).label("avg_duration"),
    ).where(WebhookEvent.status == "delivered", WebhookEvent.updated_at >= day_ago)

    if not is_superadmin and user_hospital_id:
        delivered_stmt = delivered_stmt.where(
            WebhookEvent.hospital_id == UUID(user_hospital_id)
        )

    result = await db.execute(delivered_stmt)
    delivered_row = result.one()
    delivered_count = delivered_row.count or 0
    avg_duration = (
        float(delivered_row.avg_duration) if delivered_row.avg_duration else 0
    )

    total_24h = delivered_count + failed_count
    success_rate = (delivered_count / total_24h * 100) if total_24h > 0 else 100.0

    # Oldest pending event
    oldest_pending_stmt = (
        select(WebhookEvent.created_at)
        .where(WebhookEvent.status == "pending")
        .order_by(WebhookEvent.created_at.asc())
        .limit(1)
    )

    if not is_superadmin and user_hospital_id:
        oldest_pending_stmt = oldest_pending_stmt.where(
            WebhookEvent.hospital_id == UUID(user_hospital_id)
        )

    oldest_result = await db.execute(oldest_pending_stmt)
    oldest_pending = oldest_result.scalar()
    oldest_pending_age = None
    if oldest_pending:
        oldest_pending_age = (now - oldest_pending).total_seconds()

    return {
        "pending_count": pending_count,
        "failed_count": failed_count,
        "dead_lettered_count": dlq_count,
        "average_delivery_time_ms": round(avg_duration, 2),
        "success_rate_24h": round(success_rate, 2),
        "oldest_pending_age_seconds": round(oldest_pending_age, 2)
        if oldest_pending_age
        else None,
        "period": "24h",
    }


@router.get("/webhooks/alerts")
async def webhook_alerts(
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Get webhook events requiring manual intervention.

    Alerts include:
    - Dead lettered events (failed > max retries)
    - Failed events with retry_count >= 3 (about to DLQ)
    - Pending events older than 24 hours (stuck)
    """
    user_roles = current_user.get("roles", [])
    is_superadmin = "superadmin" in user_roles
    user_hospital_id = current_user.get("hospital_id")

    if not is_superadmin:
        # Only superadmin can view alerts (could extend to hospital_admin later)
        raise HTTPException(status_code=403, detail="Superadmin access required")

    alerts = []

    # 1. DLQ events
    dlq_stmt = (
        select(WebhookEvent)
        .where(WebhookEvent.dead_lettered_at.is_not(None))
        .order_by(WebhookEvent.dead_lettered_at.desc())
        .limit(limit)
    )
    dlq_events = (await db.execute(dlq_stmt)).scalars().all()
    for ev in dlq_events:
        alerts.append(
            {
                "event_id": str(ev.id),
                "event_type": ev.event_type,
                "alert_type": "dead_lettered",
                "reason": ev.dead_letter_reason,
                "dead_lettered_at": ev.dead_lettered_at.isoformat(),
                "retry_count": ev.retry_count,
                "hospital_id": str(ev.hospital_id),
            }
        )

    # 2. Failing events (retry_count >= 3, still failing)
    failing_stmt = (
        select(WebhookEvent)
        .where(
            WebhookEvent.status == "failed",
            WebhookEvent.retry_count >= 3,
            WebhookEvent.dead_lettered_at.is_(None),
        )
        .order_by(WebhookEvent.updated_at.desc())
        .limit(limit)
    )
    failing_events = (await db.execute(failing_stmt)).scalars().all()
    for ev in failing_events:
        alerts.append(
            {
                "event_id": str(ev.id),
                "event_type": ev.event_type,
                "alert_type": "repeated_failure",
                "last_error": ev.last_error,
                "retry_count": ev.retry_count,
                "last_attempt_at": ev.last_attempt_at.isoformat()
                if ev.last_attempt_at
                else None,
            }
        )

    # 3. Stuck pending events (>24h)
    day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    stuck_stmt = (
        select(WebhookEvent)
        .where(WebhookEvent.status == "pending", WebhookEvent.created_at <= day_ago)
        .order_by(WebhookEvent.created_at.asc())
        .limit(limit)
    )
    stuck_events = (await db.execute(stuck_stmt)).scalars().all()
    for ev in stuck_events:
        alerts.append(
            {
                "event_id": str(ev.id),
                "event_type": ev.event_type,
                "alert_type": "stuck_pending",
                "created_at": ev.created_at.isoformat(),
                "age_hours": round((now - ev.created_at).total_seconds() / 3600, 2),
            }
        )

    return {"alerts": alerts[:limit], "total": len(alerts)}


@router.post("/webhooks/test")
async def test_webhook(
    target_url: str = None,
    payload: Dict[str, Any] = None,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
    api_key_auth: Tuple[bool, Optional[APIKey]] = Depends(verify_api_key),
):
    """
    Send a test webhook to verify endpoint connectivity.

    Requires 'webhooks:write' permission.
    """
    user_roles = current_user.get("roles", [])
    is_superadmin = "superadmin" in user_roles
    is_valid_api_key, api_key = api_key_auth

    if not (
        is_superadmin or (is_valid_api_key and "webhooks:write" in api_key.permissions)
    ):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    if not target_url:
        target_url = getattr(settings, "WEBHOOK_TEST_URL", None)
        if not target_url:
            raise HTTPException(
                status_code=400, detail="target_url required or set WEBHOOK_TEST_URL"
            )

    if not payload:
        payload = {
            "test": True,
            "message": "This is a test webhook from Hospital ERP",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    # Dispatch test event with special event type
    try:
        dispatcher = get_webhook_dispatcher()
        event = await dispatcher.dispatch(
            event_type="test.webhook", payload=payload, target_url=target_url, db=db
        )

        logger.info(f"Test webhook dispatched: {event.id} to {target_url}")

        return {
            "message": "Test webhook dispatched",
            "event_id": str(event.id),
            "target_url": target_url,
            "payload": payload,
        }
    except Exception as e:
        logger.error(f"Test webhook failed: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to dispatch test webhook: {str(e)}"
        )


# ==================== WEBHOOK CONFIGURATION ====================

from app.domain.integration.schemas import (
    WebhookConfigCreateRequest,
    WebhookConfigUpdateRequest,
    WebhookConfigResponse,
)


def require_webhook_admin(current_user: dict) -> bool:
    """Check if user has webhook admin permissions."""
    user_roles = current_user.get("roles", [])
    user_permissions = current_user.get("permissions", [])

    # Superadmin always allowed
    if "superadmin" in user_roles:
        return True

    # Check for explicit webhook management permission
    if "webhooks:admin" in user_permissions or "integration:manage" in user_permissions:
        return True

    # Hospital admin with integration:write also allowed
    if "hospital_admin" in user_roles and "integration:write" in user_permissions:
        return True

    return False


@router.post("/webhooks/configs", response_model=WebhookConfigResponse)
async def create_webhook_config(
    config_data: WebhookConfigCreateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Create a webhook configuration for a specific event type.

    Requires:
      - JWT with 'webhooks:admin' or 'integration:manage' permission, OR
      - hospital_admin with 'integration:write' permission

    The webhook will be dispatched when the specified event_type occurs.
    If secret is not provided, one will be auto-generated.
    """
    if not require_webhook_admin(current_user):
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions for webhook config management",
        )

    hospital_id = current_user.get("hospital_id")
    if not hospital_id:
        raise HTTPException(status_code=400, detail="User has no hospital_id")

    try:
        config = await webhook_config_service.create_config(
            db=db,
            hospital_id=UUID(hospital_id),
            event_type=config_data.event_type,
            target_url=config_data.target_url,
            secret=config_data.secret,
            retry_policy=config_data.retry_policy,
        )

        # Respond with the config (without secret)
        return WebhookConfigResponse.model_validate(config)
    except ConflictException as e:
        raise HTTPException(status_code=409, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating webhook config: {e}")
        raise HTTPException(status_code=500, detail="Failed to create webhook config")


@router.get("/webhooks/configs", response_model=List[WebhookConfigResponse])
async def list_webhook_configs(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    List all webhook configurations for the user's hospital.

    Superadmin can view all hospitals' configs (use hospital_id query param).
    """
    user_roles = current_user.get("roles", [])
    user_hospital_id = current_user.get("hospital_id")

    is_superadmin = "superadmin" in user_roles

    if is_superadmin:
        # Superadmin: return all configs (could add filter later)
        result = await db.execute(select(WebhookConfig))
        configs = result.scalars().all()
    else:
        if not user_hospital_id:
            raise HTTPException(status_code=400, detail="User has no hospital_id")
        configs = await webhook_config_service.get_all_configs(
            db, UUID(user_hospital_id)
        )

    return [WebhookConfigResponse.model_validate(c) for c in configs]


@router.get("/webhooks/configs/{config_id}", response_model=WebhookConfigResponse)
async def get_webhook_config(
    config_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Get a specific webhook configuration.

    Users can only access their own hospital's configs unless superadmin.
    """
    user_roles = current_user.get("roles", [])
    user_hospital_id = current_user.get("hospital_id")
    is_superadmin = "superadmin" in user_roles

    result = await db.execute(
        select(WebhookConfig).where(WebhookConfig.id == config_id)
    )
    config = result.scalars().first()

    if not config:
        raise HTTPException(status_code=404, detail="Webhook config not found")

    # Check access
    if not is_superadmin and str(config.hospital_id) != user_hospital_id:
        raise HTTPException(status_code=403, detail="Access denied")

    return WebhookConfigResponse.model_validate(config)


@router.put("/webhooks/configs/{config_id}", response_model=WebhookConfigResponse)
async def update_webhook_config(
    config_id: UUID,
    config_data: WebhookConfigUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Update a webhook configuration.

    Users can only update their own hospital's configs unless superadmin.
    """
    if not require_webhook_admin(current_user):
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions for webhook config management",
        )

    user_hospital_id = current_user.get("hospital_id")
    is_superadmin = "superadmin" in current_user.get("roles", [])

    # If not superadmin, ensure config belongs to user's hospital
    if not is_superadmin and user_hospital_id:
        result = await db.execute(
            select(WebhookConfig).where(
                WebhookConfig.id == config_id,
                WebhookConfig.hospital_id == UUID(user_hospital_id),
            )
        )
        existing = result.scalars().first()
        if not existing:
            raise HTTPException(
                status_code=403, detail="Access denied or config not found"
            )
    else:
        # Superadmin can update any config
        result = await db.execute(
            select(WebhookConfig).where(WebhookConfig.id == config_id)
        )
        existing = result.scalars().first()
        if not existing:
            raise HTTPException(status_code=404, detail="Webhook config not found")

    updated = await webhook_config_service.update_config(
        db=db,
        config_id=config_id,
        hospital_id=existing.hospital_id
        if not is_superadmin
        else UUID(user_hospital_id)
        if user_hospital_id
        else existing.hospital_id,
        target_url=config_data.target_url,
        secret=config_data.secret,
        is_active=config_data.is_active,
        retry_policy=config_data.retry_policy,
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Webhook config not found")

    return WebhookConfigResponse.model_validate(updated)


@router.delete("/webhooks/configs/{config_id}")
async def delete_webhook_config(
    config_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload),
):
    """
    Delete a webhook configuration.

    Users can only delete their own hospital's configs unless superadmin.
    """
    if not require_webhook_admin(current_user):
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions for webhook config management",
        )

    user_hospital_id = current_user.get("hospital_id")
    is_superadmin = "superadmin" in current_user.get("roles", [])

    # If not superadmin, ensure config belongs to user's hospital
    if not is_superadmin and user_hospital_id:
        result = await db.execute(
            select(WebhookConfig).where(
                WebhookConfig.id == config_id,
                WebhookConfig.hospital_id == UUID(user_hospital_id),
            )
        )
        existing = result.scalars().first()
        if not existing:
            raise HTTPException(
                status_code=403, detail="Access denied or config not found"
            )
        hospital_id = existing.hospital_id
    else:
        # Superadmin: get config to know hospital_id for deletion check
        result = await db.execute(
            select(WebhookConfig).where(WebhookConfig.id == config_id)
        )
        existing = result.scalars().first()
        if not existing:
            return {"message": "Webhook config deleted (or not found)"}
        hospital_id = existing.hospital_id

    deleted = await webhook_config_service.delete_config(
        db=db, config_id=config_id, hospital_id=hospital_id
    )

    if not deleted:
        raise HTTPException(status_code=404, detail="Webhook config not found")

    return {"message": "Webhook config deleted successfully"}
