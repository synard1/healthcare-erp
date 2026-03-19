#!/usr/bin/env python3
"""
Debug test for GET /api/v1/tenants/ endpoint
"""
import asyncio
import sys
import io
import traceback

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

async def test_endpoint():
    """Test the tenants list endpoint directly"""
    try:
        print("Starting test...")

        # Test 1: Import everything
        print("\n1. Testing imports...")
        from app.main import app
        from app.core.database import get_db
        from app.domain.tenants.services import get_all_hospitals
        print("   OK All imports successful")

        # Test 2: Database connection
        print("\n2. Testing database connection...")
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
        from sqlalchemy.orm import sessionmaker
        from app.core.config import settings

        engine = create_async_engine(
            settings.DATABASE_URL,
            echo=False,
            pool_size=1,
            max_overflow=0,
            pool_pre_ping=True,
            connect_timeout=10
        )

        async with engine.connect() as conn:
            result = await conn.execute("SELECT 1")
            print("   OK Database connection successful")
            await conn.close()

        # Test 3: Test service function directly
        print("\n3. Testing service function directly...")
        async with engine.connect() as conn:
            # Create a proper session
            async_session = sessionmaker(
                engine, class_=AsyncSession, expire_on_commit=False
            )
            async with async_session() as session:
                try:
                    hospitals, total = await get_all_hospitals(
                        db=session,
                        skip=0,
                        limit=20,
                        is_active=None,
                        search=None,
                        hospital_type=None,
                        current_user=None
                    )
                    print(f"   OK Service function returned {len(hospitals)} hospitals (total: {total})")
                except Exception as e:
                    print(f"   ERROR in service function: {e}")
                    traceback.print_exc()
                finally:
                    await session.close()

        # Test 4: Test via FastAPI TestClient
        print("\n4. Testing via FastAPI TestClient...")
        from fastapi.testclient import TestClient

        client = TestClient(app)

        # Test without auth header
        response = client.get("/api/v1/tenants/", params={"skip": 0, "limit": 20})
        print(f"   Status: {response.status_code}")
        if response.status_code != 200:
            print(f"   Response: {response.text}")
        else:
            print(f"   OK Request successful ({(response.json())}")

        print("\nTest completed!")

    except Exception as e:
        print(f"\nFATAL ERROR: {type(e).__name__}: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_endpoint())
