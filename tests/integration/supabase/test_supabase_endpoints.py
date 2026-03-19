#!/usr/bin/env python3
"""
Test only Supabase REST API endpoints (no direct SQLAlchemy DB required)
These should work even if PostgreSQL is not running locally.
"""
import asyncio
import httpx
import os
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(script_dir, 'backend'))

from jose import jwt
from datetime import datetime, timezone, timedelta

# Read fresh admin token
token_path = os.path.join(script_dir, 'test_token_admin_fresh.txt')
if not os.path.exists(token_path):
    token_path = os.path.join(script_dir, 'test_token_admin.txt')

with open(token_path, 'r') as f:
    admin_token = f.read().strip()

admin_headers = {"Authorization": f"Bearer {admin_token}"}
hospital_id = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"

print("="*80)
print("HOSPITAL ADMIN - SUPABASE REST API ENDPOINTS TEST")
print("="*80)
print(f"\nNote: Testing only endpoints that use Supabase REST API directly")
print(f"(These should work even without PostgreSQL running)\n")

async def test():
    results = []

    async with httpx.AsyncClient() as http:
        # 1. Tenants (uses Supabase REST)
        print("[1] GET /api/v1/tenants/{hospital_id}")
        try:
            response = await http.get(
                f"http://localhost:8000/api/v1/tenants/{hospital_id}",
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ {data.get('name')} ({data.get('code')})")
                results.append(("Tenants", "success"))
            else:
                print(f"   ❌ {response.text[:100]}")
                results.append(("Tenants", "fail"))
        except Exception as e:
            print(f"   ❌ Exception: {str(e)[:80]}")
            results.append(("Tenants", "error"))

        # 2. Products List (uses Supabase REST)
        print("\n[2] GET /api/v1/products/")
        try:
            response = await http.get(
                "http://localhost:8000/api/v1/products/",
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                products = response.json()
                print(f"   ✅ {len(products)} products")
                results.append(("Products List", "success"))
            else:
                print(f"   ❌ {response.text[:100]}")
                results.append(("Products List", "fail"))
        except Exception as e:
            print(f"   ❌ Exception: {str(e)[:80]}")
            results.append(("Products List", "error"))

        # 3. Product Hierarchy (uses Supabase REST)
        print("\n[3] GET /api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/hierarchy")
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
                print(f"   ✅ {len(modules)} modules")
                if modules:
                    submodules = modules[0].get('sub_modules', [])
                    features = submodules[0].get('features', []) if submodules else []
                    print(f"      Structure: modules → sub_modules → features")
                results.append(("Product Hierarchy", "success"))
            else:
                print(f"   ❌ {response.text[:100]}")
                results.append(("Product Hierarchy", "fail"))
        except Exception as e:
            print(f"   ❌ Exception: {str(e)[:80]}")
            results.append(("Product Hierarchy", "error"))

        # 4. Product Plans (uses Supabase REST)
        print("\n[4] GET /api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/plans")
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
                print(f"   ✅ {len(plans)} pricing plans")
                results.append(("Product Plans", "success"))
            else:
                print(f"   ❌ {response.text[:100]}")
                results.append(("Product Plans", "fail"))
        except Exception as e:
            print(f"   ❌ Exception: {str(e)[:80]}")
            results.append(("Product Plans", "error"))

        # 5. Dynamic Menu (uses RBAC service + DB)
        print("\n[5] GET /api/v1/menu (corrected path)")
        try:
            response = await http.get(
                "http://localhost:8000/api/v1/menu",
                headers=admin_headers,
                timeout=30.0
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                menu = response.json()
                print(f"   ✅ Menu retrieved: {len(menu)} items")
                results.append(("Menu", "success"))
            elif response.status_code == 404:
                print(f"   ⚠️  Endpoint not found (404) - may need to check route registration")
                results.append(("Menu", "not_found"))
            else:
                print(f"   ❌ {response.text[:100]}")
                results.append(("Menu", "fail"))
        except Exception as e:
            print(f"   ❌ Exception: {str(e)[:80]}")
            results.append(("Menu", "error"))

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)

    success = sum(1 for _, status in results if status == "success")
    total = len(results)

    print(f"\nPassed: {success}/{total}")

    for name, status in results:
        if status == "success":
            print(f"  ✅ {name}")
        elif status == "fail":
            print(f"  ❌ {name}")
        elif status == "not_found":
            print(f"  ⚠️  {name} (not found)")
        else:
            print(f"  ⚠️  {name} (error)")

    print("\n" + "="*80)
    print("CONCLUSION")
    print("="*80)

    if success == total:
        print("\n✅ ALL SUPABASE ENDPOINTS WORKING!")
        print("\nHospital admin can access:")
        print("  • Hospital settings (tenants)")
        print("  • Product catalog (products, hierarchy, plans)")
        print("  • All with proper RBAC bypass")
    else:
        print(f"\n⚠️ {total-success} endpoint(s) have issues")
        print("\nNote: Endpoints using direct SQLAlchemy database connection")
        print("      (departments, patients, staff, rooms, tariffs, attendance, shifts)")
        print("      require PostgreSQL to be running.")

    print("\n")

    return success == total

if __name__ == "__main__":
    try:
        success = asyncio.run(test())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
