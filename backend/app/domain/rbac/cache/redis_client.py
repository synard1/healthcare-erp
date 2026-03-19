"""
Redis client and connection management for the RBAC cache system.
Provides connection pooling, error handling, and Redis configuration.

NOTE: Redis is OPTIONAL. If redis package is not installed or Redis server
is not available, the system gracefully degrades to no-cache mode.
"""

import os
import logging
from typing import Optional, Dict, Any, Union

logger = logging.getLogger(__name__)

# Conditional redis import - graceful degradation if not installed
try:
    import redis.asyncio as redis
    from redis.asyncio.connection import ConnectionPool
    from redis.asyncio.client import Redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    Redis = None  # type: ignore
    ConnectionPool = None  # type: ignore
    logger.warning("redis package not installed. Cache will be disabled. Install with: pip install redis[hiredis]")

from app.core.config import settings


class RedisManager:
    """Manages Redis connections and configuration."""
    
    def __init__(self):
        self._pool = None
        self._client: Optional[Redis] = None  # type: ignore
        self._is_connected = False
        
    async def initialize(self) -> None:
        """Initialize Redis connection with proper configuration."""
        if not REDIS_AVAILABLE:
            logger.warning("Redis package not available. Skipping initialization.")
            self._is_connected = False
            return
        
        try:
            # Redis connection configuration
            redis_url = settings.REDIS_URL or "redis://localhost:6379/0"
            
            # Connection pool configuration
            pool_config = {
                "max_connections": 20,
                "socket_connect_timeout": 5,
                "socket_timeout": 5,
                "retry_on_timeout": True,
                "health_check_interval": 30,
                "socket_keepalive": True,
                "socket_keepalive_options": {},
            }
            
            # Parse Redis URL for authentication
            if redis_url.startswith("redis://"):
                # Standard Redis
                self._pool = redis.ConnectionPool.from_url(redis_url, **pool_config)  # type: ignore
            elif redis_url.startswith("rediss://"):
                # Redis with SSL
                self._pool = redis.ConnectionPool.from_url(
                    redis_url, 
                    ssl_cert_reqs=None,
                    **pool_config
                )
            else:
                # Fallback to default configuration
                self._pool = redis.ConnectionPool(  # type: ignore
                    host=settings.REDIS_HOST or "localhost",
                    port=settings.REDIS_PORT or 6379,
                    db=settings.REDIS_DB or 0,
                    password=settings.REDIS_PASSWORD,
                    **pool_config
                )
            
            # Create Redis client
            self._client = redis.Redis(  # type: ignore
                connection_pool=self._pool,
                decode_responses=True,  # Automatically decode byte responses to strings
                encoding="utf-8"
            )
            
            # Test connection
            await self._client.ping()  # type: ignore
            self._is_connected = True
            
            logger.info("Redis connection established successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Redis: {e}")
            self._is_connected = False
            # Don't raise exception - allow graceful degradation
    
    async def get_client(self):
        """Get Redis client instance."""
        if not REDIS_AVAILABLE:
            return None
            
        if not self._is_connected:
            await self.initialize()
        
        if self._client and self._is_connected:
            return self._client
        return None
    
    async def close(self) -> None:
        """Close Redis connections."""
        if self._pool:
            await self._pool.disconnect()  # type: ignore
        self._is_connected = False
        logger.info("Redis connections closed")
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform Redis health check and return status."""
        if not REDIS_AVAILABLE:
            return {
                "status": "unavailable",
                "message": "Redis package not installed",
                "connected": False
            }
        
        try:
            if not self._client:
                return {
                    "status": "error",
                    "message": "Redis client not initialized",
                    "connected": False
                }
            
            # Test ping
            await self._client.ping()  # type: ignore
            
            # Get Redis info
            info = await self._client.info("memory")  # type: ignore
            
            return {
                "status": "healthy",
                "connected": True,
                "memory_usage": info.get("used_memory_human", "unknown"),
                "memory_peak": info.get("used_memory_peak_human", "unknown"),
                "connected_clients": info.get("connected_clients", "unknown")
            }
            
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            return {
                "status": "error",
                "message": str(e),
                "connected": False
            }
    
    def is_connected(self) -> bool:
        """Check if Redis is connected."""
        return self._is_connected


# Global Redis manager instance
redis_manager = RedisManager()


async def get_redis_client():
    """Get Redis client instance for use in services."""
    return await redis_manager.get_client()


async def close_redis_connections() -> None:
    """Close all Redis connections."""
    await redis_manager.close()


async def redis_health_check() -> Dict[str, Any]:
    """Perform Redis health check."""
    return await redis_manager.health_check()