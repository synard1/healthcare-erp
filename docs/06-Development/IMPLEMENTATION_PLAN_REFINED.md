# IMPLEMENTATION PLAN - REFINED

## Overview
This document outlines the refined implementation plan for the Hospital ERP RBAC system with comprehensive caching. The plan ensures proper domain separation and optimized performance.

## Domain Structure

### 1. Core Domain (`/backend/app/core/`)
**Purpose**: Shared infrastructure and utilities
**Components**:
- `config.py` - Application configuration with Redis settings
- `database.py` - Database connection management
- `dependencies.py` - Global dependencies (auth, database)
- `security.py` - Authentication and authorization logic
- `exceptions.py` - Custom exception classes
- `supabase_client.py` - Supabase integration

### 2. RBAC Domain (`/backend/app/domain/rbac/`)
**Purpose**: Role-Based Access Control system
**Components**:
- `models.py` - RBAC data models (User, Role, Permission, etc.)
- `schemas.py` - Pydantic schemas for validation
- `services.py` - Business logic for RBAC operations
- `router.py` - RBAC-specific endpoints
- `dependencies.py` - RBAC-specific dependencies and permissions
- `cache/` - Caching layer for RBAC data
  - `redis_client.py` - Redis connection management
  - `cache_keys.py` - Cache key management
  - `cache_service.py` - Cache operations
  - `invalidation.py` - Smart cache invalidation

### 3. Products Domain (`/backend/app/domain/products/`)
**Purpose**: Product management and hierarchy
**Components**:
- `router.py` - Product CRUD and hierarchy operations
- `services.py` - Product business logic
- `schemas.py` - Product-specific schemas

### 4. Auth Domain (`/backend/app/domain/auth/`)
**Purpose**: Authentication and user management
**Components**:
- `router.py` - Authentication endpoints
- `services.py` - Auth business logic
- `dependencies.py` - Auth dependencies

### 5. Tenants Domain (`/backend/app/domain/tenants/`)
**Purpose**: Multi-tenant management
**Components**:
- `router.py` - Tenant management endpoints
- `services.py` - Tenant business logic

### 6. Users Domain (`/backend/app/domain/users/`)
**Purpose**: User management
**Components**:
- `router.py` - User management endpoints
- `services.py` - User business logic

## Caching Strategy by Domain

### RBAC Domain Caching
**Cache TTLs**:
- User permissions: 15 minutes
- Role permissions: 30 minutes
- Menu data: 10 minutes
- User profiles: 60 minutes

**Cache Keys**:
- `rbac:user_permissions:{user_id}`
- `rbac:role_permissions:{role_id}`
- `rbac:menu:user:{hospital_id}:{user_id}`
- `rbac:users:profile:{user_id}`

### Products Domain Caching
**Cache TTLs**:
- Product lists: 30 minutes
- Product info: 30 minutes
- Product hierarchy: 10 minutes
- Product modules: 30 minutes
- Analytics: 10 minutes

**Cache Keys**:
- `rbac:products:all`
- `rbac:products:info:{product_id}`
- `rbac:products:hierarchy:{product_id}`
- `rbac:products:modules:{product_id}`

### Auth Domain Caching
**Cache TTLs**:
- User sessions: 60 minutes
- Token validation: 5 minutes
- User groups: 30 minutes

**Cache Keys**:
- `auth:sessions:{session_id}`
- `auth:tokens:{token_hash}`
- `auth:user_groups:{user_id}`

## Implementation Phases

### Phase 1: Core Infrastructure (Week 1)
**Objective**: Set up shared infrastructure and caching foundation

**Tasks**:
1. **Core Configuration** ✅
   - Add Redis configuration to `settings.py`
   - Environment variable management
   - Cache enable/disable toggle

2. **Redis Integration** ✅
   - Redis client connection management
   - Connection pooling and health checks
   - Error handling and fallbacks

3. **Cache Key Management** ✅
   - Hierarchical cache key structure
   - TTL management by entity type
   - Pattern-based key generation

4. **Cache Service Layer** ✅
   - Basic cache operations (get, set, delete)
   - TTL management
   - Statistics and monitoring

### Phase 2: RBAC Domain Implementation (Week 2)
**Objective**: Implement RBAC with comprehensive caching

**Tasks**:
1. **RBAC Models and Schemas**
   - Define data models for User, Role, Permission
   - Create Pydantic schemas
   - Database relationships

2. **RBAC Services**
   - User permission resolution
   - Role management
   - Permission checking
   - Menu generation

3. **RBAC Router**
   - Permission-based endpoints
   - User management
   - Role management
   - Menu endpoints

4. **RBAC Caching**
   - User permission caching
   - Role permission caching
   - Menu caching
   - Smart invalidation

### Phase 3: Products Domain Implementation (Week 3)
**Objective**: Implement product management with caching

**Tasks**:
1. **Product Models and Schemas**
   - Product, Module, SubModule, Feature models
   - Hierarchical relationships
   - Validation schemas

2. **Product Services**
   - Product hierarchy management
   - Module assignment
   - Feature management
   - Analytics

3. **Product Router** ✅
   - Product CRUD operations
   - Hierarchy operations
   - Module management
   - Analytics endpoints

4. **Product Caching**
   - Product data caching
   - Hierarchy caching
   - Module relationship caching
   - Analytics caching

### Phase 4: Auth and User Domains (Week 4)
**Objective**: Implement authentication and user management

**Tasks**:
1. **Auth Domain**
   - JWT token management
   - Session handling
   - User authentication
   - Token validation caching

2. **Users Domain**
   - User profile management
   - User group management
   - User preferences
   - User activity tracking

3. **Cross-Domain Integration**
   - Auth-RBAC integration
   - User-Product relationships
   - Permission validation

### Phase 5: Tenants and Multi-Tenancy (Week 5)
**Objective**: Implement multi-tenant support

**Tasks**:
1. **Tenant Management**
   - Tenant creation and management
   - Tenant isolation
   - Tenant-specific configurations

2. **Multi-Tenant Caching**
   - Tenant-aware cache keys
   - Cross-tenant data isolation
   - Tenant-specific TTLs

3. **Tenant Analytics**
   - Usage statistics per tenant
   - Resource allocation
   - Performance monitoring

### Phase 6: Frontend Integration (Week 6)
**Objective**: Enhance frontend with caching and performance optimizations

**Tasks**:
1. **React Query Integration**
   - Query caching for API calls
   - Mutation handling
   - Background refetching
   - Optimistic updates

2. **Frontend Caching**
   - Local storage for static data
   - Session storage for user data
   - Cache invalidation strategies

3. **Performance Optimization**
   - Lazy loading
   - Code splitting
   - Bundle optimization
   - Image optimization

### Phase 7: Monitoring and Testing (Week 7)
**Objective**: Add monitoring, testing, and documentation

**Tasks**:
1. **Monitoring and Metrics**
   - Cache hit/miss ratios
   - API response times
   - Database query performance
   - Error tracking

2. **Testing**
   - Unit tests for all domains
   - Integration tests
   - Performance tests
   - Cache invalidation tests

3. **Documentation**
   - API documentation
   - Caching strategy documentation
   - Performance guidelines
   - Deployment guides

## Cache Invalidation Strategy

### Entity-Specific Invalidation
- **User changes**: Invalidate user permissions, profiles, sessions
- **Role changes**: Invalidate role permissions, user permissions, menus
- **Product changes**: Invalidate product data, hierarchies, modules
- **Permission changes**: Invalidate all permission caches, menus

### Relationship-Based Invalidation
- **User-Role changes**: Invalidate user permissions, role permissions
- **Role-Permission changes**: Invalidate role permissions, user permissions, menus
- **Product-Module changes**: Invalidate product modules, hierarchies
- **Module-Feature changes**: Invalidate module data, product hierarchies

### Time-Based Invalidation
- **Short-lived data**: 5-15 minutes (sessions, tokens)
- **Medium-lived data**: 15-60 minutes (permissions, products)
- **Long-lived data**: 60+ minutes (static configurations, user profiles)

## Performance Targets

### API Response Times
- **Cached responses**: < 100ms
- **Database queries**: < 500ms
- **Complex operations**: < 2000ms

### Cache Performance
- **Hit ratio**: > 80%
- **Memory usage**: < 2GB Redis
- **Connection pool**: 10-50 connections

### Frontend Performance
- **Initial load**: < 3 seconds
- **Route transitions**: < 500ms
- **API calls**: < 1 second

## Deployment Strategy

### Development Environment
- Local Redis instance
- Debug mode enabled
- Detailed logging
- Hot reload

### Staging Environment
- Redis cluster
- Performance monitoring
- Load testing
- Integration testing

### Production Environment
- Redis with persistence
- Monitoring and alerting
- Auto-scaling
- Backup and recovery

## Risk Mitigation

### Cache-Related Risks
- **Cache misses**: Fallback to database with proper error handling
- **Cache corruption**: Data validation and cleanup procedures
- **Memory pressure**: Cache eviction policies and monitoring

### Performance Risks
- **Database bottlenecks**: Query optimization and indexing
- **Network latency**: Connection pooling and compression
- **Memory leaks**: Regular monitoring and cleanup

### Security Risks
- **Cache poisoning**: Input validation and sanitization
- **Data exposure**: Proper access controls and encryption
- **Session hijacking**: Secure token management and validation

This refined implementation plan ensures proper domain separation, comprehensive caching, and optimal performance across all components of the Hospital ERP system.