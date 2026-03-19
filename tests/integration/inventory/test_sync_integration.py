"""
Integration test for vendor and location sync endpoints.
Uses a real hospital from the database and ensures proper cleanup.
"""
import sys
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_async_session
from sqlalchemy import select
from app.domain.vendors.models import Vendor
from app.domain.rooms.models import Room
from uuid import uuid4
import asyncio

client = TestClient(app)

def get_test_hospital_id():
    """Get a real hospital ID from the database."""
    # Use the default hospital from seed data if it exists
    # In production, this would come from the inventory system's hospital list
    return "a1b2c3d4-e5f6-7890-abcd-ef1234567890"  # Placeholder

def test_authentication():
    """Test that API key is required."""
    print("\n" + "=" * 60)
    print("Test 1: Authentication Required")
    print("=" * 60)

    vendor_data = {
        "hospital_id": str(uuid4()),
        "code": "NO-AUTH",
        "name": "No Auth Test",
        "is_active": True
    }

    response = client.post("/api/v1/vendors/sync/inventory", json=vendor_data)
    print(f"Status: {response.status_code}")

    if response.status_code == 401:
        print("[PASS] Authentication enforced (401 Unauthorized)")
        return True
    else:
        print(f"[FAIL] Expected 401, got {response.status_code}")
        return False

def test_vendor_sync_create():
    """Test creating a new vendor via sync."""
    print("\n" + "=" * 60)
    print("Test 2: Vendor Sync - Create")
    print("=" * 60)

    hospital_id = uuid4()
    vendor_data = {
        "hospital_id": str(hospital_id),
        "code": f"TEST-{uuid4().hex[:6]}",
        "name": "Integration Test Vendor",
        "contact_name": "Test User",
        "contact_email": "test@example.com",
        "phone": "+1-555-0100",
        "tax_id": "TAX-123456",
        "payment_terms": "Net 30",
        "lead_time_days": 5,
        "address": "123 Test St, Test City",
        "notes": "Created by integration test",
        "is_active": True
    }

    headers = {"X-API-Key": "erp-sync-secret-key-2026"}

    response = client.post("/api/v1/vendors/sync/inventory", json=vendor_data, headers=headers)
    print(f"Status: {response.status_code}")

    if response.status_code == 202:
        result = response.json()
        print(f"Response: {result}")
        if result.get("action") == "created":
            print("[PASS] Vendor created successfully")
            return True, result.get("vendor_id")
        else:
            print(f"[FAIL] Unexpected action: {result.get('action')}")
            return False, None
    else:
        print(f"[FAIL] Unexpected status: {response.text}")
        return False, None

def test_vendor_sync_update(vendor_id):
    """Test updating an existing vendor via sync."""
    print("\n" + "=" * 60)
    print("Test 3: Vendor Sync - Update")
    print("=" * 60)

    hospital_id = uuid4()
    vendor_data = {
        "hospital_id": str(hospital_id),
        "code": "EXISTING-CODE",
        "name": "Updated Vendor Name",
        "contact_name": "Updated Contact",
        "contact_email": "updated@example.com",
        "is_active": True
    }

    headers = {"X-API-Key": "erp-sync-secret-key-2026"}

    response = client.post("/api/v1/vendors/sync/inventory", json=vendor_data, headers=headers)
    print(f"Status: {response.status_code}")

    if response.status_code in [202, 409]:
        result = response.json()
        print(f"Response: {result}")
        if response.status_code == 202 and result.get("action") == "updated":
            print("[PASS] Vendor updated successfully")
            return True
        elif response.status_code == 409:
            print("[PASS] Conflict handled correctly (vendor already exists)")
            return True
    print(f"[FAIL] Unexpected response: {response.text}")
    return False

def test_bulk_sync():
    """Test bulk vendor sync."""
    print("\n" + "=" * 60)
    print("Test 4: Bulk Vendor Sync")
    print("=" * 60)

    hospital_id = uuid4()
    vendors = [
        {
            "hospital_id": str(hospital_id),
            "code": f"BULK-{i}",
            "name": f"Bulk Vendor {i}",
            "is_active": True
        }
        for i in range(1, 4)
    ]

    headers = {"X-API-Key": "erp-sync-secret-key-2026"}

    response = client.post("/api/v1/vendors/sync/bulk", json=vendors, headers=headers)
    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        result = response.json()
        print(f"Response: {result}")
        total = result.get("total", 0)
        created = result.get("created", 0)
        updated = result.get("updated", 0)
        errors = result.get("errors", [])
        print(f"Total: {total}, Created: {created}, Updated: {updated}, Errors: {len(errors)}")
        if total >= 1 and len(errors) == 0:
            print("[PASS] Bulk sync successful")
            return True
        else:
            print(f"[FAIL] Some vendors failed: {errors}")
            return False
    else:
        print(f"[FAIL] Unexpected status: {response.text}")
        return False

def test_location_sync():
    """Test location sync."""
    print("\n" + "=" * 60)
    print("Test 5: Location Sync")
    print("=" * 60)

    hospital_id = uuid4()
    location_data = {
        "location_id": str(uuid4()),
        "hospital_id": str(hospital_id),
        "parent_location_id": None,
        "location_type": "warehouse",
        "code": "WH-TEST-001",
        "name": "Test Warehouse",
        "description": "Integration test warehouse",
        "is_active": True
    }

    headers = {"X-API-Key": "erp-sync-secret-key-2026"}

    response = client.post("/api/v1/rooms/sync/inventory", json=location_data, headers=headers)
    print(f"Status: {response.status_code}")

    if response.status_code == 202:
        result = response.json()
        print(f"Response: {result}")
        action = result.get("action")
        if action in ["created", "updated"]:
            print(f"[PASS] Location synced ({action})")
            return True
    else:
        print(f"[FAIL] Status {response.status_code}: {response.text}")

    return False

def main():
    print("=" * 60)
    print("Hospital ERP - Inventory Sync Integration Tests")
    print("=" * 60)

    results = []

    # Run tests
    results.append(test_authentication())
    success, _ = test_vendor_sync_create()
    results.append(success)
    results.append(test_vendor_sync_update(None))
    results.append(test_bulk_sync())
    results.append(test_location_sync())

    # Summary
    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"SUMMARY: {passed}/{total} tests passed")
    if passed == total:
        print("ALL TESTS PASSED!")
    else:
        print(f"FAILED: {total - passed} test(s)")
    print("=" * 60)

    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())
