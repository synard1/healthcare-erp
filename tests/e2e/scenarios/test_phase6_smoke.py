#!/usr/bin/env python
"""
Phase 6 Smoke Tests
Quick validation that Phase 6 components work correctly.
"""
import asyncio
import sys
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session_maker
from app.domain.integration.services import api_key_service
from app.core.config import settings

async def test_api_key_lifecycle():
    """Test API key creation, verification, and revocation."""
    print("\n=== Testing API Key Lifecycle ===")

    async_session_factory = get_async_session_maker()
    async with async_session_factory() as db:
        # Get a hospital
        from app.domain.tenants.services import hospital_service
        hospitals = await hospital_service.list_hospitals(db)
        if not hospitals:
            print("Skipped: No hospitals in database")
            return True

        hospital = hospitals[0]
        print(f"Using hospital: {hospital.code} ({hospital.id})")

        # Get a user
        from app.domain.users.services import user_service
        users = await user_service.list_users(db, hospital_id=hospital.id, limit=1)
        if not users:
            print("Skipped: No users in database")
            return True

        user = users[0]
        print(f"Using user: {user.email} ({user.id})")

        # 1. Create API key
        api_key, plaintext = await api_key_service.create_key(
            db=db,
            name="Test Key",
            hospital_id=hospital.id,
            permissions=["licenses:validate", "webhooks:read", "sso:read"],
            created_by=user.id,
            expires_days=30
        )
        await db.commit()
        print(f"Created API key: {api_key.id}")
        print(f"Plaintext key: {plaintext}")

        # 2. Verify key
        verified = await api_key_service.verify_key_by_prefix(db, plaintext)
        assert verified is not None, "Key verification failed"
        print(f"Verified key: {verified.id}")

        # 3. Check permissions
        valid, key = await api_key_service.validate_key_for_permission(
            db, plaintext, "licenses:validate"
        )
        assert valid, "Permission check failed"
        print(f"Permission check passed: licenses:validate")

        # 4. Revoke key
        await api_key_service.revoke_key(db, api_key.id)
        await db.commit()
        verified_after = await api_key_service.verify_key_by_prefix(db, plaintext)
        assert verified_after is None, "Revocation failed"
        print(f"Key revoked successfully")

        print("API Key lifecycle: PASS\n")
        return True


async def test_integration_endpoints():
    """Test that integration endpoints are registered."""
    print("=== Testing Integration Endpoints ===")

    from app.main import app
    from app.domain.integration.router import router as integration_router

    expected_routes = [
        "/licenses/validate",
        "/webhooks/events",
        "/webhooks/events/{event_id}",
        "/webhooks/events/{event_id}/retry",
        "/webhooks/health",
        "/webhooks/alerts",
        "/webhooks/test"
    ]

    actual_routes = [route.path for route in integration_router.routes]

    for route in expected_routes:
        assert route in actual_routes, f"Route {route} missing"
        print(f"Found route: {route}")

    # Check that routes are included in main app
    main_routes = [route.path for route in app.routes]
    for route in expected_routes:
        full_path = f"{settings.API_V1_STR}/integration{route}"
        assert full_path in main_routes, f"Route {full_path} not in main app"
        print(f"Registered in main app: {full_path}")

    print("Integration endpoints: PASS\n")
    return True


async def test_webhook_model():
    """Test WebhookEvent model with new tracking fields."""
    print("=== Testing WebhookEvent Model ===")

    from app.core.webhooks.models import WebhookEvent
    from datetime import datetime, timezone

    event = WebhookEvent(
        event_type="test.smoke",
        hospital_id=uuid4(),
        payload={"test": True},
        target_url="https://example.com/webhook",
        event_id=str(uuid4())
    )

    # Test new methods
    event.mark_attempt_start()
    assert event.first_attempt_at is not None, "first_attempt_at not set"
    assert event.status == "processing", "Status not set to processing"
    print("mark_attempt_start: OK")

    event.mark_success(123)
    assert event.status == "delivered", "Status not set to delivered"
    assert event.delivery_duration_ms == 123, "Duration not set"
    print("mark_success: OK")

    # Test failure with retry
    event2 = WebhookEvent(
        event_type="test.retry",
        hospital_id=uuid4(),
        payload={"test": True},
        target_url="https://example.com/fail",
        event_id=str(uuid4()),
        max_retries=3
    )
    event2.mark_attempt_start()
    event2.mark_failure("Test error")
    assert event2.status == "failed", "Status not failed"
    assert event2.last_error == "Test error", "Error not recorded"
    print("mark_failure: OK")

    # Test retry scheduling
    event2.retry_count = 0  # Reset
    event2.mark_retry_scheduled(datetime.now(timezone.utc) + event2.next_retry_delay)
    assert event2.retry_count == 1, "Retry count not incremented"
    assert event2.next_retry_at is not None, "next_retry_at not set"
    print("mark_retry_scheduled: OK")

    print("WebhookEvent model: PASS\n")
    return True


async def test_rate_limiter():
    """Test TenantRateLimiter."""
    print("=== Testing TenantRateLimiter ===")

    from app.core.rate_limiter import tenant_rate_limiter
    from fastapi import Request
    from starlette.testclient import TestClient

    # Create a mock request
    client = TestClient(app=None)
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/test",
        "headers": [(b"x-forwarded-for", b"192.168.1.100")],
    }
    request = Request(scope)

    # Test key generation
    from uuid import UUID
    hospital_id = UUID("12345678-1234-1234-1234-123456789012")
    key = tenant_rate_limiter._get_tenant_key(hospital_id, request)
    assert key == f"tenant:{hospital_id}:192.168.1.100", f"Unexpected key: {key}"
    print(f"Tenant key: {key}")

    # Test IP-only key
    ip_key = tenant_rate_limiter._get_tenant_key(None, request)
    assert ip_key == "ip:192.168.1.100", f"Unexpected IP key: {ip_key}"
    print(f"IP key: {ip_key}")

    print("TenantRateLimiter: PASS\n")
    return True


async def main():
    """Run all smoke tests."""
    print("=" * 60)
    print("PHASE 6 SMOKE TESTS")
    print("=" * 60)

    results = []

    try:
        # Import app to initialize
        from app.main import app
        print("App initialization: OK")
    except Exception as e:
        print(f"App initialization: FAIL - {e}")
        return 1

    tests = [
        test_integration_endpoints,
        test_webhook_model,
        test_rate_limiter,
        test_api_key_lifecycle,
    ]

    for test in tests:
        try:
            result = await test()
            results.append(result)
        except Exception as e:
            print(f"{test.__name__}: FAIL - {e}")
            import traceback
            traceback.print_exc()
            results.append(False)

    print("=" * 60)
    print(f"SUMMARY: {sum(results)}/{len(results)} tests passed")
    print("=" * 60)

    if all(results):
        print("\nAll Phase 6 smoke tests passed!")
        return 0
    else:
        print("\nSome tests failed. Review output above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
