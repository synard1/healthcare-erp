"""
Cache key management system for the RBAC cache.
Provides standardized key patterns and key building utilities.
"""

from typing import Optional, List, Union
from enum import Enum


class CacheKeyPrefix(Enum):
    """Cache key prefixes for different entity types."""
    
    # Static Data (TTL: 1 hour)
    ROLES = "rbac:roles"
    PERMISSIONS = "rbac:permissions"
    MODULES = "rbac:modules"
    FEATURES = "rbac:features"
    
    # Semi-Static Data (TTL: 30 minutes)
    USERS = "rbac:users"
    HOSPITALS = "rbac:hospitals"
    PRODUCTS = "rbac:products"
    SUB_MODULES = "rbac:submodules"
    
    # Dynamic Data (TTL: 5 minutes)
    MENU = "rbac:menu"
    USER_PERMISSIONS = "rbac:user_permissions"
    ROLE_PERMISSIONS = "rbac:role_permissions"
    SUBSCRIPTIONS = "rbac:subscriptions"
    
    # Expensive Operations (TTL: 10 minutes)
    PRODUCT_HIERARCHY = "rbac:product_hierarchy"
    SUBSCRIPTION_ANALYTICS = "rbac:subscription_analytics"
    MODULE_USAGE = "rbac:module_usage"
    PERMISSION_USAGE = "rbac:permission_usage"
    
    # Analytics and Monitoring (TTL: 1 hour)
    CACHE_STATS = "rbac:cache_stats"
    PERFORMANCE_METRICS = "rbac:performance"


class CacheKeyBuilder:
    """Builds standardized cache keys with proper prefixes and patterns."""
    
    @staticmethod
    def build_key(prefix: CacheKeyPrefix, *parts: Union[str, int]) -> str:
        """
        Build a cache key with the given prefix and parts.
        
        Args:
            prefix: The cache key prefix
            parts: Key parts to append to the prefix
            
        Returns:
            Formatted cache key string
        """
        key_parts = [prefix.value] + [str(part) for part in parts if part is not None]
        return ":".join(key_parts)
    
    @staticmethod
    def build_pattern(prefix: CacheKeyPrefix, *parts: Union[str, int, None]) -> str:
        """
        Build a cache key pattern for wildcard matching.
        
        Args:
            prefix: The cache key prefix
            parts: Key parts, use None for wildcards
            
        Returns:
            Formatted cache key pattern string
        """
        key_parts = [prefix.value]
        for part in parts:
            if part is None:
                key_parts.append("*")
            else:
                key_parts.append(str(part))
        return ":".join(key_parts)


class CacheKeys:
    """Pre-defined cache key patterns for common operations."""
    
    # Static Data Keys
    @staticmethod
    def all_roles() -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.ROLES, "all")
    
    @staticmethod
    def role_by_id(role_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.ROLES, "by_id", role_id)
    
    @staticmethod
    def all_permissions() -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PERMISSIONS, "all")
    
    @staticmethod
    def permission_by_id(permission_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PERMISSIONS, "by_id", permission_id)
    
    @staticmethod
    def all_modules() -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.MODULES, "all")
    
    @staticmethod
    def module_by_id(module_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.MODULES, "by_id", module_id)
    
    # Semi-Static Data Keys
    @staticmethod
    def user_profile(hospital_id: str, user_id: str) -> str:
        """Get cache key for user profile with tenant isolation.

        IMPORTANT: Always include hospital_id to prevent cross-tenant data leaks.
        """
        return CacheKeyBuilder.build_key(CacheKeyPrefix.USERS, "profile", hospital_id, user_id)

    @staticmethod
    def hospital_info(hospital_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.HOSPITALS, "info", hospital_id)
    
    @staticmethod
    def product_info(product_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "info", product_id)
    
    @staticmethod
    def product_modules(product_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "modules", product_id)
    
    @staticmethod
    def all_products() -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "all")
    
    @staticmethod
    def submodules_by_module(module_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUB_MODULES, "by_module", module_id)
    
    # Dynamic Data Keys
    @staticmethod
    def menu_for_user(hospital_id: str, user_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.MENU, "user", hospital_id, user_id)

    @staticmethod
    def user_permissions(hospital_id: str, user_id: str) -> str:
        """Get cache key for user permissions with tenant isolation.

        IMPORTANT: Always include hospital_id to prevent cross-tenant data leaks.
        """
        return CacheKeyBuilder.build_key(CacheKeyPrefix.USER_PERMISSIONS, hospital_id, user_id)
    
    @staticmethod
    def role_permissions(role_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.ROLE_PERMISSIONS, role_id)
    
    @staticmethod
    def subscription_info(subscription_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTIONS, "info", subscription_id)
    
    @staticmethod
    def subscription_effective_modules(subscription_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTIONS, "effective_modules", subscription_id)
    
    @staticmethod
    def subscription_effective_features(subscription_id: str, module_id: Optional[str] = None) -> str:
        if module_id:
            return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTIONS, "effective_features", subscription_id, module_id)
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTIONS, "effective_features", subscription_id)
    
    # Expensive Operations Keys
    @staticmethod
    def product_hierarchy(product_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCT_HIERARCHY, product_id)
    
    @staticmethod
    def subscription_analytics(subscription_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTION_ANALYTICS, subscription_id)
    
    @staticmethod
    def module_usage(module_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.MODULE_USAGE, module_id)
    
    @staticmethod
    def permission_usage(permission_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PERMISSION_USAGE, permission_id)
    
    @staticmethod
    def product_usage(product_id: str) -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "usage", product_id)
    
    # Analytics and Monitoring Keys
    @staticmethod
    def cache_stats() -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.CACHE_STATS, "stats")
    
    @staticmethod
    def performance_metrics() -> str:
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PERFORMANCE_METRICS, "metrics")


class CacheKeyPatterns:
    """Pre-defined cache key patterns for bulk operations."""

    @staticmethod
    def user_related(hospital_id: str, user_id: str) -> List[str]:
        """Get all cache keys related to a specific user within a hospital.

        IMPORTANT: Both hospital_id and user_id are required to maintain tenant isolation.
        """
        return [
            CacheKeys.user_profile(hospital_id, user_id),
            CacheKeys.user_permissions(hospital_id, user_id),
            CacheKeys.menu_for_user(hospital_id, user_id),  # Exact match, no wildcard
        ]
    
    @staticmethod
    def product_related(product_id: str) -> List[str]:
        """Get all cache keys related to a specific product."""
        return [
            CacheKeys.product_info(product_id),
            CacheKeys.product_modules(product_id),
            CacheKeys.product_hierarchy(product_id),
        ]
    
    @staticmethod
    def hospital_related(hospital_id: str) -> List[str]:
        """Get all cache keys related to a specific hospital."""
        return [
            CacheKeys.hospital_info(hospital_id),
            CacheKeys.menu_for_user(hospital_id, "*"),  # Wildcard for any user
        ]
    
    @staticmethod
    def subscription_related(subscription_id: str) -> List[str]:
        """Get all cache keys related to a specific subscription."""
        return [
            CacheKeys.subscription_info(subscription_id),
            CacheKeys.subscription_effective_modules(subscription_id),
            CacheKeys.subscription_effective_features(subscription_id),
            CacheKeys.subscription_analytics(subscription_id),
        ]
    
    @staticmethod
    def module_related(module_id: str) -> List[str]:
        """Get all cache keys related to a specific module."""
        return [
            CacheKeys.module_by_id(module_id),
            CacheKeys.submodules_by_module(module_id),
            CacheKeys.module_usage(module_id),
        ]
    
    @staticmethod
    def role_related(role_id: str) -> List[str]:
        """Get all cache keys related to a specific role."""
        return [
            CacheKeys.role_by_id(role_id),
            CacheKeys.role_permissions(role_id),
        ]
    
    @staticmethod
    def permission_related(permission_id: str) -> List[str]:
        """Get all cache keys related to a specific permission."""
        return [
            CacheKeys.permission_by_id(permission_id),
            CacheKeys.permission_usage(permission_id),
        ]


class CacheTTL:
    """Cache TTL (Time To Live) values for different cache types."""
    
    # Static Data (TTL: 1 hour)
    STATIC_DATA = 3600  # 1 hour
    
    # Semi-Static Data (TTL: 30 minutes)
    USER_DATA = 1800  # 30 minutes
    HOSPITAL_DATA = 1800  # 30 minutes
    PRODUCT_DATA = 1800  # 30 minutes
    
    # Dynamic Data (TTL: 5 minutes)
    MENU = 300  # 5 minutes
    PERMISSIONS = 300  # 5 minutes
    SUBSCRIPTIONS = 300  # 5 minutes
    
    # Expensive Operations (TTL: 10 minutes)
    HIERARCHY = 600  # 10 minutes
    ANALYTICS = 600  # 10 minutes
    USAGE_STATS = 600  # 10 minutes
    
    # Analytics and Monitoring (TTL: 1 hour)
    CACHE_STATS = 3600  # 1 hour
    PERFORMANCE = 3600  # 1 hour
    
    # Default TTL
    DEFAULT = 300  # 5 minutes


def get_entity_ttl(entity_type: str) -> int:
    """Get appropriate TTL for a given entity type."""
    ttl_mapping = {
        "roles": CacheTTL.STATIC_DATA,
        "permissions": CacheTTL.STATIC_DATA,
        "modules": CacheTTL.STATIC_DATA,
        "features": CacheTTL.STATIC_DATA,
        "users": CacheTTL.USER_DATA,
        "hospitals": CacheTTL.HOSPITAL_DATA,
        "products": CacheTTL.PRODUCT_DATA,
        "submodules": CacheTTL.PRODUCT_DATA,
        "menu": CacheTTL.MENU,
        "user_permissions": CacheTTL.PERMISSIONS,
        "role_permissions": CacheTTL.PERMISSIONS,
        "subscriptions": CacheTTL.SUBSCRIPTIONS,
        "product_hierarchy": CacheTTL.HIERARCHY,
        "subscription_analytics": CacheTTL.ANALYTICS,
        "module_usage": CacheTTL.USAGE_STATS,
        "permission_usage": CacheTTL.USAGE_STATS,
        "cache_stats": CacheTTL.CACHE_STATS,
        "performance": CacheTTL.PERFORMANCE,
    }
    
    return ttl_mapping.get(entity_type, CacheTTL.DEFAULT)