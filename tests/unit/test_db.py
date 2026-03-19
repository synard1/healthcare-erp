import asyncio
import socket
import os
from app.core.config import settings

async def test_conn():
    host = "aws-0-ap-southeast-1.pooler.supabase.com"
    port = 5432
    print(f"Testing resolution of {host}...")
    try:
        addr = socket.getaddrinfo(host, port)
        print(f"Resolved: {addr}")
    except Exception as e:
        print(f"Resolution failed: {e}")
        
    print(f"DATABASE_URL from env: {os.getenv('DATABASE_URL')}")
    print(f"SQLALCHEMY_DATABASE_URI from settings: {settings.SQLALCHEMY_DATABASE_URI}")
    
    from sqlalchemy.ext.asyncio import create_async_engine
    engine = create_async_engine(settings.SQLALCHEMY_DATABASE_URI)
    try:
        async with engine.connect() as conn:
            print("Successfully connected to the database!")
    except Exception as e:
        print(f"Connection failed: {e}")
    finally:
        await engine.dispose()

if __name__ == "__main__":
    asyncio.run(test_conn())
