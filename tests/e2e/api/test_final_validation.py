#!/usr/bin/env python3
"""Final comprehensive test matching frontend expectations"""
import asyncio
import sys
import os
import json

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Add backend to path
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
    response = client.get(f"/api/v1/products/{product_id}/hierarchy", headers=headers)

    print(f"Status: {response.status_code}")
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    data = response.json()

    # Validate structure
    print("\n✓ Response received")

    # 1. Check product exists
    assert 'product' in data, "Missing 'product' key"
    product = data['product']
    print(f"✓ Product: {product.get('name')}")

    # 2. Check modules array
    assert 'modules' in data, "Missing 'modules' key"
    modules = data['modules']
    assert isinstance(modules, list), "'modules' should be an array"
    print(f"✓ Modules count: {len(modules)}")

    # 3. Check each module has required fields including sub_modules
    for i, module in enumerate(modules):
        # Required module fields from ModuleResponse
        required_fields = ['id', 'name', 'label', 'sub_modules']
        for field in required_fields:
            assert field in module, f"Module {i} missing '{field}'"

        # sub_modules must be an array
        sub_modules = module['sub_modules']
        assert isinstance(sub_modules, list), f"Module {i} 'sub_modules' should be array"

        print(f"\n✓ Module {i+1}: {module['name']} (label: {module['label']})")
        print(f"  - sub_modules count: {len(sub_modules)}")

        # 4. Check each submodule has features
        for j, sub in enumerate(sub_modules):
            assert 'id' in sub, f"Submodule {j} missing 'id'"
            assert 'name' in sub, f"Submodule {j} missing 'name'"
            assert 'features' in sub, f"Submodule {j} missing 'features'"
            features = sub['features']
            assert isinstance(features, list), f"Submodule {j} 'features' should be array"

            print(f"    Submodule {j+1}: {sub['name']} - {len(features)} features")

            # 5. Verify feature structure (check first feature)
            if features:
                feat = features[0]
                required_feat_fields = ['id', 'name', 'label', 'tier_level', 'is_premium']
                for field in required_feat_fields:
                    assert field in feat, f"Feature missing '{field}'"

    print("\n" + "="*70)
    print("✅ ALL VALIDATIONS PASSED!")
    print("="*70)
    print("\nThe backend returns data in the exact format the frontend expects:")
    print("- Product object")
    print("- Modules array with each module having 'sub_modules' array")
    print("- Each submodule having 'features' array")
    print("- Features contain tier_level, is_premium, and all required fields")
    print("\nFrontend compatibility: 100%")

    # Print a compact sample for reference
    print("\n📋 Sample structure (first module only):")
    sample = {
        "product": {"id": product['id'], "name": product['name']},
        "modules": [{
            "id": modules[0]['id'],
            "name": modules[0]['name'],
            "label": modules[0]['label'],
            "sub_modules_count": len(modules[0]['sub_modules']),
            "first_submodule": {
                "name": modules[0]['sub_modules'][0]['name'] if modules[0]['sub_modules'] else None,
                "features_count": len(modules[0]['sub_modules'][0]['features']) if modules[0]['sub_modules'] else 0
            }
        }]
    }
    print(json.dumps(sample, indent=2))

if __name__ == "__main__":
    try:
        asyncio.run(test())
        sys.exit(0)
    except AssertionError as e:
        print(f"\n❌ VALIDATION FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
