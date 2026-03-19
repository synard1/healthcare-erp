#!/usr/bin/env python3
"""
Test script for V2 Tenants endpoints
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
os.chdir(os.path.join(os.path.dirname(__file__), 'backend'))
sys.path.insert(0, os.getcwd())

async def test_v2_endpoint():
    """Test the v2 tenants endpoint"""
    try:
        print("=" * 60)
        print("TESTING V2 TENANTS ENDPOINT")
        print("=" * 60)

        # Test 1: Check Supabase connection
        print("\n1. Testing Supabase connection...")
        from app.core.supabase_client import supabase_client
        import httpx

        # Do a simple health check
        try:
            response = httpx.get(
                f"{supabase_client.supabase_url}/rest/v1/",
                headers=supabase_client.headers,
                timeout=5.0
            )
            if response.status_code == 200:
                print("   OK Supabase REST API connection successful")
            else:
                print(f"   WARNING Supabase returned status {response.status_code}")
        except Exception as e:
            print(f"   ERROR Supabase connection failed: {e}")
            return

        # Test 2: Test list_hospitals method directly
        print("\n2. Testing supabase_client.list_hospitals()...")
        result = await supabase_client.list_hospitals(skip=0, limit=5)
        print(f"   Result: {len(result.get('items', []))} hospitals, total={result.get('total', 0)}")

        # Test 3: Test FastAPI app with TestClient
        print("\n3. Testing FastAPI TestClient (without auth)...")
        from fastapi.testclient import TestClient
        from app.main import app

        client = TestClient(app)

        # Test without auth (should fail with 401/403)
        response = client.get("/api/v1/tenants/v2/", params={"skip": 0, "limit": 20})
        print(f"   Status without auth: {response.status_code}")
        if response.status_code == 401:
            print("   OK Returns 401 Unauthorized (expected)")
        elif response.status_code == 403:
            print("   OK Returns 403 Forbidden (expected)")
        else:
            print(f"   Unexpected status: {response.status_code}")
            print(f"   Response: {response.text[:200]}")

        print("\n" + "=" * 60)
        print("V2 ENDPOINT TEST COMPLETE")
        print("=" * 60)
        print("\nTo test with authentication:")
        print("1. Obtain a JWT token from /api/v1/auth/login")
        print("2. Include header: Authorization: Bearer <token>")
        print("3. The user must have 'superadmin' role or 'hospitals:hospitals:read' permission")

    except Exception as e:
        print(f"\nFATAL ERROR: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_v2_endpoint())
