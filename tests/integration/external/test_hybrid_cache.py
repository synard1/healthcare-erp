"""
Unit tests for HybridCacheService implementation.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch
from app.core.cache.hybrid_cache import HybridCacheService
from app.core.cache.memory_cache import MemoryCache


class TestHybridCacheService:
    """Test cases for HybridCacheService class."""
    
    @pytest.fixture
    def hybrid_cache(self):
        """Create a hybrid cache instance for testing."""
        return HybridCacheService()
    
    @pytest.mark.asyncio
    async def test_hybrid_strategy_memory_hit(self, hybrid_cache):
        """Test hybrid strategy with memory cache hit."""
        # Set value in memory cache
        await hybrid_cache.memory_cache.set("test_key", "test_value")
        
        # Get value - should hit memory cache
        value = await hybrid_cache.get("test_key")
        assert value == "test_value"
    
    @pytest.mark.asyncio
    async def test_hybrid_strategy_redis_hit(self, hybrid_cache):
        """Test hybrid strategy with Redis cache hit."""
        # Mock Redis cache response
        with patch.object(hybrid_cache.redis_cache, 'get', return_value="redis_value") as mock_get:
            # Get value - should hit Redis cache
            value = await hybrid_cache.get("test_key")
            assert value == "redis_value"
            mock_get.assert_called_once_with("test_key")
    
    @pytest.mark.asyncio
    async def test_hybrid_strategy_cache_miss(self, hybrid_cache):
        """Test hybrid strategy with cache miss."""
        # Mock Redis cache miss
        with patch.object(hybrid_cache.redis_cache, 'get', return_value=None) as mock_get:
            # Get non-existent key
            value = await hybrid_cache.get("nonexistent_key")
            assert value is None
            mock_get.assert_called_once_with("nonexistent_key")
    
    @pytest.mark.asyncio
    async def test_memory_only_strategy(self):
        """Test memory-only cache strategy."""
        cache = HybridCacheService()
        cache.strategy = "memory"
        
        # Set value
        await cache.set("test_key", "test_value")
        
        # Get value - should use memory cache only
        value = await cache.get("test_key")
        assert value == "test_value"
    
    @pytest.mark.asyncio
    async def test_redis_only_strategy(self):
        """Test Redis-only cache strategy."""
        cache = HybridCacheService()
        cache.strategy = "redis"
        
        # Mock Redis cache
        with patch.object(cache.redis_cache, 'set', return_value=True) as mock_set:
            with patch.object(cache.redis_cache, 'get', return_value="redis_value") as mock_get:
                # Set and get value
                await cache.set("test_key", "test_value")
                value = await cache.get("test_key")
                
                assert value == "redis_value"
                mock_set.assert_called_once()
                mock_get.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_none_strategy(self):
        """Test disabled cache strategy."""
        cache = HybridCacheService()
        cache.strategy = "none"
        
        # Set value
        result = await cache.set("test_key", "test_value")
        assert result is False
        
        # Get value
        value = await cache.get("test_key")
        assert value is None
    
    @pytest.mark.asyncio
    async def test_delete_operation(self, hybrid_cache):
        """Test delete operation."""
        # Set value in both caches
        await hybrid_cache.memory_cache.set("test_key", "test_value")
        
        # Mock Redis delete
        with patch.object(hybrid_cache.redis_cache, 'delete', return_value=True) as mock_delete:
            # Delete key
            result = await hybrid_cache.delete("test_key")
            assert result is True
            
            # Should be deleted from memory cache
            value = await hybrid_cache.memory_cache.get("test_key")
            assert value is None
            
            mock_delete.assert_called_once_with("test_key")
    
    @pytest.mark.asyncio
    async def test_invalidate_pattern(self, hybrid_cache):
        """Test pattern-based invalidation."""
        # Set values with patterns
        await hybrid_cache.memory_cache.set("rbac:users:profile:123", "user_123")
        await hybrid_cache.memory_cache.set("rbac:products:info:456", "product_456")
        
        # Mock Redis invalidate_pattern
        with patch.object(hybrid_cache.redis_cache, 'invalidate_pattern', return_value=1) as mock_invalidate:
            # Invalidate user patterns
            deleted_count = await hybrid_cache.invalidate_pattern("rbac:users:*")
            assert deleted_count == 1
            
            # Check memory cache
            value = await hybrid_cache.memory_cache.get("rbac:users:profile:123")
            assert value is None
            
            value = await hybrid_cache.memory_cache.get("rbac:products:info:456")
            assert value == "product_456"
            
            mock_invalidate.assert_called_once_with("rbac:users:*")
    
    @pytest.mark.asyncio
    async def test_stats_operation(self, hybrid_cache):
        """Test stats operation."""
        # Mock Redis stats
        with patch.object(hybrid_cache.redis_cache, 'get_stats', return_value={"status": "healthy"}) as mock_stats:
            # Get stats
            stats = await hybrid_cache.stats()
            
            assert "strategy" in stats
            assert "memory" in stats
            assert "redis" in stats
            assert "redis_available" in stats
            
            mock_stats.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_health_check(self, hybrid_cache):
        """Test health check operation."""
        # Mock Redis health check
        with patch.object(hybrid_cache.redis_cache, 'health_check', return_value={"status": "healthy"}) as mock_health:
            # Get health status
            health = await hybrid_cache.health_check()
            
            assert "status" in health
            assert "strategy" in health
            assert "memory" in health
            assert "redis" in health
            
            mock_health.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_redis_unavailable(self):
        """Test behavior when Redis is unavailable."""
        cache = HybridCacheService()
        cache.redis_available = False
        cache.redis_cache = None
        
        # Set value
        result = await cache.set("test_key", "test_value")
        assert result is True  # Should succeed with memory cache
        
        # Get value
        value = await cache.get("test_key")
        assert value == "test_value"
    
    @pytest.mark.asyncio
    async def test_cache_warming(self, hybrid_cache):
        """Test cache warming functionality."""
        # Mock Redis cache hit
        with patch.object(hybrid_cache.redis_cache, 'get', return_value="redis_value") as mock_get:
            with patch.object(hybrid_cache.memory_cache, 'set') as mock_memory_set:
                # Get value from Redis
                value = await hybrid_cache.get("test_key")
                assert value == "redis_value"
                
                # Should warm memory cache
                mock_memory_set.assert_called_once_with("test_key", "redis_value")


@pytest.mark.asyncio
async def test_entity_invalidation():
    """Test entity-based invalidation."""
    cache = HybridCacheService()
    
    # Mock Redis entity invalidation
    with patch.object(cache.redis_cache, 'invalidate_entity', return_value=3) as mock_invalidate:
        # Invalidate user entity
        deleted_count = await cache.invalidate_entity("user", "123")
        assert deleted_count == 3
        
        mock_invalidate.assert_called_once_with("user", "123")


@pytest.mark.asyncio
async def test_entity_invalidation_fallback():
    """Test entity invalidation fallback when Redis unavailable."""
    cache = HybridCacheService()
    cache.redis_available = False
    cache.redis_cache = None
    
    # Set some values that match patterns
    await cache.memory_cache.set("rbac:users:profile:123", "user_123")
    await cache.memory_cache.set("rbac:user_permissions:123", "permissions_123")
    
    # Invalidate user entity
    deleted_count = await cache.invalidate_entity("user", "123")
    assert deleted_count >= 2  # Should delete matching patterns
    
    # Check that values are deleted
    value = await cache.memory_cache.get("rbac:users:profile:123")
    assert value is None
    
    value = await cache.memory_cache.get("rbac:user_permissions:123")
    assert value is None