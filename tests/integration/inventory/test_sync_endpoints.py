"""
Test script to verify vendor and location sync endpoints from inventory.
"""
import asyncio
import httpx
from app.core.config import settings
from uuid import uuid4

async def test_sync_endpoints():
    """Test the sync endpoints with sample data."""

    # Create a test hospital_id (use same as inventory system)
    hospital_id = uuid4()

    print("=" * 60)
    print("Testing Vendor Sync Endpoint")
    print("=" * 60)

    async with httpx.AsyncClient() as client:
        # Test vendor sync
        vendor_data = {
            "hospital_id": str(hospital_id),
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

        headers = {"X-API-Key": settings.HOSPITAL_ERP_API_KEY}

        response = await client.post(
            "http://localhost:8000/api/v1/vendors/sync/inventory",
            json=vendor_data,
            headers=headers
        )

        print(f"Status: {response.status_code}")
        if response.status_code == 202:
            result = response.json()
            print(f"Result: {result}")
            print("[PASS] Vendor sync endpoint working")
        else:
            print(f"[FAIL] Vendor sync failed: {response.text}")
            return False

    print("\n" + "=" * 60)
    print("Testing Location Sync Endpoint")
    print("=" * 60)

    async with httpx.AsyncClient() as client:
        # Test location sync
        location_data = {
            "location_id": str(uuid4()),
            "hospital_id": str(hospital_id),
            "parent_location_id": None,
            "location_type": "warehouse",
            "code": "WH-01",
            "name": "Main Warehouse",
            "description": "Primary storage for medical supplies",
            "room": "Gedang A Lantai 1",
            "floor": 1,
            "is_active": True
        }

        response = await client.post(
            "http://localhost:8000/api/v1/rooms/sync/inventory",
            json=location_data,
            headers=headers
        )

        print(f"Status: {response.status_code}")
        if response.status_code == 202:
            result = response.json()
            print(f"Result: {result}")
            print("[PASS] Location sync endpoint working")
        else:
            print(f"[FAIL] Location sync failed: {response.text}")
            return False

    print("\n" + "=" * 60)
    print("Testing Bulk Sync Endpoints")
    print("=" * 60)

    async with httpx.AsyncClient() as client:
        # Test bulk vendor sync
        vendors_bulk = [
            vendor_data,
            {
                "hospital_id": str(hospital_id),
                "code": "V002",
                "name": "Sejahtera Medical",
                "contact_name": "Siti Aminah",
                "contact_email": "siti@sejahtera.co.id",
                "phone": "+62-21-555-0124",
                "is_active": True
            }
        ]

        response = await client.post(
            "http://localhost:8000/api/v1/vendors/sync/bulk",
            json=vendors_bulk,
            headers=headers
        )

        print(f"Bulk Vendor Sync Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"Result: {result}")
            print("[PASS] Bulk vendor sync working")
        else:
            print(f"[FAIL] Bulk vendor sync failed: {response.text}")

    print("\n" + "=" * 60)
    print("All Sync Tests Completed!")
    print("=" * 60)
    return True

if __name__ == "__main__":
    asyncio.run(test_sync_endpoints())
