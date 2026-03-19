# Cache Architecture Documentation

## Overview
Hospital ERP Base implements a hybrid caching system combining memory cache (L1) and Redis cache (L2) with graceful degradation capabilities.

## Architecture Components

### 1. Memory Cache (`MemoryCache`)
**Location**: `backend/app/core/cache/memory_cache.py`

**Features**:
- In-memory caching using Python's `OrderedDict`
- LRU (Least Recently Used) eviction when cache reaches max size
- TTL (Time To Live) based expiration
- Thread-safe operations for async context
- Cache statistics tracking

**Configuration**:
- `MEMORY_CACHE_MAX_SIZE`: Maximum items in cache (default: 1000)
- `MEMORY_CACHE_DEFAULT_TTL`: Default TTL in seconds (default: 300)

### 2. Hybrid Cache Service (`HybridCacheService`)
**Location**: `backend/app/core/cache/hybrid_cache.py`

**Strategy Pattern**:
- **hybrid** (default): Memory first, then Redis with warming
- **memory**: Memory cache only
- **redis**: Redis cache only
- **none**: Cache disabled

**Features**:
- Automatic fallback when Redis unavailable
- Cache warming from Redis to memory
- Entity-based invalidation patterns
- Health monitoring and statistics

### 3. Cache Key Management (`CacheKeys`)
**Location**: `backend/app/core/cache/cache_keys.py`

**Key Patterns**:
- Standardized key naming conventions
- Entity-specific TTL configurations
- Pattern-based invalidation support

## Implementation Status

### Phase 1: Core Memory Cache ✅ COMPLETED

**Files Created**:
- `memory_cache.py` - Core memory cache implementation
- `hybrid_cache.py` - Hybrid cache service
- `cache_keys.py` - Cache key management
- `__init__.py` - Module exports

**Files Modified**:
- `config.py` - Added cache configuration settings
- `bundles.py` - Updated to use hybrid cache service

**Backup Structure**:
```
backups/cache-implementation/
└── 2026-03-06-phase1-memory-cache/
    ├── original-files/
    │   ├── config.py
    │   ├── cache_service.py
    │   └── bundles.py
    └── modified-files/
        └── bundles.py
```

### Phase 2: Router Integration 🔄 IN PROGRESS

**Target Endpoints**:
- Product bundles endpoints ✅ COMPLETED
- User permissions endpoints
- Menu structure endpoints
- Hospital configuration endpoints

### Phase 3: Monitoring & Optimization ⏳ PENDING

**Planned Features**:
- Cache statistics endpoints
- Health monitoring dashboard
- Performance metrics tracking
- Cache warming strategies

## Configuration Settings

### Environment Variables
```env
# Cache Strategy
CACHE_STRATEGY=hybrid          # hybrid|memory|redis|none
MEMORY_CACHE_MAX_SIZE=1000     # Maximum items in memory cache
MEMORY_CACHE_DEFAULT_TTL=300   # Default TTL in seconds
CACHE_WARM_ON_STARTUP=true     # Pre-populate cache on startup

# Redis Configuration (existing)
CACHE_ENABLED=true
REDIS_URL=redis://localhost:6379
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
```

### Cache TTL Constants
```python
class CacheTTL:
    SHORT = 60          # 1 minute
    MEDIUM = 300        # 5 minutes
    LONG = 1800         # 30 minutes
    VERY_LONG = 3600    # 1 hour
    DEFAULT = 300       # 5 minutes
    
    # Entity-specific TTLs
    USER_DATA = 300     # 5 minutes
    PRODUCT_DATA = 600  # 10 minutes
    MENU_DATA = 900    # 15 minutes
    PERMISSION_DATA = 1800  # 30 minutes
```

## Usage Examples

### Basic Cache Operations
```python
from app.core.cache.hybrid_cache import hybrid_cache_service

# Set value
await hybrid_cache_service.set("user:profile:123", user_data, ttl=300)

# Get value
user_data = await hybrid_cache_service.get("user:profile:123")

# Delete value
await hybrid_cache_service.delete("user:profile:123")

# Invalidate pattern
await hybrid_cache_service.invalidate_pattern("user:profile:*")
```

### Entity-Based Invalidation
```python
# Invalidate all cache keys for a user
await hybrid_cache_service.invalidate_entity("user", "123")

# Invalidate all cache keys for a product
await hybrid_cache_service.invalidate_entity("product", "456")
```

### Monitoring & Statistics
```python
# Get cache statistics
stats = await hybrid_cache_service.stats()

# Health check
health = await hybrid_cache_service.health_check()

# Memory cache stats only
memory_stats = await hybrid_cache_service.memory_cache.stats()
```

## Performance Benefits

### Expected Improvements
- **Response Time**: 50-80% reduction for cached endpoints
- **Database Load**: Significant reduction in repetitive queries
- **Scalability**: Better handling of concurrent requests
- **Resilience**: Graceful degradation during Redis outages

### Cache Hit Ratios
- **Memory Cache**: Expected 60-80% hit ratio for frequently accessed data
- **Redis Cache**: Expected 80-95% hit ratio for shared data
- **Overall**: Expected 85-98% combined hit ratio

## Testing

### Unit Tests
- `tests/test_memory_cache.py` - Memory cache functionality
- `tests/test_hybrid_cache.py` - Hybrid cache integration

### Integration Tests
- Endpoint caching behavior
- Cache invalidation scenarios
- Performance benchmarks

## Monitoring & Metrics

### Key Metrics to Track
- Cache hit/miss ratios
- Response time improvements
- Memory usage patterns
- Redis fallback frequency

### Health Endpoints
- `GET /api/cache/stats` - Cache statistics
- `GET /api/cache/health` - System health
- `POST /api/cache/invalidate/{pattern}` - Manual invalidation

## Next Steps

### Phase 2 Tasks
1. Integrate cache with user permissions endpoints
2. Add menu structure caching
3. Implement hospital configuration caching
4. Create cache monitoring endpoints

### Phase 3 Tasks
1. Performance benchmarking
2. Cache warming strategies
3. Advanced monitoring dashboard
4. Optimization and tuning

## Risk Assessment

### Potential Risks
- **Memory Leaks**: Mitigated by LRU eviction and size limits
- **Cache Inconsistency**: Addressed by pattern-based invalidation
- **Performance Degradation**: Gradual rollout with monitoring

### Mitigation Strategies
- Comprehensive unit testing
- Real-time monitoring
- Quick rollback capabilities
- Gradual feature rollout

## Documentation Updates

This document will be updated as the cache implementation progresses through each phase.

---
**Last Updated**: 2026-03-06
**Implementation Phase**: Phase 1 Completed