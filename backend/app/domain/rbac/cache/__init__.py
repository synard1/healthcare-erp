"""
Cache module for the RBAC system.
Provides Redis-based caching with TTL management and smart invalidation.
"""

from .redis_client import (
    RedisManager,
    get_redis_client,
    close_redis_connections,
    redis_health_check,
)
from .cache_keys import (
    CacheKeyPrefix,
    CacheKeyBuilder,
    CacheKeys,
    CacheKeyPatterns,
    CacheTTL,
    get_entity_ttl,
)
from .cache_service import CacheService, cache_service
from .invalidation import CacheInvalidationService, cache_invalidation_service

__all__ = [
    # Redis client
    "RedisManager",
    "get_redis_client",
    "close_redis_connections",
    "redis_health_check",
    
    # Cache keys
    "CacheKeyPrefix",
    "CacheKeyBuilder",
    "CacheKeys",
    "CacheKeyPatterns",
    "CacheTTL",
    "get_entity_ttl",
    
    # Cache service
    "CacheService",
    "cache_service",
    
    # Cache invalidation
    "CacheInvalidationService",
    "cache_invalidation_service",
]