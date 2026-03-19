"""
Memory Cache Implementation for Hospital ERP Base.
Provides in-memory caching with LRU eviction and TTL-based expiration.
"""

import time
import logging
from typing import Any, Optional, Dict, List, Tuple
from collections import OrderedDict

logger = logging.getLogger(__name__)


class MemoryCache:
    """
    In-memory cache implementation with LRU eviction and TTL support.
    
    Features:
    - LRU (Least Recently Used) eviction when cache reaches max size
    - TTL (Time To Live) based expiration
    - Cache statistics tracking
    - Thread-safe operations (for async context)
    """
    
    def __init__(self, maxsize: int = 1000, default_ttl: int = 300):
        """
        Initialize memory cache.
        
        Args:
            maxsize: Maximum number of items to store in cache
            default_ttl: Default time-to-live in seconds
        """
        self._cache = OrderedDict()
        self.maxsize = maxsize
        self.default_ttl = default_ttl
        self._stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "deletes": 0,
            "evictions": 0,
            "expirations": 0
        }
        
    async def get(self, key: str) -> Optional[Any]:
        """
        Get a value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        if key in self._cache:
            value, timestamp, ttl = self._cache[key]
            
            # Check if expired
            if time.time() - timestamp > ttl:
                del self._cache[key]
                self._stats["expirations"] += 1
                self._stats["misses"] += 1
                return None
            
            # Move to end (mark as recently used)
            self._cache.move_to_end(key)
            self._stats["hits"] += 1
            return value
        
        self._stats["misses"] += 1
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Set a value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (optional)
            
        Returns:
            True if successful
        """
        try:
            # Check if cache is full and evict if necessary
            if len(self._cache) >= self.maxsize and key not in self._cache:
                # Remove oldest item
                oldest_key = next(iter(self._cache))
                del self._cache[oldest_key]
                self._stats["evictions"] += 1
            
            # Set the value with timestamp and TTL
            actual_ttl = ttl if ttl is not None else self.default_ttl
            self._cache[key] = (value, time.time(), actual_ttl)
            
            # Move to end (mark as recently used)
            self._cache.move_to_end(key)
            
            self._stats["sets"] += 1
            return True
            
        except Exception as e:
            logger.error(f"Memory cache set error for key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """
        Delete a key from cache.
        
        Args:
            key: Cache key
            
        Returns:
            True if deleted, False if not found
        """
        if key in self._cache:
            del self._cache[key]
            self._stats["deletes"] += 1
            return True
        return False
    
    async def clear(self) -> int:
        """
        Clear all cache entries.
        
        Returns:
            Number of cleared entries
        """
        count = len(self._cache)
        self._cache.clear()
        return count
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a pattern.
        
        Args:
            pattern: Pattern to match (supports wildcard *)
            
        Returns:
            Number of deleted keys
        """
        deleted_count = 0
        keys_to_delete = []
        
        # Convert pattern to regex-like matching
        if "*" in pattern:
            prefix = pattern.split("*")[0]
            for key in list(self._cache.keys()):
                if key.startswith(prefix):
                    keys_to_delete.append(key)
        else:
            # Exact match
            if pattern in self._cache:
                keys_to_delete.append(pattern)
        
        for key in keys_to_delete:
            await self.delete(key)
            deleted_count += 1
        
        return deleted_count
    
    async def stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        hit_ratio = 0
        total_requests = self._stats["hits"] + self._stats["misses"]
        if total_requests > 0:
            hit_ratio = self._stats["hits"] / total_requests
        
        return {
            "size": len(self._cache),
            "max_size": self.maxsize,
            "hit_ratio": round(hit_ratio, 4),
            "hits": self._stats["hits"],
            "misses": self._stats["misses"],
            "sets": self._stats["sets"],
            "deletes": self._stats["deletes"],
            "evictions": self._stats["evictions"],
            "expirations": self._stats["expirations"],
            "total_requests": total_requests
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform cache health check.
        
        Returns:
            Health status dictionary
        """
        try:
            # Test basic operations
            test_key = "health_check:test"
            test_value = {"timestamp": time.time()}
            
            # Test set
            set_result = await self.set(test_key, test_value, 10)
            if not set_result:
                return {"status": "error", "message": "Set operation failed"}
            
            # Test get
            get_result = await self.get(test_key)
            if get_result != test_value:
                return {"status": "error", "message": "Get operation failed"}
            
            # Test delete
            delete_result = await self.delete(test_key)
            if not delete_result:
                return {"status": "error", "message": "Delete operation failed"}
            
            return {
                "status": "healthy",
                "message": "Memory cache operations working correctly",
                "size": len(self._cache)
            }
            
        except Exception as e:
            logger.error(f"Memory cache health check error: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    def _clean_expired(self) -> int:
        """
        Clean expired cache entries.
        
        Returns:
            Number of expired entries cleaned
        """
        expired_count = 0
        current_time = time.time()
        keys_to_delete = []
        
        for key, (value, timestamp, ttl) in self._cache.items():
            if current_time - timestamp > ttl:
                keys_to_delete.append(key)
        
        for key in keys_to_delete:
            del self._cache[key]
            expired_count += 1
        
        self._stats["expirations"] += expired_count
        return expired_count