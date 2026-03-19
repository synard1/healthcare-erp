#!/usr/bin/env python3
"""
Test the fixed product hierarchy endpoint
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

async def test_hierarchy():
    """Test the product hierarchy endpoint"""
    try:
        print("=" * 70)
        print("TESTING PRODUCT HIERARCHY ENDPOINT")
        print("=" * 70)

        # Test 1: Check Supabase connection
        print("\n1. Testing Supabase connection...")
        from app.core.supabase_client import supabase_client
        import httpx

        try:
            response = httpx.get(
                f"{supabase_client.supabase_url}/rest/v1/",
                headers=supabase_client.headers,
                timeout=5.0
            )
            if response.status_code == 200:
                print("   ✓ Supabase REST API connection successful")
            else:
                print(f"   ⚠ Supabase returned status {response.status_code}")
        except Exception as e:
            print(f"   ✗ Supabase connection failed: {e}")
            return

        # Test 2: Check if products exist
        print("\n2. Checking products in database...")
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/products",
            params={"select": "count"},
            headers=supabase_client.headers
        )
        if response.status_code == 200:
            count_data = response.json()
            total = count_data[0].get('count', 0) if count_data else 0
            print(f"   ✓ Found {total} products in database")
            if total == 0:
                print("   ⚠ No products found - hierarchy will be empty")
        else:
            print(f"   ⚠ Could not get product count: {response.status_code}")

        # Test 3: Check if modules exist
        print("\n3. Checking modules in database...")
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/modules",
            params={"select": "count"},
            headers=supabase_client.headers
        )
        if response.status_code == 200:
            count_data = response.json()
            total = count_data[0].get('count', 0) if count_data else 0
            print(f"   ✓ Found {total} modules in database")
        else:
            print(f"   ⚠ Could not get module count: {response.status_code}")

        # Test 4: Test service method directly (if we have a product)
        if total > 0:
            print("\n4. Testing get_product_hierarchy service method...")
            from app.domain.products.services import products_service
            import uuid

            # Get first product
            products_resp = await supabase_client.client.get(
                f"{supabase_client.supabase_url}/rest/v1/products",
                params={"limit": 1},
                headers=supabase_client.headers
            )
            if products_resp.status_code == 200:
                products = products_resp.json()
                if products:
                    product_id = uuid.UUID(products[0]['id'])
                    print(f"   Testing with product: {products[0].get('name')} (ID: {product_id})")

                    try:
                        hierarchy = await products_service.get_product_hierarchy(product_id)
                        modules_count = len(hierarchy.get('modules', []))
                        print(f"   ✓ Hierarchy retrieved: {modules_count} modules")
                        print(f"   Product: {hierarchy.get('product', {}).get('name', 'Unknown')}")
                    except Exception as e:
                        print(f"   ⚠ Error getting hierarchy: {e}")

        # Test 5: Test FastAPI endpoint (without auth)
        print("\n5. Testing FastAPI endpoint (without auth)...")
        from fastapi.testclient import TestClient
        from app.main import app

        client = TestClient(app)

        # Use first product ID if available
        test_product_id = "e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c"  # From user's request
        response = client.get(f"/api/v1/products/{test_product_id}/hierarchy")
        print(f"   Status: {response.status_code}")
        if response.status_code == 401 or response.status_code == 403:
            print("   ✓ Returns auth error (expected for unauthenticated request)")
        elif response.status_code == 200:
            data = response.json()
            print(f"   ✓ Endpoint returns 200 OK!")
            print(f"   Response structure: {list(data.keys())}")
            if 'hierarchy' in data:
                print(f"   Hierarchy has {len(data['hierarchy'])} modules")
            elif 'product' in data:
                print(f"   Product: {data.get('product', {}).get('name')}")
                print(f"   Modules count: {len(data.get('modules', []))}")
        else:
            print(f"   ⚠ Unexpected status: {response.status_code}")
            print(f"   Response: {response.text[:300]}")

        print("\n" + "=" * 70)
        print("TEST COMPLETE")
        print("=" * 70)

    except Exception as e:
        print(f"\n✗ FATAL ERROR: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_hierarchy())
