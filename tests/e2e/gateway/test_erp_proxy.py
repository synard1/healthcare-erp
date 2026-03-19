#!/usr/bin/env python
"""Test ERP inventory proxy endpoints via HTTP."""
import asyncio
import sys
import os
from uuid import UUID

sys.path.insert(0, '.')

from app.core.config import settings
from app.core.security import create_access_token
from datetime import timedelta, timezone
import httpx

async def test():
    # Generate a valid JWT token with hospital_admin role
    token = create_access_token(
        subject='test-admin@hospital.local',
        hospital_id=UUID('a1b2c3d4-e5f6-7890-abcd-ef1234567890'),
        roles=['hospital_admin'],
        permissions=['inventory:items:read'],
        expires_delta=timedelta(minutes=15)
    )
    print(f"Token: {token[:60]}...")

    base_url = "http://localhost:8002"
    headers = {"Authorization": f"Bearer {token}"}

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # Test 1: Health check
            print("\nTest 1: Inventory health endpoint")
            resp = await client.get(f"{base_url}/api/v1/inventory/health")
            print(f"  Status: {resp.status_code}")
            if resp.status_code < 300:
                print(f"  Body: {resp.json()}")
            else:
                print(f"  Error: {resp.text}")

            # Test 2: Items list
            print("\nTest 2: Items list endpoint")
            params = {
                "hospital_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "limit": 5,
                "skip": 0
            }
            resp = await client.get(f"{base_url}/api/v1/inventory/items", params=params, headers=headers)
            print(f"  Status: {resp.status_code}")
            if resp.status_code < 300:
                data = resp.json()
                print(f"  Got {len(data)} items")
                if data:
                    print(f"  First: {data[0]}")
            else:
                print(f"  Error: {resp.text}")

            # Test 3: Low stock alerts
            print("\nTest 3: Low stock alerts endpoint")
            resp = await client.get(f"{base_url}/api/v1/inventory/low-stock", headers=headers)
            print(f"  Status: {resp.status_code}")
            if resp.status_code < 300:
                alerts = resp.json()
                print(f"  Got {len(alerts)} alerts")
            else:
                print(f"  Error: {resp.text}")

        except Exception as e:
            print(f"Test failed: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
