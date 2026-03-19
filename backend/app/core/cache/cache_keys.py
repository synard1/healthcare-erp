"""
Cache Key Management for Hybrid Cache System.
Extends existing cache key patterns for memory cache compatibility.
"""

from enum import Enum
from typing import Union, Optional


class CacheKeyPrefix(Enum):
    """Cache key prefixes for different entity types."""
    ROLES = "rbac:roles"
    PERMISSIONS = "rbac:permissions"
    MODULES = "rbac:modules"
    USERS = "rbac:users"
    HOSPITALS = "rbac:hospitals"
    PRODUCTS = "rbac:products"
    SUB_MODULES = "rbac:submodules"
    MENU = "rbac:menu"
    USER_PERMISSIONS = "rbac:user_permissions"
    ROLE_PERMISSIONS = "rbac:role_permissions"
    SUBSCRIPTIONS = "rbac:subscriptions"
    PRODUCT_HIERARCHY = "rbac:product_hierarchy"
    SUBSCRIPTION_ANALYTICS = "rbac:subscription_analytics"
    MODULE_USAGE = "rbac:module_usage"
    PERMISSION_USAGE = "rbac:permission_usage"
    CACHE_STATS = "rbac:cache_stats"
    PERFORMANCE_METRICS = "rbac:performance_metrics"
    LICENSES = "rbac:licenses"


class CacheTTL:
    """Cache TTL constants in seconds."""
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


def get_entity_ttl(entity_type: str) -> int:
    """
    Get default TTL for entity type.
    
    Args:
        entity_type: Type of entity
        
    Returns:
        TTL in seconds
    """
    ttl_mapping = {
        "users": CacheTTL.USER_DATA,
        "products": CacheTTL.PRODUCT_DATA,
        "menu": CacheTTL.MENU_DATA,
        "permissions": CacheTTL.PERMISSION_DATA,
        "roles": CacheTTL.PERMISSION_DATA,
        "modules": CacheTTL.PRODUCT_DATA,
        "hospitals": CacheTTL.USER_DATA,
        "subscriptions": CacheTTL.PRODUCT_DATA,
    }
    
    return ttl_mapping.get(entity_type, CacheTTL.DEFAULT)


class CacheKeyBuilder:
    """Builds standardized cache keys with proper prefixes and patterns."""
    
    @staticmethod
    def build_key(prefix: CacheKeyPrefix, *parts: Union[str, int]) -> str:
        """
        Build a cache key with the given prefix and parts.
        
        Args:
            prefix: The cache key prefix
            *parts: Additional parts to include
            
        Returns:
            Formatted cache key string
        """
        key_parts = [prefix.value]
        key_parts.extend(str(part) for part in parts)
        return ":".join(key_parts)
    
    @staticmethod
    def build_pattern(prefix: CacheKeyPrefix, *parts: Union[str, int, None]) -> str:
        """
        Build a cache key pattern for wildcard matching.
        
        Args:
            prefix: The cache key prefix
            *parts: Additional parts (use None for wildcard)
            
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
    
    @staticmethod
    def roles_all() -> str:
        """Get cache key for all roles."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.ROLES, "all")
    
    @staticmethod
    def role_by_id(role_id: Union[str, int]) -> str:
        """Get cache key for specific role."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.ROLES, "by_id", role_id)
    
    @staticmethod
    def permissions_all() -> str:
        """Get cache key for all permissions."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PERMISSIONS, "all")
    
    @staticmethod
    def permission_by_id(permission_id: Union[str, int]) -> str:
        """Get cache key for specific permission."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PERMISSIONS, "by_id", permission_id)
    
    @staticmethod
    def modules_all() -> str:
        """Get cache key for all modules."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.MODULES, "all")
    
    @staticmethod
    def module_by_id(module_id: Union[str, int]) -> str:
        """Get cache key for specific module."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.MODULES, "by_id", module_id)
    
    @staticmethod
    def user_profile(hospital_id: Union[str, int], user_id: Union[str, int]) -> str:
        """Get cache key for user profile with tenant isolation.

        IMPORTANT: Always include hospital_id to prevent cross-tenant data leaks.
        """
        return CacheKeyBuilder.build_key(CacheKeyPrefix.USERS, "profile", hospital_id, user_id)

    @staticmethod
    def user_profile_by_email(email: str) -> str:
        """Get cache key for user profile lookup by email (global, not tenant-scoped).

        WARNING: This is used during authentication before hospital context is known.
        Consider rate limiting to prevent enumeration attacks.
        """
        # Hash email to avoid logging raw email in cache key
        import hashlib
        email_hash = hashlib.md5(email.lower().encode()).hexdigest()[:16]
        return CacheKeyBuilder.build_key(CacheKeyPrefix.USERS, "email", email_hash)
    
    @staticmethod
    def hospital_info(hospital_id: Union[str, int]) -> str:
        """Get cache key for hospital info."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.HOSPITALS, "info", hospital_id)
    
    @staticmethod
    def product_info(product_id: Union[str, int]) -> str:
        """Get cache key for product info."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "info", product_id)
    
    @staticmethod
    def product_modules(product_id: Union[str, int]) -> str:
        """Get cache key for product modules."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "modules", product_id)
    
    @staticmethod
    def products_all() -> str:
        """Get cache key for all products."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "all")
    
    @staticmethod
    def submodules_by_module(module_id: Union[str, int]) -> str:
        """Get cache key for submodules by module."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUB_MODULES, "by_module", module_id)
    
    @staticmethod
    def menu_for_user(hospital_id: Union[str, int], user_id: Union[str, int]) -> str:
        """Get cache key for user menu."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.MENU, "user", hospital_id, user_id)

    @staticmethod
    def user_permissions(hospital_id: Union[str, int], user_id: Union[str, int]) -> str:
        """Get cache key for user permissions with tenant isolation.

        IMPORTANT: Always include hospital_id to prevent cross-tenant data leaks.
        """
        return CacheKeyBuilder.build_key(CacheKeyPrefix.USER_PERMISSIONS, hospital_id, user_id)
    
    @staticmethod
    def role_permissions(role_id: Union[str, int]) -> str:
        """Get cache key for role permissions."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.ROLE_PERMISSIONS, role_id)
    
    @staticmethod
    def subscription_info(subscription_id: Union[str, int]) -> str:
        """Get cache key for subscription info."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTIONS, "info", subscription_id)
    
    @staticmethod
    def subscription_effective_modules(subscription_id: Union[str, int]) -> str:
        """Get cache key for subscription effective modules."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTIONS, "effective_modules", subscription_id)
    
    @staticmethod
    def subscription_effective_features(subscription_id: Union[str, int], module_id: Optional[Union[str, int]] = None) -> str:
        """Get cache key for subscription effective features."""
        if module_id:
            return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTIONS, "effective_features", subscription_id, module_id)
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTIONS, "effective_features", subscription_id)
    
    @staticmethod
    def product_hierarchy(product_id: Union[str, int]) -> str:
        """Get cache key for product hierarchy."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCT_HIERARCHY, product_id)

    @staticmethod
    def product_plans_by_product(product_id: Union[str, int]) -> str:
        """Get cache key for product plans by product."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "plans", product_id)

    @staticmethod
    def product_plan(plan_id: Union[str, int]) -> str:
        """Get cache key for specific product plan."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "plan", plan_id)
    
    @staticmethod
    def subscription_analytics(subscription_id: Union[str, int]) -> str:
        """Get cache key for subscription analytics."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.SUBSCRIPTION_ANALYTICS, subscription_id)
    
    @staticmethod
    def module_usage(module_id: Union[str, int]) -> str:
        """Get cache key for module usage."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.MODULE_USAGE, module_id)
    
    @staticmethod
    def permission_usage(permission_id: Union[str, int]) -> str:
        """Get cache key for permission usage."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PERMISSION_USAGE, permission_id)
    
    @staticmethod
    def product_usage(product_id: Union[str, int]) -> str:
        """Get cache key for product usage."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PRODUCTS, "usage", product_id)
    
    @staticmethod
    def cache_stats() -> str:
        """Get cache key for cache statistics."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.CACHE_STATS, "stats")
    
    @staticmethod
    def performance_metrics() -> str:
        """Get cache key for performance metrics."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.PERFORMANCE_METRICS, "metrics")

    # ==================== LICENSE CACHE KEYS ====================

    @staticmethod
    def license_key(license_id: Union[str, int]) -> str:
        """Get cache key for a specific license."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.LICENSES, "by_id", license_id)

    @staticmethod
    def hospital_product_license_key(hospital_id: Union[str, int], product_id: Union[str, int]) -> str:
        """Get cache key for hospital-product license lookup."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.LICENSES, "hospital", hospital_id, "product", product_id)

    @staticmethod
    def user_licenses_key(user_id: Union[str, int]) -> str:
        """Get cache key for user's licensed products set."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.LICENSES, "user", user_id)

    @staticmethod
    def seat_assignments_key(license_id: Union[str, int]) -> str:
        """Get cache key for license seat assignments."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.LICENSES, "seats", license_id)

    @staticmethod
    def license_access_key(user_id: Union[str, int], product_id: Union[str, int]) -> str:
        """Get cache key for license access validation."""
        return CacheKeyBuilder.build_key(CacheKeyPrefix.LICENSES, "access", user_id, product_id)


class CacheKeyPatterns:
    """Pre-defined cache key patterns for bulk operations."""

    @staticmethod
    def user_cache_patterns(hospital_id: Union[str, int], user_id: Union[str, int]) -> list:
        """Get all cache keys related to a specific user within a hospital.

        IMPORTANT: Both hospital_id and user_id are required to maintain tenant isolation.
        """
        return [
            CacheKeys.user_profile(hospital_id, user_id),
            CacheKeys.user_permissions(hospital_id, user_id),
            CacheKeys.menu_for_user(hospital_id, user_id),  # Exact match, no wildcard
        ]
    
    @staticmethod
    def product_cache_patterns(product_id: Union[str, int]) -> list:
        """Get all cache keys related to a specific product."""
        return [
            CacheKeys.product_info(product_id),
            CacheKeys.product_modules(product_id),
            CacheKeys.product_hierarchy(product_id),
            CacheKeys.product_plans_by_product(product_id),
        ]
    
    @staticmethod
    def hospital_cache_patterns(hospital_id: Union[str, int]) -> list:
        """Get all cache keys related to a specific hospital."""
        return [
            CacheKeys.hospital_info(hospital_id),
            CacheKeyBuilder.build_pattern(CacheKeyPrefix.MENU, "user", hospital_id, None),  # Wildcard for any user
        ]
    
    @staticmethod
    def subscription_cache_patterns(subscription_id: Union[str, int]) -> list:
        """Get all cache keys related to a specific subscription."""
        return [
            CacheKeys.subscription_info(subscription_id),
            CacheKeys.subscription_effective_modules(subscription_id),
            CacheKeys.subscription_effective_features(subscription_id),
            CacheKeys.subscription_analytics(subscription_id),
        ]
    
    @staticmethod
    def module_cache_patterns(module_id: Union[str, int]) -> list:
        """Get all cache keys related to a specific module."""
        return [
            CacheKeys.module_by_id(module_id),
            CacheKeys.submodules_by_module(module_id),
            CacheKeys.module_usage(module_id),
        ]
    
    @staticmethod
    def bundle_cache_patterns(bundle_id: Optional[Union[str, int]] = None) -> list:
        """Get cache key patterns for product bundles."""
        patterns = ["rbac:product_bundles:list"]
        if bundle_id:
            patterns.append(f"rbac:product_bundles:{bundle_id}")
        return patterns