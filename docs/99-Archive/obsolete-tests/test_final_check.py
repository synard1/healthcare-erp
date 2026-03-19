#!/usr/bin/env python3
"""One-off test to verify endpoints work"""
import asyncio
import httpx
import os
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Get absolute paths
script_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(script_dir, 'backend')
sys.path.insert(0, backend_dir)

async def test():
    from app.core.config import settings
    from jose import jwt
    from datetime import datetime, timezone, timedelta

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

    print("="*60)
    print("FINAL VERIFICATION TEST")
    print("="*60)

    async with httpx.AsyncClient() as client:
        # Test 1: Hierarchy
        print("\n1. GET /api/v1/products/{product_id}/hierarchy")
        try:
            response = await client.get(
                f"http://localhost:8000/api/v1/products/{product_id}/hierarchy",
                headers=headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                modules = data.get('modules', [])
                print(f"   ✓ Returns {len(modules)} modules")
                if len(modules) > 0:
                    sub_mods = modules[0].get('sub_modules', [])
                    print(f"   ✓ First module has {len(sub_mods)} sub_modules")
                    if len(sub_mods) > 0:
                        feats = sub_mods[0].get('features', [])
                        print(f"   ✓ First sub_module has {len(feats)} features")
                        print(f"   ✓ Structure correct: sub_modules + features")
            else:
                print(f"   ✗ Failed: {response.text[:200]}")
                return False
        except Exception as e:
            print(f"   ✗ Error: {e}")
            return False

        # Test 2: Plans endpoint
        print("\n2. GET /api/v1/products/{product_id}/plans")
        try:
            response = await client.get(
                f"http://localhost:8000/api/v1/products/{product_id}/plans",
                headers=headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                plans = response.json()
                print(f"   ✓ Returns {len(plans)} plans")
                if len(plans) > 0:
                    plan = plans[0]
                    has_plan_modules = 'plan_modules' in plan
                    print(f"   ✓ Has plan_modules: {has_plan_modules}")
                    print(f"   ✓ Sample: {plan['name']} (Tier {plan['tier_level']})")
            else:
                print(f"   ✗ Failed: {response.text[:200]}")
                return False
        except Exception as e:
            print(f"   ✗ Error: {e}")
            return False

        # Test 3: Tenants endpoint with admin token
        print("\n3. GET /api/v1/tenants/{hospital_id} (as hospital_admin)")
        admin_token_path = os.path.join(script_dir, 'test_token_admin.txt')
        with open(admin_token_path, 'r') as f:
            admin_token = f.read().strip()
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        try:
            response = await client.get(
                "http://localhost:8000/api/v1/tenants/209b7ef8-8ede-43ce-8a9d-ae503ccc20ac",
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                hospital = response.json()
                print(f"   ✓ Hospital: {hospital.get('name')}")
                print(f"   ✓ Hospital admin can access own hospital")
            else:
                print(f"   ✗ Failed: {response.text[:200]}")
                return False
        except Exception as e:
            print(f"   ✗ Error: {e}")
            return False

    print("\n" + "="*60)
    print("✅ ALL ENDPOINTS WORKING CORRECTLY!")
    print("="*60)
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(test())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ FATAL: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
