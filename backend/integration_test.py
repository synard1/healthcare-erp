#!/usr/bin/env python
"""Test the inventory integration end-to-end."""
import asyncio
import sys
import os
from uuid import UUID

sys.path.insert(0, '.')

# Set up proper environment
os.environ['SUPABASE_JWT_SECRET'] = "gc+Ys8OtbVdBccbPvKLW8t8LxaRasTxW5UdVjWFDtg9LUsYkc3PDhEy60M+qDX+rDWA/UrXCxRCLey0cMxdZgg=="
os.environ['INVENTORY_API_URL'] = "http://localhost:8000"

from app.core.config import settings
from app.core.clients.inventory_client import InventoryClient
from datetime import datetime, timedelta, timezone
from jose import jwt

# Generate a proper JWT using the same secret
def create_test_token():
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=15)
    payload = {
        "exp": expire,
        "iat": now,
        "sub": "test-admin@hospital.local",
        "hospital_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "roles": ["hospital_admin"],
        "permissions": ["inventory:items:read"],
        "hospital_features": {}
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm=settings.ALGORITHM)

async def test():
    token = create_test_token()
    print(f"Test token generated: {token[:50]}...")

    # Test inventory client directly
    client = InventoryClient()
    try:
        print("\n1. Testing inventory API health...")
        health = await client.health_check()
        print(f"   Health status: {health}")

        if health.get('status') != 'healthy':
            print("   ERROR: Inventory API not healthy")
            return

        print("\n2. Testing get_items() with valid hospital_id and JWT...")
        items = await client.get_items(
            hospital_id=UUID('a1b2c3d4-e5f6-7890-abcd-ef1234567890'),
            jwt_token=token,
            page=1,
            page_size=2
        )
        print(f"   [OK] Got {len(items)} items")
        if items:
            print(f"   First item: {items[0].get('name')} (SKU: {items[0].get('sku')})")
    except Exception as e:
        print(f"   [ERROR] {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(test())
