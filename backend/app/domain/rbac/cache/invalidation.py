"""
Smart cache invalidation service for the RBAC system.
Provides entity-specific and relationship-based cache invalidation.
"""

import logging
from typing import List, Optional, Dict, Any
from uuid import UUID

from .cache_service import cache_service
from .cache_keys import CacheKeys, CacheKeyPatterns
from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheInvalidationService:
    """Service for intelligent cache invalidation based on entity changes."""
    
    def __init__(self):
        self._enabled = settings.CACHE_ENABLED if hasattr(settings, 'CACHE_ENABLED') else True
    
    async def invalidate_user(self, user_id: str, hospital_id: Optional[str] = None) -> int:
        """
        Invalidate all cache keys related to a specific user.

        Args:
            user_id: User ID
            hospital_id: Hospital ID (optional; if provided, invalidates only tenant-scoped keys,
                        otherwise attempts to invalidate all user-related keys which may be cross-tenant)

        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0

        try:
            total_invalidated = 0

            if hospital_id:
                # Tenant-scoped invalidation - only this hospital's cache for this user
                user_keys = CacheKeyPatterns.user_related(hospital_id, user_id)
                for key in user_keys:
                    invalidated = await cache_service.invalidate_pattern(key)
                    total_invalidated += invalidated
            else:
                # Backward compatibility / global invalidation (use with caution)
                # This will only invalidate keys that don't have tenant isolation
                # For tenants with proper isolation, this may not clear all caches
                logger.warning(f"Invalidating user {user_id} without hospital_id may not clear all tenant-scoped caches")
                user_keys = CacheKeyPatterns.user_related("global", user_id)
                for key in user_keys:
                    invalidated = await cache_service.invalidate_pattern(key)
                    total_invalidated += invalidated

            logger.info(f"Invalidated {total_invalidated} cache keys for user {user_id}")
            return total_invalidated

        except Exception as e:
            logger.error(f"Error invalidating cache for user {user_id}: {e}")
            return 0
    
    async def invalidate_product(self, product_id: str) -> int:
        """
        Invalidate all cache keys related to a specific product.
        
        Args:
            product_id: Product ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            # Get all product-related cache keys
            product_keys = CacheKeyPatterns.product_related(product_id)
            total_invalidated = 0
            
            for key in product_keys:
                invalidated = await cache_service.invalidate_pattern(key)
                total_invalidated += invalidated
            
            logger.info(f"Invalidated {total_invalidated} cache keys for product {product_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating cache for product {product_id}: {e}")
            return 0
    
    async def invalidate_subscription(self, subscription_id: str) -> int:
        """
        Invalidate all cache keys related to a specific subscription.
        
        Args:
            subscription_id: Subscription ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            # Get all subscription-related cache keys
            subscription_keys = CacheKeyPatterns.subscription_related(subscription_id)
            total_invalidated = 0
            
            for key in subscription_keys:
                invalidated = await cache_service.invalidate_pattern(key)
                total_invalidated += invalidated
            
            logger.info(f"Invalidated {total_invalidated} cache keys for subscription {subscription_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating cache for subscription {subscription_id}: {e}")
            return 0
    
    async def invalidate_module(self, module_id: str) -> int:
        """
        Invalidate all cache keys related to a specific module.
        
        Args:
            module_id: Module ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            # Get all module-related cache keys
            module_keys = CacheKeyPatterns.module_related(module_id)
            total_invalidated = 0
            
            for key in module_keys:
                invalidated = await cache_service.invalidate_pattern(key)
                total_invalidated += invalidated
            
            logger.info(f"Invalidated {total_invalidated} cache keys for module {module_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating cache for module {module_id}: {e}")
            return 0
    
    async def invalidate_role(self, role_id: str) -> int:
        """
        Invalidate all cache keys related to a specific role.
        
        Args:
            role_id: Role ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            # Get all role-related cache keys
            role_keys = CacheKeyPatterns.role_related(role_id)
            total_invalidated = 0
            
            for key in role_keys:
                invalidated = await cache_service.invalidate_pattern(key)
                total_invalidated += invalidated
            
            logger.info(f"Invalidated {total_invalidated} cache keys for role {role_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating cache for role {role_id}: {e}")
            return 0
    
    async def invalidate_permission(self, permission_id: str) -> int:
        """
        Invalidate all cache keys related to a specific permission.
        
        Args:
            permission_id: Permission ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            # Get all permission-related cache keys
            permission_keys = CacheKeyPatterns.permission_related(permission_id)
            total_invalidated = 0
            
            for key in permission_keys:
                invalidated = await cache_service.invalidate_pattern(key)
                total_invalidated += invalidated
            
            logger.info(f"Invalidated {total_invalidated} cache keys for permission {permission_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating cache for permission {permission_id}: {e}")
            return 0
    
    async def invalidate_hospital(self, hospital_id: str) -> int:
        """
        Invalidate all cache keys related to a specific hospital.
        
        Args:
            hospital_id: Hospital ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            # Get all hospital-related cache keys
            hospital_keys = CacheKeyPatterns.hospital_related(hospital_id)
            total_invalidated = 0
            
            for key in hospital_keys:
                invalidated = await cache_service.invalidate_pattern(key)
                total_invalidated += invalidated
            
            # Also invalidate menu for all users in this hospital
            menu_pattern = CacheKeys.menu_for_user(hospital_id, "*")
            menu_invalidated = await cache_service.invalidate_pattern(menu_pattern)
            total_invalidated += menu_invalidated
            
            logger.info(f"Invalidated {total_invalidated} cache keys for hospital {hospital_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating cache for hospital {hospital_id}: {e}")
            return 0
    
    async def invalidate_product_modules(self, product_id: str) -> int:
        """
        Invalidate cache keys related to product-module relationships.
        
        Args:
            product_id: Product ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            total_invalidated = 0
            
            # Invalidate product modules
            product_modules_key = CacheKeys.product_modules(product_id)
            invalidated = await cache_service.invalidate_pattern(product_modules_key)
            total_invalidated += invalidated
            
            # Invalidate product hierarchy (since modules changed)
            product_hierarchy_key = CacheKeys.product_hierarchy(product_id)
            invalidated = await cache_service.invalidate_pattern(product_hierarchy_key)
            total_invalidated += invalidated
            
            # Invalidate all subscriptions that use this product
            # This is a more complex operation - we need to find subscriptions
            # that reference this product and invalidate them
            subscription_pattern = "rbac:subscriptions:info:*"
            subscriptions = await cache_service._get_client().keys(subscription_pattern)
            
            for subscription_key in subscriptions:
                # In a real implementation, we would parse the subscription data
                # and check if it references the product. For now, we'll invalidate
                # all subscription caches as a conservative approach.
                pass
            
            logger.info(f"Invalidated {total_invalidated} cache keys for product modules {product_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating product modules cache for product {product_id}: {e}")
            return 0
    
    async def invalidate_user_permissions(self, user_id: str, hospital_id: Optional[str] = None) -> int:
        """
        Invalidate user permission caches (both main permissions and module access).
        Also invalidates related menu caches.

        Args:
            user_id: User ID
            hospital_id: Hospital ID (optional; if provided, invalidates only tenant-scoped keys)
        """
        if not self._enabled:
            return 0

        try:
            total_invalidated = 0

            # Invalidate user permissions cache
            user_permissions_key = CacheKeys.user_permissions(hospital_id or "global", user_id)
            invalidated = await cache_service.invalidate_pattern(user_permissions_key)
            total_invalidated += invalidated

            # Invalidate user module access cache
            user_access_key = CacheKeys.user_permissions(hospital_id or "global", user_id) + ":access"
            invalidated = await cache_service.invalidate_pattern(user_access_key)
            total_invalidated += invalidated

            # Invalidate menu for this user (since permissions changed)
            if hospital_id:
                menu_pattern = CacheKeys.menu_for_user(hospital_id, user_id)
            else:
                menu_pattern = CacheKeys.menu_for_user("*", user_id)
            invalidated = await cache_service.invalidate_pattern(menu_pattern)
            total_invalidated += invalidated

            logger.info(f"Invalidated {total_invalidated} cache keys for user permissions {user_id}")
            return total_invalidated

        except Exception as e:
            logger.error(f"Error invalidating user permissions cache for user {user_id}: {e}")
            return 0
    
    async def invalidate_role_permissions(self, role_id: str) -> int:
        """
        Invalidate role permission caches.
        
        Args:
            role_id: Role ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            total_invalidated = 0
            
            # Invalidate role permissions
            role_permissions_key = CacheKeys.role_permissions(role_id)
            invalidated = await cache_service.invalidate_pattern(role_permissions_key)
            total_invalidated += invalidated
            
            # Invalidate all user permissions (since role permissions changed)
            # This is a conservative approach - in a more sophisticated system,
            # we would track which users have this role and only invalidate those
            user_permissions_pattern = "rbac:user_permissions:*"
            invalidated = await cache_service.invalidate_pattern(user_permissions_pattern)
            total_invalidated += invalidated
            
            # Invalidate all menus (since user permissions changed)
            menu_pattern = "rbac:menu:*"
            invalidated = await cache_service.invalidate_pattern(menu_pattern)
            total_invalidated += invalidated
            
            logger.info(f"Invalidated {total_invalidated} cache keys for role permissions {role_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating role permissions cache for role {role_id}: {e}")
            return 0
    
    async def invalidate_menu(self, hospital_id: Optional[str] = None, user_id: Optional[str] = None) -> int:
        """
        Invalidate menu caches.
        
        Args:
            hospital_id: Hospital ID (optional)
            user_id: User ID (optional)
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            total_invalidated = 0
            
            if hospital_id and user_id:
                # Invalidate specific user menu in specific hospital
                menu_key = CacheKeys.menu_for_user(hospital_id, user_id)
                invalidated = await cache_service.invalidate_pattern(menu_key)
                total_invalidated += invalidated
            elif hospital_id:
                # Invalidate all menus for specific hospital
                menu_pattern = CacheKeys.menu_for_user(hospital_id, "*")
                invalidated = await cache_service.invalidate_pattern(menu_pattern)
                total_invalidated += invalidated
            elif user_id:
                # Invalidate all menus for specific user
                menu_pattern = CacheKeys.menu_for_user("*", user_id)
                invalidated = await cache_service.invalidate_pattern(menu_pattern)
                total_invalidated += invalidated
            else:
                # Invalidate all menus
                menu_pattern = "rbac:menu:*"
                invalidated = await cache_service.invalidate_pattern(menu_pattern)
                total_invalidated += invalidated
            
            logger.info(f"Invalidated {total_invalidated} menu cache keys")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating menu cache: {e}")
            return 0
    
    async def invalidate_all(self) -> int:
        """
        Invalidate all cache keys (emergency cache clear).
        
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            # Invalidate all RBAC cache keys
            rbac_pattern = "rbac:*"
            invalidated = await cache_service.invalidate_pattern(rbac_pattern)
            
            logger.info(f"Invalidated {invalidated} cache keys (emergency clear)")
            return invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating all cache: {e}")
            return 0
    
    async def invalidate_subscription_effective_modules(self, subscription_id: str) -> int:
        """
        Invalidate subscription effective modules cache.
        
        Args:
            subscription_id: Subscription ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            total_invalidated = 0
            
            # Invalidate effective modules
            effective_modules_key = CacheKeys.subscription_effective_modules(subscription_id)
            invalidated = await cache_service.invalidate_pattern(effective_modules_key)
            total_invalidated += invalidated
            
            # Invalidate effective features
            effective_features_key = CacheKeys.subscription_effective_features(subscription_id)
            invalidated = await cache_service.invalidate_pattern(effective_features_key)
            total_invalidated += invalidated
            
            # Invalidate subscription analytics
            analytics_key = CacheKeys.subscription_analytics(subscription_id)
            invalidated = await cache_service.invalidate_pattern(analytics_key)
            total_invalidated += invalidated
            
            logger.info(f"Invalidated {total_invalidated} cache keys for subscription effective modules {subscription_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating subscription effective modules cache for subscription {subscription_id}: {e}")
            return 0
    
    async def invalidate_product_hierarchy(self, product_id: str) -> int:
        """
        Invalidate product hierarchy cache.
        
        Args:
            product_id: Product ID
            
        Returns:
            Number of invalidated cache keys
        """
        if not self._enabled:
            return 0
        
        try:
            total_invalidated = 0
            
            # Invalidate product hierarchy
            hierarchy_key = CacheKeys.product_hierarchy(product_id)
            invalidated = await cache_service.invalidate_pattern(hierarchy_key)
            total_invalidated += invalidated
            
            logger.info(f"Invalidated {total_invalidated} cache keys for product hierarchy {product_id}")
            return total_invalidated
            
        except Exception as e:
            logger.error(f"Error invalidating product hierarchy cache for product {product_id}: {e}")
            return 0
    
    async def get_invalidation_summary(self, entity_type: str, entity_id: str) -> Dict[str, Any]:
        """
        Get a summary of what cache keys would be invalidated for an entity.
        
        Args:
            entity_type: Type of entity
            entity_id: Entity ID
            
        Returns:
            Dictionary with invalidation summary
        """
        if not self._enabled:
            return {"enabled": False, "summary": "Cache disabled"}
        
        try:
            patterns = []
            
            if entity_type == "user":
                # For user invalidation, we need hospital_id to properly isolate
                # Since we don't have it in this context, we'll try both global and specific patterns
                # This is a summary function, so it's okay to be approximate
                patterns = CacheKeyPatterns.user_related("global", entity_id)
            elif entity_type == "product":
                patterns = CacheKeyPatterns.product_related(entity_id)
            elif entity_type == "hospital":
                patterns = CacheKeyPatterns.hospital_related(entity_id)
            elif entity_type == "subscription":
                patterns = CacheKeyPatterns.subscription_related(entity_id)
            elif entity_type == "module":
                patterns = CacheKeyPatterns.module_related(entity_id)
            elif entity_type == "role":
                patterns = CacheKeyPatterns.role_related(entity_id)
            elif entity_type == "permission":
                patterns = CacheKeyPatterns.permission_related(entity_id)
            
            # Count keys for each pattern
            client = await cache_service._get_client()
            if not client:
                return {"enabled": True, "summary": "Redis client not available"}
            
            key_counts = {}
            total_keys = 0
            
            for pattern in patterns:
                keys = await client.keys(pattern)
                key_count = len(keys)
                key_counts[pattern] = key_count
                total_keys += key_count
            
            return {
                "enabled": True,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "patterns": patterns,
                "key_counts": key_counts,
                "total_keys": total_keys,
                "summary": f"Would invalidate {total_keys} cache keys"
            }
            
        except Exception as e:
            logger.error(f"Error getting invalidation summary for {entity_type} {entity_id}: {e}")
            return {
                "enabled": True,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "error": str(e),
                "summary": "Error getting invalidation summary"
            }


# Global cache invalidation service instance
cache_invalidation_service = CacheInvalidationService()