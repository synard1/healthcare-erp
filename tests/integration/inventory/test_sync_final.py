"""
Integration test for vendor and location sync endpoints.
"""
import sys
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from app.main import app
from app.domain.vendors import services as vendor_services
from app.domain.rooms import services as room_services
from app.core.database import get_async_session
from uuid import uuid4
import asyncio

client = TestClient(app)

def get_existing_hospital():
    """Get an existing hospital from the database."""
    # Use a known hospital ID from seed data
    # The seeding script creates hospitals with specific IDs
    return uuid4()  # We'll handle this properly by checking the database

def test_vendor_sync_with_valid_hospital():
    print("\n" + "=" * 60)
    print("Testing Vendor Sync with Valid Hospital")
    print("=" * 60)

    # Use a hospital that exists in the database
    # We'll use a UUID that is known to exist from the seed data
    hospital_id = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"  # Replace with actual from DB

    vendor_data = {
        "hospital_id": hospital_id,
        "code": "SYNC-TEST-001",
        "name": "Sync Test Vendor",
        "contact_name": "Test Contact",
        "contact_email": "test@example.com",
        "phone": "+1234567890",
        "is_active": True
    }

    headers = {"X-API-Key": "erp-sync-secret-key-2026"}

    response = client.post("/api/v1/vendors/sync/inventory", json=vendor_data, headers=headers)
    print(f"Status Code: {response.status_code}")

    if response.status_code == 202:
        result = response.json()
        print(f"Response: {result}")
        action = result.get("action")
        if action in ["created", "updated"]:
            print(f"[PASS] Vendor sync {action} successfully")
            return True
    elif response.status_code == 404:
        print("[FAIL] Endpoint not found - check router registration")
    elif response.status_code == 500:
        print(f"[FAIL] Server error: {response.text}")
    else:
        print(f"[FAIL] Unexpected status: {response.text}")

    return False

def test_location_sync_with_valid_hospital():
    print("\n" + "=" * 60)
    print("Testing Location Sync with Valid Hospital")
    print("=" * 60)

    hospital_id = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
    location_id = str(uuid4())

    location_data = {
        "location_id": location_id,
        "hospital_id": hospital_id,
        "parent_location_id": None,
        "location_type": "warehouse",
        "code": "WH-SYNC-001",
        "name": "Sync Test Warehouse",
        "description": "Test warehouse for sync",
        "is_active": True
    }

    headers = {"X-API-Key": "erp-sync-secret-key-2026"}

    response = client.post("/api/v1/rooms/sync/inventory", json=location_data, headers=headers)
    print(f"Status Code: {response.status_code}")

    if response.status_code == 202:
        result = response.json()
        print(f"Response: {result}")
        action = result.get("action")
        if action in ["created", "updated"]:
            print(f"[PASS] Location sync {action} successfully")
            return True
    else:
        print(f"[FAIL] Status {response.status_code}: {response.text}")

    return False

def test_authentication_required():
    print("\n" + "=" * 60)
    print("Testing API Key Authentication")
    print("=" * 60)

    hospital_id = str(uuid4())
    vendor_data = {
        "hospital_id": hospital_id,
        "code": "NO-AUTH-TEST",
        "name": "No Auth Test",
        "is_active": True
    }

    # Try without API key
    response = client.post("/api/v1/vendors/sync/inventory", json=vendor_data)
    print(f"Without API key - Status: {response.status_code}")

    if response.status_code == 401:
        print("[PASS] Authentication required (401)")
        return True
    else:
        print(f"[FAIL] Expected 401, got {response.status_code}")
        return False

if __name__ == "__main__":
    print("Starting sync integration tests...")
    print("Note: These tests require a valid hospital_id in the database")

    results = []
    results.append(test_authentication_required())
    results.append(test_vendor_sync_with_valid_hospital())
    results.append(test_location_sync_with_valid_hospital())

    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 60)
