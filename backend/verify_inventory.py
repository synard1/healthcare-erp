#!/usr/bin/env python
"""
Quick verification script for inventory integration.
Run: python verify_inventory.py
"""

import asyncio
import sys
import httpx
from app.core.config import settings

async def main():
    print("=" * 60)
    print("Inventory Integration Verification")
    print("=" * 60)

    # Check configuration
    api_url = getattr(settings, 'INVENTORY_API_URL', None)
    if not api_url:
        print("❌ INVENTORY_API_URL not configured in settings")
        print("   Set it in .env file to enable inventory integration")
        return 1

    print(f"✅ INVENTORY_API_URL configured: {api_url}")

    # Test API health endpoint
    print("\n⏳ Checking inventory API health...")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{api_url.rstrip('/')}/health")
            if response.status_code == 200:
                data = response.json()
                status = data.get("status")
                if status == "healthy":
                    print(f"✅ Inventory API is healthy")
                    print(f"   Response: {data}")
                else:
                    print(f"⚠️  Inventory API returned unhealthy status: {status}")
                    print(f"   Details: {data}")
            else:
                print(f"❌ Health check failed: HTTP {response.status_code}")
                print(f"   Response: {response.text}")
                return 1
    except httpx.ConnectError as e:
        print(f"❌ Connection error: {e}")
        print("   Ensure inventory API is running at the configured URL")
        return 1
    except Exception as e:
        print(f"❌ Error during health check: {e}")
        return 1

    # Test JWT-protected endpoint (requires valid JWT, skip in basic verification)
    print("\n⏳ Testing JWT-protected endpoint (items)...")
    print("   Note: This requires a valid JWT token from the ERP authentication system.")
    print("   Skipping detailed endpoint test in verification script.")
    print("   Use API client or frontend to test authenticated endpoints.")

    print("\n" + "=" * 60)
    print("Verification complete!")
    print("=" * 60)
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
