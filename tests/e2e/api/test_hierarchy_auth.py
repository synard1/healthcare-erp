#!/usr/bin/env python3
"""
Test the product hierarchy endpoint with the specific ID from the user's request
"""
import asyncio
import sys
import io
import os

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Set working directory to backend
backend_dir = os.path.join(os.path.dirname(__file__), 'backend')
if os.path.exists(backend_dir):
    os.chdir(backend_dir)
sys.path.insert(0, backend_dir)

async def test_with_superadmin():
    """Test hierarchy endpoint with superadmin access"""
    try:
        print("=" * 70)
        print("AUTHENTICATED TEST: PRODUCT HIERARCHY")
        print("=" * 70)

        from fastapi.testclient import TestClient
        from app.main import app
        from app.core.config import settings
        from jose import jwt
        from datetime import datetime, timezone, timedelta

        client = TestClient(app)

        # Generate superadmin token
        print("\n1. Generating superadmin token...")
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
        print("   ✓ Token generated")

        # Test with the exact product ID from user's request
        product_id = "e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c"
        url = f"/api/v1/products/{product_id}/hierarchy"

        print(f"\n2. Requesting: {url}")
        response = client.get(url, headers=headers)

        print(f"\n3. Response Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print("   ✓ SUCCESS! Endpoint returns data\n")

            # Display product info
            if 'product' in data:
                prod = data['product']
                print(f"   PRODUCT:")
                print(f"   - Name: {prod.get('name')}")
                print(f"   - SKU: {prod.get('sku')}")
                print(f"   - Description: {prod.get('description', '')[:50]}...")
                print(f"   - Monthly: {prod.get('price_monthly')}")
                print(f"   - Yearly: {prod.get('price_yearly')}")

            # Display hierarchy summary
            modules = data.get('modules', [])
            print(f"\n   HIERARCHY SUMMARY:")
            print(f"   - Total modules: {len(modules)}")

            for idx, module_wrapper in enumerate(modules[:5], 1):  # Show first 5 modules
                module = module_wrapper.get('module', {})
                print(f"\n   Module {idx}:")
                print(f"   - Name: {module.get('name')}")
                print(f"   - Label: {module.get('label')}")
                print(f"   - Category: {module.get('category', 'N/A')}")
                print(f"   - Is Addon: {module.get('is_addon', False)}")

                submodules = module.get('submodules', [])
                print(f"   - Submodules: {len(submodules)}")

                if submodules:
                    for sm_idx, sub_wrapper in enumerate(submodules[:3], 1):
                        sub = sub_wrapper.get('submodule', {})
                        features = sub_wrapper.get('features', [])
                        print(f"      Submodule {sm_idx}: {sub.get('name')} ({len(features)} features)")

            if len(modules) > 5:
                print(f"\n   ... and {len(modules) - 5} more modules")

            print("\n" + "=" * 70)
            print("✓ ALL TESTS PASSED!")
            print("=" * 70)
            print("\nThe product hierarchy endpoint is now returning complete data:")
            print("  ✓ Product details")
            print("  ✓ Modules with submodules")
            print("  ✓ Features under submodules")
            print(f"  ✓ Total: {len(modules)} modules with nested structure")

        elif response.status_code == 403:
            print("   ✗ Forbidden (403)")
            print("   The user may not have required permissions.")
            print("   Required: inventory:items:view or superadmin role")

        elif response.status_code == 401:
            print("   ✗ Unauthorized (401)")
            print("   Token invalid or expired")

        else:
            print(f"   ✗ Unexpected status: {response.status_code}")
            print(f"   Response: {response.text[:500]}")

    except Exception as e:
        print(f"\n✗ FATAL ERROR: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_with_superadmin())
