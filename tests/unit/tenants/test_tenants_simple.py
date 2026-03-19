#!/usr/bin/env python3
"""
Test script to reproduce the 500 error on GET /api/v1/tenants/
"""
import asyncio
import sys
import io
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

async def test_tenants_endpoint():
    """Test the tenants list endpoint"""
    try:
        from app.main import app
        from fastapi.testclient import TestClient
        from app.core.database import get_db
        from sqlalchemy.ext.asyncio import AsyncSession

        print("OK Imports successful")

        # Test without database dependency first
        from app.domain.tenants.services import get_all_hospitals
        print("OK Service function imported")

        # Check if we can create a simple database session
        try:
            from app.core.config import settings
            from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
            from sqlalchemy.orm import sessionmaker

            engine = create_async_engine(
                settings.DATABASE_URL,
                echo=True,
                pool_size=1,
                max_overflow=0,
                pool_pre_ping=True
            )

            async with engine.connect() as conn:
                result = await conn.execute("SELECT 1")
                print("OK Database connection successful")
                await conn.close()

        except Exception as db_err:
            print(f"✗ Database connection failed: {db_err}")
            print(f"  DATABASE_URL: {settings.DATABASE_URL}")
            return

        # Try to import and check the router
        from app.domain.tenants.router import router as tenants_router
        print("OK Tenants router imported")

        # Check router routes
        print("\nRouter routes:")
        for route in tenants_router.routes:
            print(f"  {route.methods} {route.path}")

        print("\nOK All imports successful - no obvious import errors")

        # Try to create a mock hospital to verify model
        from app.domain.tenants.models import Hospital
        print(f"OK Hospital model: {Hospital.__tablename__}")
        print(f"  Columns: {[c.key for c in Hospital.__table__.columns]}")

    except Exception as e:
        print(f"\nERROR: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_tenants_endpoint())
