#!/usr/bin/env python3
"""Test the /products/{productId}/plans endpoint"""
import asyncio
import sys
import os

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

backend_dir = 'backend'
if os.path.exists(backend_dir):
    os.chdir(backend_dir)
sys.path.insert(0, '.')

async def test():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.config import settings
    from jose import jwt
    from datetime import datetime, timezone, timedelta

    client = TestClient(app)

    # Generate superadmin token
    user_id = "00000000-0000-0000-0000-000000000001"
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": "superadmin@test.com",
        "roles": ["superadmin"],
        "app_metadata": {"roles": ["superadmin"]},
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=1)).timestamp()),
    }
    token = jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm='HS256')
    headers = {"Authorization": f"Bearer {token}"}

    product_id = "e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c"
    url = f"/api/v1/products/{product_id}/plans"

    print("="*60)
    print("TESTING PRODUCT PLANS ENDPOINT")
    print("="*60)
    print(f"\nRequest: GET {url}")

    response = client.get(url, headers=headers)

    print(f"\nStatus: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ SUCCESS! Got {len(data)} plans")

        if data:
            print("\nFirst plan:")
            plan = data[0]
            print(f"  - ID: {plan.get('id')}")
            print(f"  - Name: {plan.get('name')}")
            print(f"  - Tier: {plan.get('tier_level')}")
            print(f"  - Monthly: {plan.get('price_monthly')}")
            print(f"  - Yearly: {plan.get('price_yearly')}")
            print(f"  - plan_modules count: {len(plan.get('plan_modules', []))}")
        else:
            print("\n⚠️ No plans found for this product")

        print("\n" + "="*60)
        print("✅ ENDPOINT WORKING!")
        print("="*60)
        return True

    else:
        print(f"\n❌ FAILED: {response.text[:300]}")
        print("\nPossible causes:")
        print("1. product_plans table doesn't exist in Supabase")
        print("2. No data seeded for this product")
        print("3. Permission issues")
        return False

if __name__ == "__main__":
    try:
        success = asyncio.run(test())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
