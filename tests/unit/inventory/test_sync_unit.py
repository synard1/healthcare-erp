"""
Unit test for vendor and location sync using TestClient.
"""
import sys
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from app.main import app
from uuid import uuid4

client = TestClient(app)

def test_vendor_sync():
    print("\n" + "=" * 60)
    print("Testing Vendor Sync Endpoint")
    print("=" * 60)

    hospital_id = str(uuid4())

    vendor_data = {
        "hospital_id": hospital_id,
        "code": "V001",
        "name": "PT Medika Utama",
        "contact_name": "Budi Santoso",
        "contact_email": "budi@medika.co.id",
        "phone": "+62-21-555-0123",
        "tax_id": "01.234.567.8-901.000",
        "payment_terms": "Net 30",
        "lead_time_days": 7,
        "address": "Jl. Sudirman No. 123, Jakarta",
        "notes": "Preferred vendor for medical supplies",
        "is_active": True
    }

    headers = {"X-API-Key": "erp-sync-secret-key-2026"}

    response = client.post("/api/v1/vendors/sync/inventory", json=vendor_data, headers=headers)
    print(f"Status Code: {response.status_code}")

    if response.status_code == 202:
        result = response.json()
        print(f"Response: {result}")
        print("[PASS] Vendor sync endpoint working")
        return True
    else:
        print(f"[FAIL] Vendor sync failed: {response.text}")
        return False

def test_location_sync():
    print("\n" + "=" * 60)
    print("Testing Location Sync Endpoint")
    print("=" * 60)

    hospital_id = str(uuid4())
    location_id = str(uuid4())

    location_data = {
        "location_id": location_id,
        "hospital_id": hospital_id,
        "parent_location_id": None,
        "location_type": "warehouse",
        "code": "WH-01",
        "name": "Main Warehouse",
        "description": "Primary storage for medical supplies",
        "room": "Gedang A Lantai 1",
        "floor": 1,
        "is_active": True
    }

    headers = {"X-API-Key": "erp-sync-secret-key-2026"}

    response = client.post("/api/v1/rooms/sync/inventory", json=location_data, headers=headers)
    print(f"Status Code: {response.status_code}")

    if response.status_code == 202:
        result = response.json()
        print(f"Response: {result}")
        print("[PASS] Location sync endpoint working")
        return True
    else:
        print(f"[FAIL] Location sync failed: {response.text}")
        return False

def test_bulk_sync():
    print("\n" + "=" * 60)
    print("Testing Bulk Sync Endpoints")
    print("=" * 60)

    hospital_id = str(uuid4())

    vendors_bulk = [
        {
            "hospital_id": hospital_id,
            "code": "V002",
            "name": "Sejahtera Medical",
            "contact_name": "Siti Aminah",
            "contact_email": "siti@sejahtera.co.id",
            "phone": "+62-21-555-0124",
            "is_active": True
        },
        {
            "hospital_id": hospital_id,
            "code": "V003",
            "name": "Rumah Sakit Harapan",
            "contact_name": "Dr. Ahmad",
            "contact_email": "ahmad@harapan.co.id",
            "is_active": True
        }
    ]

    headers = {"X-API-Key": "erp-sync-secret-key-2026"}

    response = client.post("/api/v1/vendors/sync/bulk", json=vendors_bulk, headers=headers)
    print(f"Bulk Vendor Sync Status: {response.status_code}")

    if response.status_code == 200:
        result = response.json()
        print(f"Response: {result}")
        print("[PASS] Bulk vendor sync working")
        return True
    else:
        print(f"[FAIL] Bulk vendor sync failed: {response.text}")
        return False

if __name__ == "__main__":
    print("Starting sync endpoint tests...")

    results = []
    results.append(test_vendor_sync())
    results.append(test_location_sync())
    results.append(test_bulk_sync())

    print("\n" + "=" * 60)
    if all(results):
        print("ALL TESTS PASSED!")
        print("=" * 60)
        sys.exit(0)
    else:
        print("SOME TESTS FAILED")
        print("=" * 60)
        sys.exit(1)
