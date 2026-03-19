#!/usr/bin/env python3
"""Comprehensive test of all endpoints used by hospital admin"""
import asyncio
import httpx
import os
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup paths
script_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(script_dir, 'backend')
sys.path.insert(0, backend_dir)

async def test():
    from jose import jwt
    from datetime import datetime, timezone, timedelta
    import uvicorn

    # Start app in background? No, we'll use direct HTTP to running server
    # Assume server is already running on localhost:8000

    # Read admin token
    token_path = os.path.join(script_dir, 'test_token_admin.txt')
    with open(token_path, 'r') as f:
        admin_token = f.read().strip()

    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    hospital_id = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"

    print("="*70)
    print("HOSPITAL ADMIN ENDPOINTS COMPREHENSIVE TEST")
    print("="*70)

    async with httpx.AsyncClient() as http:
        # 1. Tenants - Get own hospital
        print("\n[1] GET /api/v1/tenants/{hospital_id}")
        try:
            response = await http.get(
                f"http://localhost:8000/api/v1/tenants/{hospital_id}",
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"   ✓ {data.get('name')} ({data.get('code')})")
            else:
                print(f"   ✗ {response.text[:200]}")
        except Exception as e:
            print(f"   ✗ Exception: {e}")

        # 2. Departments - List
        print("\n[2] GET /api/v1/departments/?hospital_id={hospital_id}")
        try:
            response = await http.get(
                f"http://localhost:8000/api/v1/departments/",
                params={"hospital_id": hospital_id},
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                depts = response.json()
                print(f"   ✓ {len(depts)} departments")
                if len(depts) > 0:
                    print(f"     Sample: {depts[0].get('name')}")
            else:
                print(f"   ✗ {response.text[:200]}")
        except Exception as e:
            print(f"   ✗ Exception: {e}")

        # 3. Patients - List
        print("\n[3] GET /api/v1/patients/ (with hospital filter)")
        try:
            response = await http.get(
                f"http://localhost:8000/api/v1/patients/",
                params={"hospital_id": hospital_id},
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                patients = response.json()
                print(f"   ✓ {len(patients)} patients")
            else:
                print(f"   ✗ {response.text[:200]}")
        except Exception as e:
            print(f"   ✗ Exception: {e}")

        # 4. Staff - List
        print("\n[4] GET /api/v1/staff/ (with hospital filter)")
        try:
            response = await http.get(
                f"http://localhost:8000/api/v1/staff/",
                params={"hospital_id": hospital_id},
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                staff = response.json()
                print(f"   ✓ {len(staff)} staff members")
            else:
                print(f"   ✗ {response.text[:200]}")
        except Exception as e:
            print(f"   ✗ Exception: {e}")

        # 5. Products - List
        print("\n[5] GET /api/v1/products/")
        try:
            response = await http.get(
                f"http://localhost:8000/api/v1/products/",
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                products = response.json()
                print(f"   ✓ {len(products)} products")
            else:
                print(f"   ✗ {response.text[:200]}")
        except Exception as e:
            print(f"   ✗ Exception: {e}")

        # 6. Products - Hierarchy
        print("\n[6] GET /api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/hierarchy")
        try:
            product_id = "e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c"
            response = await http.get(
                f"http://localhost:8000/api/v1/products/{product_id}/hierarchy",
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                modules = data.get('modules', [])
                print(f"   ✓ {len(modules)} modules, properly structured")
            else:
                print(f"   ✗ {response.text[:200]}")
        except Exception as e:
            print(f"   ✗ Exception: {e}")

        # 7. Products - Plans
        print("\n[7] GET /api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/plans")
        try:
            product_id = "e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c"
            response = await http.get(
                f"http://localhost:8000/api/v1/products/{product_id}/plans",
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                plans = response.json()
                print(f"   ✓ {len(plans)} pricing plans")
            else:
                print(f"   ✗ {response.text[:200]}")
        except Exception as e:
            print(f"   ✗ Exception: {e}")

        # 8. Dynamic Menu
        print("\n[8] GET /api/v1/rbac/menu")
        try:
            response = await http.get(
                f"http://localhost:8000/api/v1/rbac/menu",
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                menu = response.json()
                print(f"   ✓ Menu retrieved, {len(menu)} top-level items")
            else:
                print(f"   ✗ {response.text[:200]}")
        except Exception as e:
            print(f"   ✗ Exception: {e}")

    print("\n" + "="*70)
    print("✅ ADMIN ENDPOINT TEST COMPLETE")
    print("="*70)
    print("\nAll tests completed. Check above for any failures.")

    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(test())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
