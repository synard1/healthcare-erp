"""
RBAC Services - Business logic for Role-Based Access Control operations.
Provides comprehensive RBAC functionality with caching integration.
"""

import uuid
from typing import List, Optional, Dict, Any, Set
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload

from app.domain.users.models import User
from app.domain.rbac.models import (
    Role, Permission, role_permissions, user_roles
)
from app.domain.rbac.cache.cache_service import cache_service
from app.domain.rbac.cache.cache_keys import CacheKeys, CacheTTL
from app.domain.rbac.cache.invalidation import cache_invalidation_service
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException


# Module-level function for wildcard expansion (used by tests and other modules)
def expand_wildcard_permission(permission_name: str) -> List[str]:
    """Expand a wildcard permission into specific actions."""
    parts = permission_name.split(":")
    if len(parts) != 2 or parts[1] != "*":
        return [permission_name]
    module = parts[0]
    actions = ["read", "create", "update", "delete"]
    return [f"{module}:{action}" for action in actions]


class RBACService:
    """Service for RBAC operations with caching."""

    def __init__(self):
        self.cache_service = cache_service
        self.invalidation_service = cache_invalidation_service

    # ==================== WILDCARD EXPANSION ====================

    def expand_wildcard_permissions(self, permission_name: str) -> List[str]:
        """
        Expand a wildcard permission into specific actions.

        Example:
            "patients:*" -> ["patients:read", "patients:create", "patients:update", "patients:delete"]

        Args:
            permission_name: Permission string with format "module:action" or "module:*"

        Returns:
            List of expanded permission names
        """
        parts = permission_name.split(":")
        if len(parts) != 2 or parts[1] != "*":
            return [permission_name]  # Not a wildcard, return as-is

        module = parts[0]
        actions = ["read", "create", "update", "delete"]
        return [f"{module}:{action}" for action in actions]

    # ==================== USER PERMISSIONS ====================

    async def get_user_permissions(self, user_id: str, hospital_id: str, db: AsyncSession) -> List[Permission]:
        """
        Get all permissions for a user (via role-based association).
        Includes wildcard expansion: e.g., "patients:*" expands to all CRUD actions.
        Cache: 5 minutes
        Returns: List of Permission objects and lightweight dicts for expanded permissions.

        Args:
            user_id: User ID
            hospital_id: Hospital ID for tenant isolation (required for cache key)
        """
        cache_key = CacheKeys.user_permissions(hospital_id, user_id)

        # Try cache first
        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached

        # Get user's role IDs via user_roles association table
        user_roles_query = select(user_roles.c.role_id).filter(
            user_roles.c.user_id == user_id
        )
        user_roles_result = await db.execute(user_roles_query)
        role_ids = {row[0] for row in user_roles_result.fetchall()}

        if not role_ids:
            return []

        # Get permissions from all roles via role_permissions association table
        perms_query = select(Permission).join(
            role_permissions, role_permissions.c.permission_id == Permission.id
        ).filter(
            role_permissions.c.role_id.in_(role_ids)
        ).distinct()

        perms_result = await db.execute(perms_query)
        permissions = list(perms_result.scalars().all())

        # Expand wildcards and build final list with lightweight objects for expansions
        expanded_permissions: List = []
        wildcard_modules: Set[str] = set()

        # First pass: collect explicit permissions and identify wildcards
        for perm in permissions:
            expanded_permissions.append(perm)
            if perm.name.endswith(':*'):
                module = perm.name.split(':', 1)[0]
                wildcard_modules.add(module)

        # Second pass: create expanded virtual permissions for each wildcard
        # These are lightweight dict-like objects with 'name' attribute
        for module in wildcard_modules:
            for action in ['read', 'create', 'update', 'delete']:
                expanded_name = f"{module}:{action}"
                # Create a simple object with 'name' attribute for consistency
                class ExpandedPermission:
                    def __init__(self, name: str):
                        self.name = name
                expanded_permissions.append(ExpandedPermission(expanded_name))

        # Cache the result
        await self.cache_service.set(cache_key, expanded_permissions, CacheTTL.PERMISSIONS)

        return expanded_permissions

    async def get_user_module_access(self, user_id: str, hospital_id: str, db: AsyncSession) -> Set[str]:
        """
        Get the set of module names where the user has `{module}:access` permission.
        Used for UI menu filtering and quick access checks.
        Cache: 5 minutes (separate cache key from full permissions)

        Args:
            user_id: User ID
            hospital_id: Hospital ID for tenant isolation (required for cache key)
        """
        from typing import Set  # Local import to avoid circular if already imported

        cache_key = CacheKeys.user_permissions(hospital_id, user_id) + ":access"

        # Try cache first
        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached

        # Get all user permissions (includes wildcard expansion)
        permissions = await self.get_user_permissions(user_id, hospital_id, db)

        # Extract modules with :access permission
        access_modules: Set[str] = set()
        for perm in permissions:
            if hasattr(perm, 'name'):
                name = perm.name
            else:
                name = str(perm)

            if name.endswith(':access'):
                module = name.split(':', 1)[0]
                access_modules.add(module)
            # Wildcard grants actions but NOT access - access must be explicit

        # Cache the result
        await self.cache_service.set(cache_key, access_modules, CacheTTL.PERMISSIONS)

        return access_modules

    async def has_permission(self, user_id: str, permission_key: str, db: AsyncSession) -> bool:
        """Check if user has a specific permission (supports wildcard matching)."""
        permissions = await self.get_user_permissions(user_id, db)
        for p in permissions:
            # Direct match
            if p.name == permission_key:
                return True
            # Wildcard match: if permission is "module:*" and target is "module:action"
            if p.name.endswith(":*"):
                expanded = self.expand_wildcard_permissions(p.name)
                if permission_key in expanded:
                    return True
        return False
    
    async def assign_user_permission(self, user_id: str, permission_id: uuid.UUID, db: AsyncSession) -> bool:
        """
        Assign a permission to a user by assigning a role containing it.
        Note: Direct user-permission assignments are not supported;
        permissions are inherited from roles only.
        """
        # This is a no-op since we don't have a user_permissions table
        # Permissions are inherited from roles only
        return False
    
    async def revoke_user_permission(self, user_id: str, permission_id: uuid.UUID, db: AsyncSession) -> bool:
        """
        Revoke a permission from a user.
        Note: Direct user-permission revocation is not supported;
        permissions are inherited from roles only.
        """
        # This is a no-op since we don't have a user_permissions table
        return False
    
    # ==================== ROLE PERMISSIONS ====================
    
    async def get_role_permissions(self, role_id: str, db: AsyncSession) -> List[Permission]:
        """
        Get all permissions for a role.
        Cache: 30 minutes
        """
        cache_key = CacheKeys.role_permissions(role_id)
        
        # Try cache first
        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached
        
        # Get role permissions via association table
        query = select(Permission).join(
            role_permissions, role_permissions.c.permission_id == Permission.id
        ).filter(role_permissions.c.role_id == role_id)
        
        result = await db.execute(query)
        permissions = list(result.scalars().all())
        
        # Cache the result
        await self.cache_service.set(cache_key, permissions, CacheTTL.PERMISSIONS)
        
        return permissions
    
    async def assign_role_permission(self, role_id: str, permission_id: uuid.UUID, db: AsyncSession) -> bool:
        """
        Assign a permission to a role.
        Cache Invalidation: Clears role permissions and user permissions cache
        """
        # Check if already assigned
        existing_query = select(role_permissions).filter(
            role_permissions.c.role_id == role_id,
            role_permissions.c.permission_id == permission_id
        )
        existing_result = await db.execute(existing_query)
        if existing_result.first():
            return False  # Already assigned
        
        # Create role permission via association table
        await db.execute(
            role_permissions.insert().values(
                role_id=role_id, permission_id=permission_id
            )
        )
        await db.commit()
        
        # Invalidate role permissions cache
        await self.invalidation_service.invalidate_role_permissions(role_id)
        
        return True
    
    async def revoke_role_permission(self, role_id: str, permission_id: uuid.UUID, db: AsyncSession) -> bool:
        """
        Revoke a permission from a role.
        Cache Invalidation: Clears role permissions and user permissions cache
        """
        existing = await db.execute(
            select(role_permissions).filter(
                role_permissions.c.role_id == role_id,
                role_permissions.c.permission_id == permission_id
            )
        )
        if not existing.first():
            return False
        
        await db.execute(
            role_permissions.delete().where(
                (role_permissions.c.role_id == role_id) &
                (role_permissions.c.permission_id == permission_id)
            )
        )
        await db.commit()
        
        # Invalidate role permissions cache
        await self.invalidation_service.invalidate_role_permissions(role_id)
        
        return True
    
    # ==================== USER ROLE MANAGEMENT ====================
    
    async def get_user_roles(self, user_id: str, db: AsyncSession) -> List[Role]:
        """Get all roles for a user."""
        query = select(Role).join(
            user_roles, user_roles.c.role_id == Role.id
        ).filter(user_roles.c.user_id == user_id)
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    async def assign_user_to_role(self, user_id: str, role_id: str, db: AsyncSession) -> bool:
        """
        Assign a user to a role.
        Cache Invalidation: Clears user permissions cache
        """
        # Check if already assigned
        existing_query = select(user_roles).filter(
            user_roles.c.user_id == user_id,
            user_roles.c.role_id == role_id
        )
        existing_result = await db.execute(existing_query)
        if existing_result.first():
            return False  # Already assigned
        
        # Create user role assignment via association table
        await db.execute(
            user_roles.insert().values(user_id=user_id, role_id=role_id)
        )
        await db.commit()
        
        # Invalidate user permissions cache
        await self.invalidation_service.invalidate_user_permissions(user_id)
        
        return True
    
    async def remove_user_from_role(self, user_id: str, role_id: str, db: AsyncSession) -> bool:
        """
        Remove a user from a role.
        Cache Invalidation: Clears user permissions cache
        """
        existing = await db.execute(
            select(user_roles).filter(
                user_roles.c.user_id == user_id,
                user_roles.c.role_id == role_id
            )
        )
        if not existing.first():
            return False

        await db.execute(
            user_roles.delete().where(
                (user_roles.c.user_id == user_id) &
                (user_roles.c.role_id == role_id)
            )
        )
        await db.commit()

        # Invalidate user permissions cache
        await self.invalidation_service.invalidate_user_permissions(user_id)

        return True

    # ==================== ROLE MANAGEMENT ====================

    async def create_role(
        self,
        db: AsyncSession,
        name: str,
        description: Optional[str] = None,
        hospital_id: Optional[uuid.UUID] = None,
        is_system: bool = False
    ) -> Role:
        """
        Create a new role.

        Args:
            db: Database session
            name: Role name (must be unique within hospital or globally if hospital_id is None)
            description: Optional role description
            hospital_id: Hospital ID (None for superadmin global roles)
            is_system: Mark as system role (cannot be deleted/modified)

        Returns:
            Created Role object

        Raises:
            EntityAlreadyExistsException: If role name already exists within the same scope
        """
        # Check for existing role with same name within same hospital scope
        stmt = select(Role).where(
            and_(
                func.lower(Role.name) == name.lower(),
                Role.hospital_id == hospital_id
            )
        )
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            raise EntityAlreadyExistsException(
                f"Role '{name}' already exists for this hospital"
            )

        role = Role(
            name=name,
            description=description,
            hospital_id=hospital_id,
            is_system=is_system
        )
        db.add(role)
        await db.commit()
        await db.refresh(role)

        return role

    async def update_role(
        self,
        db: AsyncSession,
        role_id: str,
        update_data: dict
    ) -> Role:
        """
        Update an existing role.

        Args:
            db: Database session
            role_id: Role ID to update
            update_data: Dictionary with fields to update (name, description, is_system?)

        Returns:
            Updated Role object

        Raises:
            EntityNotFoundException: If role not found
            ForbiddenException: If trying to modify is_system on a system role
            EntityAlreadyExistsException: If new name conflicts with existing role in same hospital
        """
        stmt = select(Role).where(Role.id == role_id)
        result = await db.execute(stmt)
        role = result.scalar_one_or_none()

        if not role:
            from app.core.exceptions import EntityNotFoundException
            raise EntityNotFoundException(f"Role with ID {role_id} not found")

        # Prevent modifying is_system flag on system roles
        if "is_system" in update_data and update_data["is_system"] != role.is_system:
            if role.is_system:
                from app.core.exceptions import ForbiddenException
                raise ForbiddenException("Cannot modify is_system flag on system roles")

        # Check name uniqueness if changing name
        if "name" in update_data and update_data["name"] != role.name:
            stmt = select(Role).where(
                and_(
                    func.lower(Role.name) == update_data["name"].lower(),
                    Role.hospital_id == role.hospital_id,
                    Role.id != role_id
                )
            )
            result = await db.execute(stmt)
            existing = result.scalar_one_or_none()
            if existing:
                raise EntityAlreadyExistsException(
                    f"Role name '{update_data['name']}' already exists in this hospital"
                )

        # Apply updates
        for field, value in update_data.items():
            if field in ["name", "description", "is_system"] and value is not None:
                setattr(role, field, value)

        await db.commit()
        await db.refresh(role)

        # Invalidate role permissions cache
        await self.invalidation_service.invalidate_role_permissions(str(role_id))

        return role

    async def delete_role(self, db: AsyncSession, role_id: str) -> bool:
        """
        Delete a role.

        Args:
            db: Database session
            role_id: Role ID to delete

        Returns:
            True if deleted

        Raises:
            EntityNotFoundException: If role not found
            ForbiddenException: If trying to delete a system role
        """
        stmt = select(Role).where(Role.id == role_id)
        result = await db.execute(stmt)
        role = result.scalar_one_or_none()

        if not role:
            from app.core.exceptions import EntityNotFoundException
            raise EntityNotFoundException(f"Role with ID {role_id} not found")

        if role.is_system:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException("Cannot delete system roles")

        # Delete role (cascade will handle role_permissions association)
        await db.delete(role)
        await db.commit()

        # Invalidate role permissions cache
        await self.invalidation_service.invalidate_role_permissions(role_id)

        return True

    async def assign_permission_to_role(
        self,
        db: AsyncSession,
        role_id: str,
        permission_id: uuid.UUID
    ) -> bool:
        """
        Assign a permission to a role.
        Cache Invalidation: Clears role permissions and user permissions cache
        """
        # Check if role exists (to fail fast)
        role_stmt = select(Role).where(Role.id == role_id)
        role_result = await db.execute(role_stmt)
        if not role_result.first():
            return False

        # Check if permission exists
        perm_stmt = select(Permission).where(Permission.id == permission_id)
        perm_result = await db.execute(perm_stmt)
        if not perm_result.first():
            return False

        # Check if already assigned
        existing_query = select(role_permissions).filter(
            role_permissions.c.role_id == role_id,
            role_permissions.c.permission_id == permission_id
        )
        existing_result = await db.execute(existing_query)
        if existing_result.first():
            return False  # Already assigned

        # Create role permission via association table
        await db.execute(
            role_permissions.insert().values(
                role_id=role_id, permission_id=permission_id
            )
        )
        await db.commit()

        # Invalidate role permissions cache
        await self.invalidation_service.invalidate_role_permissions(role_id)

        return True

    async def revoke_permission_from_role(
        self,
        db: AsyncSession,
        role_id: str,
        permission_id: uuid.UUID
    ) -> bool:
        """
        Revoke a permission from a role.
        Cache Invalidation: Clears role permissions and user permissions cache
        """
        existing = await db.execute(
            select(role_permissions).filter(
                role_permissions.c.role_id == role_id,
                role_permissions.c.permission_id == permission_id
            )
        )
        if not existing.first():
            return False

        await db.execute(
            role_permissions.delete().where(
                (role_permissions.c.role_id == role_id) &
                (role_permissions.c.permission_id == permission_id)
            )
        )
        await db.commit()

        # Invalidate role permissions cache
        await self.invalidation_service.invalidate_role_permissions(role_id)

        return True

    
    # ==================== PERMISSION GROUPS ====================
    
    async def get_permission_group_permissions(self, group_id: str, db: AsyncSession) -> List[Permission]:
        """Get all permissions for a permission group (by permission_group_name)."""
        query = select(Permission).filter(
            Permission.permission_group_name == group_id
        )
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    async def assign_permission_to_group(self, group_id: str, permission_id: uuid.UUID, db: AsyncSession) -> bool:
        """Assign a permission to a permission group by setting its permission_group_name."""
        query = select(Permission).filter(Permission.id == permission_id)
        result = await db.execute(query)
        permission = result.scalar_one_or_none()
        
        if not permission:
            return False
        
        permission.permission_group_name = group_id
        await db.commit()
        
        return True
    
    # ==================== SUBSCRIPTION FEATURES ====================
    
    async def get_user_subscription_features(self, user_id: str, hospital_id: str, db: AsyncSession) -> List[str]:
        """
        Get all features available to a user based on their hospital's subscription.
        Cache: 30 minutes
        """
        cache_key = CacheKeys.subscription_effective_features(hospital_id)
        
        # Try cache first
        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached
        
        # For now, return empty list - subscription features are handled
        # via the Supabase REST API layer
        features: list[str] = []
        
        # Cache the result
        await self.cache_service.set(cache_key, features, CacheTTL.SUBSCRIPTIONS)
        
        return features
    
    async def has_feature(self, user_id: str, hospital_id: str, feature_key: str, db: AsyncSession) -> bool:
        """Check if user has access to a specific feature."""
        features = await self.get_user_subscription_features(user_id, hospital_id, db)
        return feature_key in features
    
    # ==================== CACHE MANAGEMENT ====================
    
    async def warm_cache(self, db: AsyncSession) -> Dict[str, int]:
        """Warm up commonly accessed cache entries."""
        warmed = {
            "user_permissions": 0,
            "role_permissions": 0,
            "menus": 0,
            "subscription_features": 0,
        }
        
        # Warm role permissions cache for all roles
        try:
            roles_result = await db.execute(select(Role))
            roles = list(roles_result.scalars().all())
            for role in roles:
                try:
                    await self.get_role_permissions(str(role.id), db)
                    warmed["role_permissions"] += 1
                except Exception:
                    pass
        except Exception:
            pass
        
        return warmed
    
    async def clear_user_cache(self, user_id: str) -> int:
        """Clear all cache entries for a specific user."""
        return await self.invalidation_service.invalidate_user(user_id)
    
    async def clear_role_cache(self, role_id: str) -> int:
        """Clear all cache entries for a specific role."""
        return await self.invalidation_service.invalidate_role(role_id)
    
    async def clear_menu_cache(self, hospital_id: Optional[str] = None, user_id: Optional[str] = None) -> int:
        """Clear menu cache for specific user/hospital or all."""
        return await self.invalidation_service.invalidate_menu(hospital_id, user_id)


# Global RBAC service instance
rbac_service = RBACService()