"""
Hybrid Cache Service for Hospital ERP Base.
Provides unified cache interface with memory cache as L1 and Redis as L2.
"""

import logging
from typing import Any, Optional, Dict

from .memory_cache import MemoryCache
from app.core.config import settings

logger = logging.getLogger(__name__)


class HybridCacheService:
    """
    Hybrid cache service combining memory cache (L1) and Redis cache (L2).
    
    Strategy:
    1. Check memory cache first (fastest)
    2. If miss, check Redis cache
    3. If Redis available, warm memory cache
    4. Graceful degradation if Redis unavailable
    """
    
    def __init__(self):
        """Initialize hybrid cache service."""
        self.memory_cache = MemoryCache(
            maxsize=getattr(settings, 'MEMORY_CACHE_MAX_SIZE', 1000),
            default_ttl=getattr(settings, 'MEMORY_CACHE_DEFAULT_TTL', 300)
        )
        
        # Import existing Redis cache service
        try:
            from app.domain.rbac.cache.cache_service import cache_service
            self.redis_cache = cache_service
            self.redis_available = True
        except (ImportError, AttributeError):
            self.redis_cache = None
            self.redis_available = False
            logger.warning("Redis cache service not available. Using memory cache only.")
        
        self.strategy = getattr(settings, 'CACHE_STRATEGY', 'hybrid')
        
    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache using hybrid strategy.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found
        """
        # Strategy: memory-only
        if self.strategy == "memory":
            return await self.memory_cache.get(key)
        
        # Strategy: redis-only
        if self.strategy == "redis":
            if self.redis_available and self.redis_cache:
                try:
                    return await self.redis_cache.get(key)
                except Exception as e:
                    logger.warning(f"Redis cache get error for key {key}: {e}")
                    return None
            return None
        
        # Strategy: none
        if self.strategy == "none":
            return None
        
        # Default strategy: hybrid (memory first, then redis)
        
        # 1. Check memory cache
        memory_result = await self.memory_cache.get(key)
        if memory_result is not None:
            logger.debug(f"Cache hit (memory): {key}")
            return memory_result
        
        # 2. Check Redis cache if available
        if self.redis_available and self.redis_cache:
            try:
                redis_result = await self.redis_cache.get(key)
                if redis_result is not None:
                    logger.debug(f"Cache hit (redis): {key}")
                    # Warm memory cache
                    await self.memory_cache.set(key, redis_result)
                    return redis_result
            except Exception as e:
                logger.warning(f"Redis cache get error for key {key}: {e}")
                # Continue with fallback behavior
        
        logger.debug(f"Cache miss: {key}")
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Set value in cache using hybrid strategy.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds
            
        Returns:
            True if successful
        """
        # Strategy: memory-only
        if self.strategy == "memory":
            return await self.memory_cache.set(key, value, ttl)
        
        # Strategy: redis-only
        if self.strategy == "redis":
            if self.redis_available and self.redis_cache:
                try:
                    return await self.redis_cache.set(key, value, ttl)
                except Exception as e:
                    logger.warning(f"Redis cache set error for key {key}: {e}")
                    return False
            return False
        
        # Strategy: none
        if self.strategy == "none":
            return False
        
        # Default strategy: hybrid (both memory and redis)
        
        memory_success = await self.memory_cache.set(key, value, ttl)
        
        redis_success = False
        if self.redis_available and self.redis_cache:
            try:
                redis_success = await self.redis_cache.set(key, value, ttl)
            except Exception as e:
                logger.warning(f"Redis cache set error for key {key}: {e}")
                redis_success = False
        
        # Consider operation successful if at least one cache succeeded
        return memory_success or redis_success
    
    async def delete(self, key: str) -> bool:
        """
        Delete key from cache using hybrid strategy.
        
        Args:
            key: Cache key
            
        Returns:
            True if deleted from at least one cache
        """
        memory_success = await self.memory_cache.delete(key)
        
        redis_success = False
        if self.redis_available and self.redis_cache:
            try:
                redis_success = await self.redis_cache.delete(key)
            except Exception as e:
                logger.warning(f"Redis cache delete error for key {key}: {e}")
                redis_success = False
        
        return memory_success or redis_success
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a pattern.
        
        Args:
            pattern: Pattern to match
            
        Returns:
            Number of deleted keys
        """
        memory_deleted = await self.memory_cache.invalidate_pattern(pattern)
        
        redis_deleted = 0
        if self.redis_available and self.redis_cache:
            redis_deleted = await self.redis_cache.invalidate_pattern(pattern)
        
        return memory_deleted + redis_deleted
    
    async def invalidate_entity(self, entity_type: str, entity_id: str) -> int:
        """
        Invalidate all cache keys related to a specific entity.
        
        Args:
            entity_type: Type of entity
            entity_id: Entity ID
            
        Returns:
            Number of deleted keys
        """
        if self.redis_available and self.redis_cache:
            # Use Redis cache's entity invalidation logic
            return await self.redis_cache.invalidate_entity(entity_type, entity_id)
        else:
            # Fallback to pattern-based invalidation
            patterns = self._get_entity_patterns(entity_type, entity_id)
            total_deleted = 0
            
            for pattern in patterns:
                deleted = await self.invalidate_pattern(pattern)
                total_deleted += deleted
            
            return total_deleted
    
    async def stats(self) -> Dict[str, Any]:
        """
        Get hybrid cache statistics.
        
        Returns:
            Dictionary with combined statistics
        """
        memory_stats = await self.memory_cache.stats()
        
        redis_stats = {}
        if self.redis_available and self.redis_cache:
            try:
                redis_stats = await self.redis_cache.get_stats()
            except Exception as e:
                logger.error(f"Error getting Redis stats: {e}")
                redis_stats = {"status": "error", "message": str(e)}
        
        return {
            "strategy": self.strategy,
            "memory": memory_stats,
            "redis": redis_stats,
            "redis_available": self.redis_available
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform hybrid cache health check.
        
        Returns:
            Health status dictionary
        """
        memory_health = await self.memory_cache.health_check()
        
        redis_health = {"status": "unavailable", "message": "Redis not available"}
        if self.redis_available and self.redis_cache:
            try:
                redis_health = await self.redis_cache.health_check()
            except Exception as e:
                redis_health = {"status": "error", "message": str(e)}
        
        # Overall health: healthy if memory cache is healthy
        overall_status = "healthy" if memory_health.get("status") == "healthy" else "degraded"
        
        if redis_health.get("status") != "healthy":
            overall_status = "degraded"
        
        return {
            "status": overall_status,
            "strategy": self.strategy,
            "memory": memory_health,
            "redis": redis_health
        }
    
    async def warm_cache(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Pre-populate cache with a value.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds
            
        Returns:
            True if successful
        """
        return await self.set(key, value, ttl)
    
    def _get_entity_patterns(self, entity_type: str, entity_id: str) -> list:
        """
        Get cache key patterns for a specific entity.
        
        Args:
            entity_type: Type of entity
            entity_id: Entity ID
            
        Returns:
            List of cache key patterns
        """
        patterns = []
        
        if entity_type == "user":
            patterns.extend([
                f"rbac:users:profile:{entity_id}",
                f"rbac:user_permissions:{entity_id}",
                f"rbac:menu:user:*:{entity_id}",
            ])
        elif entity_type == "product":
            patterns.extend([
                f"rbac:products:info:{entity_id}",
                f"rbac:products:modules:{entity_id}",
                f"rbac:product_hierarchy:{entity_id}",
            ])
        elif entity_type == "hospital":
            patterns.extend([
                f"rbac:hospitals:info:{entity_id}",
                f"rbac:menu:user:{entity_id}:*",
            ])
        elif entity_type == "bundle":
            patterns.extend([
                "rbac:product_bundles:list",
                f"rbac:product_bundles:{entity_id}",
            ])
        
        return patterns


# Global hybrid cache service instance
hybrid_cache_service = HybridCacheService()