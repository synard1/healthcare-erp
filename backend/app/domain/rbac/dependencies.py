import logging
import uuid
from typing import List, Set
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.exceptions import ForbiddenException
from app.core.dependencies import get_current_user_payload
from app.domain.rbac.models import Role, Permission
from app.domain.rbac.services import rbac_service
from app.core.supabase_client import supabase_client

logger = logging.getLogger(__name__)

class RequirePermissions:
    """
    Dependency to check if the current user has the required permissions.
    Enforces two-layer model: requires both {module}:access AND {module}:{action}.
    Supports wildcard expansion (e.g., patients:* grants all CRUD actions).
    Uses REST API fallback when database connection fails.
    """
    def __init__(self, required_permissions: List[str]):
        self.required_permissions = set(required_permissions)

    async def __call__(
        self,
        current_payload: dict = Depends(get_current_user_payload),
        db: AsyncSession = Depends(get_db)
    ) -> bool:
        user_id = current_payload.get("sub")
        if not user_id:
            logger.error("No 'sub' claim in JWT payload")
            raise ForbiddenException(detail="Invalid token")

        # Supabase stores custom claims in user_metadata or app_metadata
        user_roles = current_payload.get("roles", [])

        if not user_roles:
            app_metadata = current_payload.get("app_metadata", {})
            user_roles = app_metadata.get("roles", [])
        if not user_roles:
            user_metadata = current_payload.get("user_metadata", {})
            user_roles = user_metadata.get("role_names", user_metadata.get("roles", []))

        # If roles are still missing (e.g., using pure Supabase JWT), fetch from REST API
        if not user_roles:
            logger.info(f"Checking REST API fallback for user_id={user_id}. Source payload: {current_payload.keys()}")
            if user_id:
                try:
                    roles_response = await supabase_client.client.get(
                        f"{supabase_client.supabase_url}/rest/v1/user_roles",
                        params={
                            "user_id": f"eq.{user_id}",
                            "select": "role_id,roles(name)"
                        },
                        headers=supabase_client.headers
                    )
                    if roles_response.status_code == 200:
                        role_data = roles_response.json()
                        # Log at debug level only to avoid exposing user-role mappings in production
                        logger.debug(f"REST API response received with {len(role_data)} records")
                        user_roles = [
                            item.get("roles", {}).get("name")
                            for item in role_data
                            if item.get("roles") and item.get("roles").get("name")
                        ]
                        logger.info(f"Dynamically fetched roles for user {user_id}: {user_roles}")
                    else:
                        logger.error(f"Failed HTTP {roles_response.status_code}: {roles_response.text}")
                except Exception as e:
                    logger.warning(f"Failed to fetch user roles dynamically from REST API: {e}")

        # Golden Rule: Superadmin bypasses everything
        if "superadmin" in user_roles:
            logger.debug(f"User {user_id} is superadmin, bypassing permission check")
            return True

        if not user_roles:
            logger.error(f"User {user_id} completely missing roles! User Roles array is empty.")
            raise ForbiddenException(detail="User has no roles assigned")

        # CRITICAL: Hospital admin bypass - they have full access to their own hospital
        # Hospital-specific data isolation is enforced at endpoint level (via hospital_id checks)
        if "hospital_admin" in user_roles:
            logger.debug(f"User {user_id} is hospital_admin, bypassing permission check (hospital isolation enforced at endpoint)")
            return True

        # NEW: Extract permissions directly from JWT token if available (for Supabase-issued tokens)
        # This avoids database queries for users with permissions in JWT
        jwt_permissions = set()
        if "permissions" in current_payload:
            jwt_permissions = set(current_payload.get("permissions", []))
            logger.debug(f"Using permissions from JWT token: {len(jwt_permissions)} permissions")
        else:
            # Check app_metadata and user_metadata for permissions
            app_meta = current_payload.get("app_metadata", {})
            user_meta = current_payload.get("user_metadata", {})
            jwt_permissions = set(app_meta.get("permissions", []) + user_meta.get("permissions", []))
            if jwt_permissions:
                logger.debug(f"Using permissions from metadata: {len(jwt_permissions)} permissions")

        # Build permission name set for quick lookup
        #优先级: 1) JWT permissions, 2) Database permissions (if needed)
        permission_names: Set[str] = set()

        # First try: Use permissions from JWT token (avoids database query)
        if jwt_permissions:
            permission_names = jwt_permissions
            logger.debug(f"Using {len(permission_names)} permissions from JWT for user {user_id}")
        else:
            # Fallback: Fetch user's effective permissions via RBAC service (includes wildcard expansion)
            try:
                user_permissions: List[Permission] = await rbac_service.get_user_permissions(user_id, db)
                permission_names = {p.name if hasattr(p, 'name') else str(p) for p in user_permissions}
                logger.debug(f"Fetched {len(permission_names)} permissions from database for user {user_id}")
            except Exception as e:
                logger.error(f"Failed to fetch permissions for user {user_id}: {e}")
                raise ForbiddenException(detail="Unable to verify permissions")

        # If no specific permissions required, allow
        if not self.required_permissions:
            logger.debug(f"No required permissions specified, allowing access for user {user_id}")
            return True

        # Two-layer enforcement: check each required permission
        missing_permissions: Set[str] = set()
        for perm in self.required_permissions:
            # Parse permission: format must be "module:action"
            if ':' not in perm:
                logger.warning(f"Invalid permission format: {perm} (expected 'module:action')")
                missing_permissions.add(perm)
                continue

            module, action = perm.split(':', 1)

            # Check for module access permission (e.g., "patients:access")
            module_access_perm = f"{module}:access"
            has_module_access = module_access_perm in permission_names

            # Check for specific action permission or wildcard
            has_action = (perm in permission_names) or (f"{module}:*" in permission_names)

            if not (has_module_access and has_action):
                missing_permissions.add(perm)
                logger.debug(
                    f"Permission check failed for user {user_id}: required={perm}, "
                    f"module_access={module_access_perm} present={has_module_access}, "
                    f"action={perm} or wildcard present={has_action}"
                )

        if missing_permissions:
            logger.warning(
                f"User {user_id} missing required permissions: {', '.join(missing_permissions)}. "
                f"User roles: {user_roles}, Available permissions: {permission_names}"
            )
            raise ForbiddenException(
                detail=f"Missing required permissions: {', '.join(sorted(missing_permissions))}"
            )

        logger.debug(f"User {user_id} passed permission check: {self.required_permissions}")
        return True

