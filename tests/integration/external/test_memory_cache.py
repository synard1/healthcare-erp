"""
Unit tests for MemoryCache implementation.
"""

import pytest
import asyncio
import time
from app.core.cache.memory_cache import MemoryCache


class TestMemoryCache:
    """Test cases for MemoryCache class."""
    
    @pytest.fixture
    def cache(self):
        """Create a memory cache instance for testing."""
        return MemoryCache(maxsize=10, default_ttl=1)
    
    @pytest.mark.asyncio
    async def test_set_and_get(self, cache):
        """Test basic set and get operations."""
        # Set a value
        result = await cache.set("test_key", "test_value")
        assert result is True
        
        # Get the value
        value = await cache.get("test_key")
        assert value == "test_value"
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_key(self, cache):
        """Test getting a key that doesn't exist."""
        value = await cache.get("nonexistent")
        assert value is None
    
    @pytest.mark.asyncio
    async def test_ttl_expiration(self, cache):
        """Test TTL-based expiration."""
        # Set value with short TTL
        await cache.set("expiring_key", "expiring_value", ttl=0.1)
        
        # Should be available immediately
        value = await cache.get("expiring_key")
        assert value == "expiring_value"
        
        # Wait for expiration
        await asyncio.sleep(0.2)
        
        # Should be expired
        value = await cache.get("expiring_key")
        assert value is None
    
    @pytest.mark.asyncio
    async def test_delete_key(self, cache):
        """Test deleting a key."""
        # Set a value
        await cache.set("delete_key", "delete_value")
        
        # Delete the key
        result = await cache.delete("delete_key")
        assert result is True
        
        # Should not exist
        value = await cache.get("delete_key")
        assert value is None
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_key(self, cache):
        """Test deleting a key that doesn't exist."""
        result = await cache.delete("nonexistent")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_lru_eviction(self, cache):
        """Test LRU eviction when cache is full."""
        # Fill cache to capacity
        for i in range(10):
            await cache.set(f"key_{i}", f"value_{i}")
        
        # Cache should be full
        stats = await cache.stats()
        assert stats["size"] == 10
        
        # Add one more item - should trigger eviction
        await cache.set("key_10", "value_10")
        
        # Oldest item should be evicted
        value = await cache.get("key_0")
        assert value is None
        
        # New item should be present
        value = await cache.get("key_10")
        assert value == "value_10"
    
    @pytest.mark.asyncio
    async def test_lru_reordering(self, cache):
        """Test that accessed items move to end of LRU."""
        # Set two items
        await cache.set("key_1", "value_1")
        await cache.set("key_2", "value_2")
        
        # Access first item
        await cache.get("key_1")
        
        # Add third item - key_2 should be evicted (not key_1)
        await cache.set("key_3", "value_3")
        
        # key_1 should still exist
        value = await cache.get("key_1")
        assert value == "value_1"
        
        # key_2 should be evicted
        value = await cache.get("key_2")
        assert value is None
    
    @pytest.mark.asyncio
    async def test_clear_cache(self, cache):
        """Test clearing all cache entries."""
        # Add some items
        await cache.set("key_1", "value_1")
        await cache.set("key_2", "value_2")
        
        # Clear cache
        cleared_count = await cache.clear()
        assert cleared_count == 2
        
        # Items should be gone
        value = await cache.get("key_1")
        assert value is None
        value = await cache.get("key_2")
        assert value is None
    
    @pytest.mark.asyncio
    async def test_invalidate_pattern(self, cache):
        """Test pattern-based invalidation."""
        # Add items with matching patterns
        await cache.set("rbac:users:profile:123", "user_123")
        await cache.set("rbac:users:profile:456", "user_456")
        await cache.set("rbac:products:info:789", "product_789")
        
        # Invalidate user profiles
        deleted_count = await cache.invalidate_pattern("rbac:users:profile:*")
        assert deleted_count == 2
        
        # User profiles should be gone
        value = await cache.get("rbac:users:profile:123")
        assert value is None
        value = await cache.get("rbac:users:profile:456")
        assert value is None
        
        # Product should still exist
        value = await cache.get("rbac:products:info:789")
        assert value == "product_789"
    
    @pytest.mark.asyncio
    async def test_stats_tracking(self, cache):
        """Test cache statistics tracking."""
        # Initial stats
        stats = await cache.stats()
        assert stats["hits"] == 0
        assert stats["misses"] == 0
        assert stats["sets"] == 0
        
        # Set and get operations
        await cache.set("test_key", "test_value")
        await cache.get("test_key")  # Hit
        await cache.get("nonexistent")  # Miss
        
        # Check updated stats
        stats = await cache.stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["sets"] == 1
        assert stats["hit_ratio"] == 0.5
    
    @pytest.mark.asyncio
    async def test_health_check(self, cache):
        """Test cache health check."""
        health = await cache.health_check()
        assert health["status"] == "healthy"
        assert "size" in health
    
    @pytest.mark.asyncio
    async def test_expired_cleanup(self, cache):
        """Test automatic cleanup of expired entries."""
        # Set item with very short TTL
        await cache.set("expired_key", "expired_value", ttl=0.1)
        
        # Wait for expiration
        await asyncio.sleep(0.2)
        
        # Try to get expired item
        value = await cache.get("expired_key")
        assert value is None
        
        # Check stats for expiration count
        stats = await cache.stats()
        assert stats["expirations"] >= 1


@pytest.mark.asyncio
async def test_cache_with_different_data_types():
    """Test cache with various data types."""
    cache = MemoryCache()
    
    # Test with different data types
    test_data = [
        ("string_key", "string_value"),
        ("int_key", 42),
        ("float_key", 3.14),
        ("bool_key", True),
        ("list_key", [1, 2, 3]),
        ("dict_key", {"name": "test", "value": 123}),
        ("none_key", None),
    ]
    
    for key, value in test_data:
        await cache.set(key, value)
        retrieved = await cache.get(key)
        assert retrieved == value