#!/usr/bin/env python3
"""
Test authenticated access to the fixed tenants endpoint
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

async def test_with_auth():
    """Test the tenants endpoint with authentication"""
    try:
        print("=" * 70)
        print("AUTHENTICATED TEST FOR TENANTS ENDPOINT")
        print("=" * 70)

        from fastapi.testclient import TestClient
        from app.main import app
        import jwt

        client = TestClient(app)

        # Step 1: Try to get a test token
        print("\n1. Checking for existing test tokens...")
        token_files = ['token.txt', 'token_v2.txt', 'token_v3.txt']
        token = None
        for f in token_files:
            if os.path.exists(f):
                with open(f, 'r') as file:
                    token = file.read().strip()
                    print(f"   ✓ Found token in {f}")
                    break

        if not token:
            print("   ⚠ No token file found. Generating a fresh token...")
            # Try to generate a token
            try:
                from app.core.config import settings
                from jose import jwt as jose_jwt

                # Create a test token with superadmin role
                payload = {
                    "sub": "00000000-0000-0000-0000-000000000000",  # Test user ID
                    "email": "test@example.com",
                    "roles": ["superadmin"],
                    "exp": 9999999999  # Far future expiry
                }
                token = jose_jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")
                print("   ✓ Generated test superadmin token")
            except Exception as e:
                print(f"   ✗ Failed to generate token: {e}")
                print("\n   MANUAL TEST NEEDED:")
                print("   - Call POST /api/v1/auth/login with valid credentials")
                print("   - Copy the access_token from response")
                print("   - Save it to token.txt")
                return

        # Step 2: Test with token
        print("\n2. Testing endpoint with authentication...")
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/tenants/", params={"skip": 0, "limit": 20}, headers=headers)

        print(f"   Status Code: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"   ✓ SUCCESS! Endpoint returned data")
            print(f"   - Total hospitals: {data.get('total')}")
            print(f"   - Items returned: {len(data.get('items', []))}")
            print(f"   - Page: {data.get('page')} of {data.get('pages')}")

            if data.get('items'):
                print("\n   Sample hospital data:")
                sample = data['items'][0]
                print(f"   - ID: {sample.get('id')}")
                print(f"   - Name: {sample.get('name')}")
                print(f"   - Code: {sample.get('code')}")
                print(f"   - City: {sample.get('city')}")
                print(f"   - Active: {sample.get('is_active')}")

            print("\n" + "=" * 70)
            print("✓ ALL TESTS PASSED!")
            print("=" * 70)
            print("\nThe endpoint GET /api/v1/tenants/?skip=0&limit=20 is now working!")
            print("It returns a paginated list of hospitals with:")
            print("  - items: array of hospital objects")
            print("  - total: total count")
            print("  - page: current page")
            print("  - limit: items per page")
            print("  - pages: total pages")

        elif response.status_code == 403:
            print("   ✗ Forbidden (403)")
            print("   Token may not have required permissions.")
            print("   Required: superadmin role or hospitals:hospitals:read permission")
            try:
                # Decode token to check roles
                from jose import jwt as jose_jwt
                from app.core.config import settings
                payload = jose_jwt.decode(token, settings.SUPABASE_JWT_SECRET, algorithms=["HS256"], options={"verify_aud": False})
                print(f"\n   Token roles: {payload.get('roles', [])}")
                print(f"   Token user_id: {payload.get('sub')}")
            except Exception as decode_err:
                print(f"   Could not decode token: {decode_err}")

        elif response.status_code == 401:
            print("   ✗ Unauthorized (401)")
            print("   Token is invalid or expired.")

        else:
            print(f"   ✗ Unexpected status: {response.status_code}")
            print(f"   Response: {response.text[:500]}")

    except Exception as e:
        print(f"\n✗ FATAL ERROR: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_with_auth())
