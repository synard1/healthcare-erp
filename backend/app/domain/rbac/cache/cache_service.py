"""
Centralized cache service for the RBAC system.
Provides caching operations, TTL management, and cache invalidation.
"""

import json
import logging
from typing import Any, Optional, List, Dict, Union
from datetime import datetime, timedelta

# Conditional redis import
try:
    from redis.asyncio.client import Redis
except ImportError:
    Redis = None  # type: ignore

from .redis_client import get_redis_client
from .cache_keys import CacheKeys, CacheKeyPatterns, CacheTTL, get_entity_ttl
from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """Main cache service providing all caching operations."""
    
    def __init__(self):
        self._client: Optional[Redis] = None  # type: ignore
        self._enabled = getattr(settings, 'CACHE_ENABLED', False)
    
    async def _get_client(self) -> Optional[Redis]:  # type: ignore
        """Get Redis client instance."""
        if not self._enabled:
            return None
        
        if not self._client:
            self._client = await get_redis_client()
        
        return self._client
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get a value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        if not self._enabled:
            return None
        
        client = await self._get_client()
        if not client:
            return None
        
        try:
            value = await client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Set a value in cache with optional TTL.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (optional)
            
        Returns:
            True if successful, False otherwise
        """
        if not self._enabled:
            return False
        
        client = await self._get_client()
        if not client:
            return False
        
        try:
            # Convert value to JSON string
            json_value = json.dumps(value, default=str)
            
            # Use provided TTL or get default based on key pattern
            if ttl is None:
                ttl = self._get_default_ttl(key)
            
            await client.setex(key, ttl, json_value)
            return True
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """
        Delete a key from cache.
        
        Args:
            key: Cache key
            
        Returns:
            True if successful, False otherwise
        """
        if not self._enabled:
            return False
        
        client = await self._get_client()
        if not client:
            return False
        
        try:
            result = await client.delete(key)
            return result > 0
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            return False
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a pattern.
        
        Args:
            pattern: Redis pattern (e.g., "rbac:users:*")
            
        Returns:
            Number of deleted keys
        """
        if not self._enabled:
            return 0
        
        client = await self._get_client()
        if not client:
            return 0
        
        try:
            keys = await client.keys(pattern)
            if keys:
                result = await client.delete(*keys)
                logger.info(f"Invalidated {result} keys matching pattern: {pattern}")
                return result
            return 0
        except Exception as e:
            logger.error(f"Cache invalidate pattern error for {pattern}: {e}")
            return 0
    
    async def invalidate_entity(self, entity_type: str, entity_id: str) -> int:
        """
        Invalidate all cache keys related to a specific entity.
        
        Args:
            entity_type: Type of entity (user, product, hospital, etc.)
            entity_id: Entity ID
            
        Returns:
            Number of deleted keys
        """
        if not self._enabled:
            return 0
        
        # Get entity-specific patterns
        patterns = self._get_entity_patterns(entity_type, entity_id)
        total_deleted = 0
        
        for pattern in patterns:
            deleted = await self.invalidate_pattern(pattern)
            total_deleted += deleted
        
        return total_deleted
    
    async def warm_cache(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Pre-populate cache with a value (cache warming).
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (optional)
            
        Returns:
            True if successful, False otherwise
        """
        return await self.set(key, value, ttl)
    
    async def warm_all(self) -> Dict[str, int]:
        """
        Warm up cache with commonly accessed data.
        
        Returns:
            Dictionary with counts of warmed cache entries
        """
        if not self._enabled:
            return {}
        
        warmed = {
            "roles": 0,
            "permissions": 0,
            "modules": 0,
        }
        
        # Note: In a real implementation, you would fetch data from database
        # and populate cache here. For now, we'll just return the structure.
        
        logger.info(f"Cache warming completed: {warmed}")
        return warmed
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics and health information.
        
        Returns:
            Dictionary with cache statistics
        """
        if not self._enabled:
            return {"enabled": False, "status": "disabled"}
        
        client = await self._get_client()
        if not client:
            return {"enabled": True, "status": "error", "message": "Redis client not available"}
        
        try:
            # Get Redis info
            info = await client.info()
            
            # Get key count by pattern
            key_counts = {}
            patterns = [
                "rbac:roles:*",
                "rbac:permissions:*", 
                "rbac:modules:*",
                "rbac:users:*",
                "rbac:products:*",
                "rbac:menu:*",
                "rbac:subscriptions:*",
            ]
            
            for pattern in patterns:
                keys = await client.keys(pattern)
                key_counts[pattern] = len(keys)
            
            return {
                "enabled": True,
                "status": "healthy",
                "redis_info": {
                    "used_memory_human": info.get("used_memory_human", "unknown"),
                    "used_memory_peak_human": info.get("used_memory_peak_human", "unknown"),
                    "connected_clients": info.get("connected_clients", "unknown"),
                    "keyspace_hits": info.get("keyspace_hits", "unknown"),
                    "keyspace_misses": info.get("keyspace_misses", "unknown"),
                },
                "key_counts": key_counts,
                "total_keys": sum(key_counts.values()),
                "uptime_seconds": info.get("uptime_in_seconds", "unknown"),
            }
        except Exception as e:
            logger.error(f"Cache stats error: {e}")
            return {
                "enabled": True,
                "status": "error",
                "message": str(e)
            }
    
    async def clear_expired(self) -> int:
        """
        Clear expired cache entries.
        
        Returns:
            Number of cleared entries
        """
        if not self._enabled:
            return 0
        
        client = await self._get_client()
        if not client:
            return 0
        
        try:
            # Redis automatically handles expired keys, but we can force cleanup
            # This is mainly for monitoring purposes
            info = await client.info("keyspace")
            expired_keys = info.get("expired_keys", 0)
            
            logger.info(f"Expired keys cleared by Redis: {expired_keys}")
            return expired_keys
        except Exception as e:
            logger.error(f"Cache clear expired error: {e}")
            return 0
    
    def _get_default_ttl(self, key: str) -> int:
        """
        Get default TTL based on cache key pattern.
        
        Args:
            key: Cache key
            
        Returns:
            TTL in seconds
        """
        # Extract entity type from key
        parts = key.split(":")
        if len(parts) >= 2:
            entity_type = parts[1]  # e.g., "roles", "permissions", "users"
            return get_entity_ttl(entity_type)
        
        return CacheTTL.DEFAULT
    
    def _get_entity_patterns(self, entity_type: str, entity_id: str) -> List[str]:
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
        elif entity_type == "subscription":
            patterns.extend([
                f"rbac:subscriptions:info:{entity_id}",
                f"rbac:subscriptions:effective_modules:{entity_id}",
                f"rbac:subscriptions:effective_features:{entity_id}*",
                f"rbac:subscription_analytics:{entity_id}",
            ])
        elif entity_type == "module":
            patterns.extend([
                f"rbac:modules:by_id:{entity_id}",
                f"rbac:submodules:by_module:{entity_id}",
                f"rbac:module_usage:{entity_id}",
            ])
        elif entity_type == "role":
            patterns.extend([
                f"rbac:roles:by_id:{entity_id}",
                f"rbac:role_permissions:{entity_id}",
            ])
        elif entity_type == "permission":
            patterns.extend([
                f"rbac:permissions:by_id:{entity_id}",
                f"rbac:permission_usage:{entity_id}",
            ])
        
        return patterns
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform cache health check."""
        if not self._enabled:
            return {"enabled": False, "status": "disabled"}
        
        client = await self._get_client()
        if not client:
            return {"enabled": True, "status": "error", "message": "Redis client not available"}
        
        try:
            # Test basic operations
            test_key = "rbac:health_check:test"
            test_value = {"timestamp": datetime.now().isoformat()}
            
            # Test set
            set_result = await self.set(test_key, test_value, 60)
            if not set_result:
                return {"enabled": True, "status": "error", "message": "Set operation failed"}
            
            # Test get
            get_result = await self.get(test_key)
            if not get_result:
                return {"enabled": True, "status": "error", "message": "Get operation failed"}
            
            # Test delete
            delete_result = await self.delete(test_key)
            if not delete_result:
                return {"enabled": True, "status": "error", "message": "Delete operation failed"}
            
            return {
                "enabled": True,
                "status": "healthy",
                "message": "Cache operations working correctly"
            }
            
        except Exception as e:
            logger.error(f"Cache health check error: {e}")
            return {
                "enabled": True,
                "status": "error",
                "message": str(e)
            }


# Global cache service instance
cache_service = CacheService()