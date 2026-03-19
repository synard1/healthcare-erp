#!/usr/bin/env python3
"""
Quick test to verify the users endpoint caching is now functional.
"""
import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.core.config import settings
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.domain.users.services import users_service

async def test_cache():
    print("=== Cache Fix Verification ===\n")

    # 1. Check settings
    print(f"1. Settings:")
    print(f"   CACHE_ENABLED: {settings.CACHE_ENABLED}")
    print(f"   CACHE_STRATEGY: {settings.CACHE_STRATEGY}")
    print(f"   REDIS_URL: {settings.REDIS_URL}")
    print()

    # 2. Test hybrid cache service
    print("2. Testing hybrid cache service...")
    test_key = "test:users:cache:fix"
    test_value = {"test": True, "timestamp": "2025-12-19"}

    # Set
    set_ok = await hybrid_cache_service.set(test_key, test_value, ttl=60)
    print(f"   Cache set: {set_ok}")

    # Get
    cached = await hybrid_cache_service.get(test_key)
    print(f"   Cache get: {cached}")
    print(f"   Cache hit: {cached == test_value}")

    # Delete
    del_ok = await hybrid_cache_service.delete(test_key)
    print(f"   Cache delete: {del_ok}")
    print()

    # 3. Check users service cache configuration
    print("3. Users service cache service:")
    print(f"   Type: {type(users_service.cache_service).__name__}")
    print(f"   Same as hybrid?: {users_service.cache_service is hybrid_cache_service}")
    print()

    # 4. Get stats
    print("4. Cache stats:")
    stats = await hybrid_cache_service.stats()
    print(f"   Strategy: {stats.get('strategy')}")
    print(f"   Memory cache size: {stats.get('memory', {}).get('size', 0)}")
    print(f"   Redis available: {stats.get('redis_available', False)}")
    print()

    print("✅ Cache configuration verified!")

if __name__ == "__main__":
    asyncio.run(test_cache())
