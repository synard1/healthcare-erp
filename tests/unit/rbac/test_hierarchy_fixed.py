#!/usr/bin/env python3
"""Test the fixed product hierarchy endpoint with correct format"""
import asyncio
import sys
import io
import os

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Set working directory to backend
if os.path.exists('backend'):
    os.chdir('backend')
sys.path.insert(0, '.')

async def test_hierarchy():
    try:
        print("=" * 70)
        print("TESTING PRODUCT HIERARCHY ENDPOINT - FORMAT VERIFICATION")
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

        # Test with product ID
        product_id = "e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c"
        url = f"/api/v1/products/{product_id}/hierarchy"

        print(f"\n2. Requesting: {url}")
        response = client.get(url, headers=headers)

        print(f"\n3. Response Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print("   ✓ SUCCESS! Endpoint returns data\n")

            product = data.get('product', {})
            modules = data.get('modules', [])

            print(f"   PRODUCT:")
            print(f"   - Name: {product.get('name')}")
            print(f"   - SKU: {product.get('sku')}")
            print(f"   - ID: {product.get('id')}")

            print(f"\n   MODULES (count: {len(modules)})")

            for idx, module in enumerate(modules[:3], 1):
                print(f"\n   Module {idx}:")
                print(f"   - ID: {module.get('id')}")
                print(f"   - Name: {module.get('name')}")
                print(f"   - Label: {module.get('label')}")
                print(f"   - Category: {module.get('category', 'N/A')}")
                print(f"   - Is Addon: {module.get('is_addon', False)}")

                # Check for sub_modules (frontend expects sub_modules)
                sub_modules = module.get('sub_modules', [])
                print(f"   - SubModules: {len(sub_modules)}")

                if sub_modules:
                    for sm_idx, sub in enumerate(sub_modules[:2], 1):
                        print(f"      SubModule {sm_idx}:")
                        print(f"      - ID: {sub.get('id')}")
                        print(f"      - Name: {sub.get('name')}")
                        print(f"      - Label: {sub.get('label')}")
                        features = sub.get('features', [])
                        print(f"      - Features: {len(features)}")
                        if features:
                            print(f"        - First feature: {features[0].get('name')} (tier: {features[0].get('tier_level')})")

            if len(modules) > 3:
                print(f"\n   ... and {len(modules) - 3} more modules")

            # Verify structure matches frontend expectations
            print("\n" + "=" * 70)
            print("FORMAT VERIFICATION:")
            print("=" * 70)

            errors = []

            if not product:
                errors.append("❌ Missing 'product' field")
            else:
                print("✓ Product object present")

            if not isinstance(modules, list):
                errors.append("❌ 'modules' should be an array")
            else:
                print(f"✓ modules is an array ({len(modules)} items)")

            for i, module in enumerate(modules):
                if 'sub_modules' not in module:
                    errors.append(f"❌ Module {i} missing 'sub_modules' field")
                else:
                    sub_modules = module['sub_modules']
                    if not isinstance(sub_modules, list):
                        errors.append(f"❌ Module {i} 'sub_modules' should be an array")
                    else:
                        for j, sub in enumerate(sub_modules):
                            if 'features' not in sub:
                                errors.append(f"❌ Submodule {j} in module {i} missing 'features' field")

            if errors:
                print("\nErrors found:")
                for error in errors:
                    print(f"  {error}")
                return False
            else:
                print("\n✓ All modules have 'sub_modules' arrays")
                print("✓ All submodules have 'features' arrays")
                print("✓ Structure matches frontend expectations!")

            print("\n" + "=" * 70)
            print("✓ ALL TESTS PASSED!")
            print("=" * 70)
            return True

        elif response.status_code == 403:
            print("   ✗ Forbidden (403)")
            print("   The user may not have required permissions.")
            return False
        elif response.status_code == 401:
            print("   ✗ Unauthorized (401)")
            print("   Token invalid or expired")
            return False
        else:
            print(f"   ✗ Unexpected status: {response.status_code}")
            print(f"   Response: {response.text[:500]}")
            return False

    except Exception as e:
        print(f"\n✗ FATAL ERROR: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_hierarchy())
    sys.exit(0 if success else 1)
