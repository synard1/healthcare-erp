"""
Users Services - User management business logic using Supabase REST API.
Provides comprehensive user management with caching integration.
"""

import uuid
import logging
from typing import List, Optional, Dict, Any
from app.core.supabase_client import supabase_client
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.core.cache.cache_keys import CacheTTL
from app.core.exceptions import EntityNotFoundException

logger = logging.getLogger(__name__)


def _user_from_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Convert Supabase user dict to response format"""
    roles = []
    if "user_roles" in data:
        for ur in data["user_roles"]:
            if isinstance(ur, dict) and "roles" in ur and isinstance(ur["roles"], dict):
                roles.append(ur["roles"])

    hospital_name = None
    hospital_code = None
    if "hospitals" in data and isinstance(data["hospitals"], dict):
        hospital_name = data["hospitals"].get("name")
        hospital_code = data["hospitals"].get("code")

    return {
        "id": data.get("id"),
        "email": data.get("email"),
        "full_name": data.get("full_name", data.get("email", "").split("@")[0]),
        "is_active": data.get("is_active", True),
        "hospital_id": data.get("hospital_id"),
        "hospital_name": hospital_name,
        "hospital_code": hospital_code,
        "department": data.get("department"),
        "created_at": data.get("created_at"),
        "roles": roles,
    }


class UsersService:
    """Service for user management operations using Supabase REST API."""

    def __init__(self):
        self.cache_service = hybrid_cache_service
        self.supabase = supabase_client
    
    async def list_users(
        self,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        hospital_id: Optional[str] = None,
        is_active: Optional[bool] = None,
        exclude_superadmin: bool = False,
    ) -> List[Dict[str, Any]]:
        """
        List users with filtering and pagination using Supabase REST API.
        """
        # Build cache key that includes all filter parameters
        hospital_id_str = hospital_id or "all"
        is_active_str = str(is_active) if is_active is not None else "all"
        search_str = search[:50] if search else "all"  # Limit search length for cache key
        cache_key = f"users:list:{skip}:{limit}:{hospital_id_str}:{is_active_str}:{search_str}:{exclude_superadmin}"

        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached

        try:
            params = {
                "select": "*,user_roles(roles(id,name)),hospitals(id,name)",
                "offset": skip,
                "limit": limit,
                "order": "created_at.desc"
            }
            
            if search:
                params["or"] = f"(full_name.ilike.%{search}%,email.ilike.%{search}%)"
            
            if hospital_id:
                params["hospital_id"] = f"eq.{hospital_id}"
            
            if is_active is not None:
                params["is_active"] = f"eq.{is_active}"
            
            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/users",
                params=params,
                headers=self.supabase.headers
            )
            
            if response.status_code == 200:
                users = [_user_from_dict(u) for u in response.json()]

                # Filter out superadmin users if requested
                if exclude_superadmin:
                    users = [u for u in users if not any(
                        role.get('name') == 'superadmin' for role in u.get('roles', [])
                    )]

                await self.cache_service.set(cache_key, users, CacheTTL.USER_DATA)
                return users
            
            logger.error(f"Failed to list users: {response.status_code} {response.text}")
            return []
            
        except Exception as e:
            logger.error(f"Error listing users: {e}")
            return []
    
    async def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get user by ID using Supabase REST API.
        """
        cache_key = f"users:profile:{user_id}"
        
        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached
        
        try:
            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/users",
                params={"id": f"eq.{user_id}", "select": "*,user_roles(roles(id,name)),hospitals(id,name)"},
                headers=self.supabase.headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if data:
                    user = _user_from_dict(data[0])
                    await self.cache_service.set(cache_key, user, CacheTTL.USER_DATA)
                    return user
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting user {user_id}: {e}")
            return None
    
    async def create_user(
        self, 
        email: str, 
        name: str, 
        hospital_id: Optional[str] = None,
        is_active: bool = True,
    ) -> Dict[str, Any]:
        """
        Create a new user using Supabase REST API.
        """
        try:
            user_data = {
                "email": email,
                "full_name": name,
                "is_active": is_active,
            }
            
            if hospital_id:
                user_data["hospital_id"] = hospital_id
            
            headers = self.supabase.headers.copy()
            headers["Prefer"] = "return=representation"
            
            response = await self.supabase.client.post(
                f"{self.supabase.supabase_url}/rest/v1/users",
                params={"select": "*,user_roles(roles(id,name)),hospitals(id,name)"},
                json=user_data,
                headers=headers
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                return _user_from_dict(data[0] if isinstance(data, list) and data else data)
            
            logger.error(f"Failed to create user: {response.status_code} {response.text}")
            raise Exception(f"Failed to create user: {response.text}")
            
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            raise
    
    async def update_user(
        self, 
        user_id: str, 
        update_data: Dict[str, Any], 
    ) -> Dict[str, Any]:
        """
        Update user using Supabase REST API.
        """
        try:
            if update_data:
                response = await self.supabase.client.patch(
                    f"{self.supabase.supabase_url}/rest/v1/users",
                    params={"id": f"eq.{user_id}"},
                    json=update_data,
                    headers=self.supabase.headers
                )
                
                if response.status_code not in [200, 204]:
                    logger.error(f"Failed to update user: {response.status_code} {response.text}")
                    raise Exception(f"Failed to update user: {response.text}")
                
            return await self.get_user(user_id)
            
        except Exception as e:
            logger.error(f"Error updating user {user_id}: {e}")
            raise
    
    async def delete_user(self, user_id: str) -> bool:
        """
        Delete user (soft delete) using Supabase REST API.
        """
        try:
            response = await self.supabase.client.patch(
                f"{self.supabase.supabase_url}/rest/v1/users",
                params={"id": f"eq.{user_id}"},
                json={"is_active": False},
                headers=self.supabase.headers
            )
            
            if response.status_code in [200, 204]:
                # Invalidate cache
                cache_key = f"users:profile:{user_id}"
                await self.cache_service.delete(cache_key)
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error deleting user {user_id}: {e}")
            return False
    
    async def export_users_csv(
        self,
        hospital_id: Optional[str] = None,
        exclude_superadmin: bool = False,
    ) -> str:
        """Export users as CSV using Supabase REST API."""
        try:
            params = {
                "select": "id,email,full_name,is_active,created_at,hospitals(name),user_roles(roles(name))",
                "order": "full_name.asc"
            }

            if hospital_id:
                params["hospital_id"] = f"eq.{hospital_id}"

            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/users",
                params=params,
                headers=self.supabase.headers
            )

            if response.status_code == 200:
                users = response.json()

                # Filter out superadmin users if requested
                if exclude_superadmin:
                    users = [u for u in users if not any(
                        r.get("roles", {}).get("name") == "superadmin"
                        for r in u.get("user_roles", [])
                    )]

                csv_lines = ["id,email,full_name,is_active,created_at,hospital,roles"]
                for user in users:
                    hospital_name = user.get("hospitals", {}).get("name", "") if user.get("hospitals") else ""
                    roles = " | ".join([r.get("roles", {}).get("name", "") for r in user.get("user_roles", []) if r.get("roles")])
                    csv_lines.append(f"{user['id']},{user['email']},{user.get('full_name','')},{user.get('is_active',True)},{user.get('created_at','')},{hospital_name},{roles}")
                return "\n".join(csv_lines)

            return "id,email,full_name,is_active,created_at,hospital,roles"

        except Exception as e:
            logger.error(f"Error exporting users: {e}")
            return "id,email,full_name,is_active,created_at"

    async def get_user_activity_logs(
        self,
        user_id: str,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """Get activity logs for a user using Supabase REST API."""
        try:
            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/activity_logs",
                params={
                    "user_id": f"eq.{user_id}",
                    "select": "*",
                    "order": "created_at.desc",
                    "offset": skip,
                    "limit": limit
                },
                headers=self.supabase.headers
            )
            
            if response.status_code == 200:
                return response.json()
            return []
            
        except Exception as e:
            logger.error(f"Error getting activity logs: {e}")
            return []

    async def get_user_permissions(
        self,
        user_id: str,
    ) -> Dict[str, Any]:
        """Get permissions for a user using Supabase REST API."""
        try:
            roles_response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/user_roles",
                params={
                    "user_id": f"eq.{user_id}",
                    "select": "role_id,roles(id,name)"
                },
                headers=self.supabase.headers
            )
            
            if roles_response.status_code != 200:
                return {"user_id": user_id, "roles": [], "permissions": []}
            
            role_data = roles_response.json()
            roles = []
            role_ids = []
            
            for item in role_data:
                if item.get("roles"):
                    roles.append(item["roles"])
                    role_ids.append(item["roles"]["id"])
            
            permissions = []
            if role_ids:
                perms_response = await self.supabase.client.get(
                    f"{self.supabase.supabase_url}/rest/v1/role_permissions",
                    params={
                        "role_id": f"in.({','.join(role_ids)})",
                        "select": "permission_id,permissions(id,name,description)"
                    },
                    headers=self.supabase.headers
                )
                
                if perms_response.status_code == 200:
                    perm_data = perms_response.json()
                    for item in perm_data:
                        if item.get("permissions"):
                            permissions.append(item["permissions"])
            
            return {
                "user_id": user_id,
                "roles": roles,
                "permissions": permissions
            }
            
        except Exception as e:
            logger.error(f"Error getting user permissions: {e}")
            return {"user_id": user_id, "roles": [], "permissions": []}

    async def reset_user_password(
        self,
        user_id: str,
    ) -> Dict[str, str]:
        """Reset user password by admin."""
        import secrets
        import string
        from app.core.security import get_password_hash
        
        temp_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
        hashed_password = get_password_hash(temp_password)
        
        try:
            response = await self.supabase.client.patch(
                f"{self.supabase.supabase_url}/rest/v1/users",
                params={"id": f"eq.{user_id}"},
                json={"hashed_password": hashed_password},
                headers=self.supabase.headers
            )
            
            if response.status_code in [200, 204]:
                # Invalidate cache
                cache_key = f"users:profile:{user_id}"
                await self.cache_service.delete(cache_key)
                
                return {
                    "success": True,
                    "message": "Password reset successfully",
                    "temporary_password": temp_password
                }
            
            logger.error(f"Failed to reset password: {response.status_code} {response.text}")
            return {
                "success": False,
                "message": f"Failed to reset password: {response.text}"
            }
        except Exception as e:
            logger.error(f"Error resetting password: {e}")
            return {
                "success": False,
                "message": f"Error resetting password: {str(e)}"
            }

    async def get_user_roles(
        self, user_id: str
    ) -> List[Dict[str, Any]]:
        """Get all roles assigned to a user using Supabase REST API."""
        try:
            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/user_roles",
                params={
                    "user_id": f"eq.{user_id}",
                    "select": "role_id,roles(id,name,description)"
                },
                headers=self.supabase.headers
            )

            if response.status_code == 200:
                data = response.json()
                return [item["roles"] for item in data if item.get("roles")]
            return []

        except Exception as e:
            logger.error(f"Error getting user roles: {e}")
            return []

        """Get all roles assigned to a user using Supabase REST API."""
        try:
            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/user_roles",
                params={
                    "user_id": f"eq.{user_id}",
                    "select": "role_id,roles(id,name,description)"
                },
                headers=self.supabase.headers
            )
            
            if response.status_code == 200:
                data = response.json()
                return [item["roles"] for item in data if item.get("roles")]
            return []
            
        except Exception as e:
            logger.error(f"Error getting user roles: {e}")
            return []

    async def replace_user_roles_by_names(
        self,
        user_id: str,
        role_names: List[str],
    ) -> List[Dict[str, Any]]:
        """Replace roles for a user by role names using Supabase REST API."""
        try:
            # First, fetch role IDs by names
            if not role_names:
                role_ids = []
            else:
                role_names_str = ",".join(role_names)
                response = await self.supabase.client.get(
                    f"{self.supabase.supabase_url}/rest/v1/roles",
                    params={"name": f"in.({role_names_str})", "select": "id"},
                    headers=self.supabase.headers
                )
                
                if response.status_code == 200:
                    role_ids = [r["id"] for r in response.json()]
                else:
                    role_ids = []
            
            # Second, get current assigned roles
            current_roles = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/user_roles",
                params={"user_id": f"eq.{user_id}", "select": "role_id"},
                headers=self.supabase.headers
            )
            
            current_role_ids = []
            if current_roles.status_code == 200:
                current_role_ids = [r["role_id"] for r in current_roles.json()]
                
            # Compute what to add and what to remove
            roles_to_add = set(role_ids) - set(current_role_ids)
            roles_to_remove = set(current_role_ids) - set(role_ids)
            
            # Remove old roles
            for r_id in roles_to_remove:
                await self.remove_role_from_user(user_id, r_id)
                
            # Add new roles
            if roles_to_add:
                await self.assign_roles_to_user(user_id, list(roles_to_add))
                
            return await self.get_user_roles(user_id)
            
        except Exception as e:
            logger.error(f"Error replacing user roles: {e}")
            raise

    async def assign_roles_to_user(
        self,
        user_id: str,
        role_ids: List[str],
    ) -> Dict[str, Any]:
        """Assign roles to a user using Supabase REST API."""
        try:
            assigned_roles = []
            
            for role_id in role_ids:
                response = await self.supabase.client.post(
                    f"{self.supabase.supabase_url}/rest/v1/user_roles",
                    json={"user_id": user_id, "role_id": role_id},
                    headers=self.supabase.headers
                )
                
                if response.status_code in [200, 201]:
                    role_response = await self.supabase.client.get(
                        f"{self.supabase.supabase_url}/rest/v1/roles",
                        params={"id": f"eq.{role_id}", "select": "id,name"},
                        headers=self.supabase.headers
                    )
                    if role_response.status_code == 200:
                        role_data = role_response.json()
                        if role_data:
                            assigned_roles.append(role_data[0])
            
            return {
                "user_id": user_id,
                "roles": assigned_roles
            }
            
        except Exception as e:
            logger.error(f"Error assigning roles: {e}")
            raise

    async def remove_role_from_user(
        self,
        user_id: str,
        role_id: str,
    ) -> bool:
        """Remove a role from a user using Supabase REST API."""
        try:
            response = await self.supabase.client.delete(
                f"{self.supabase.supabase_url}/rest/v1/user_roles",
                params={
                    "user_id": f"eq.{user_id}",
                    "role_id": f"eq.{role_id}"
                },
                headers=self.supabase.headers
            )
            
            return response.status_code in [200, 204]
            
        except Exception as e:
            logger.error(f"Error removing role: {e}")
            return False

    # ==================== PRODUCT LICENSES ====================

    async def assign_product_license(
        self,
        user_id: str,
        product_id: str,
        hospital_id: str,
        assigned_by: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Assign a product license to a user with seat availability check.
        Uses database function to ensure atomic check-and-insert.
        Returns: {"success": bool, "message": str, "data": Optional[dict]}
        """
        try:
            # Call database function to atomically check and assign
            response = await self.supabase.client.rpc(
                f"{self.supabase.supabase_url}/rest/v1/rpc/assign_product_license",
                json={
                    "p_user_id": user_id,
                    "p_product_id": product_id,
                    "p_hospital_id": hospital_id,
                    "p_assigned_by": assigned_by
                },
                headers=self.supabase.headers
            )

            if response.status_code == 200:
                result = response.json()
                status_val = result.get("result", "error")

                if status_val == "assigned":
                    return {
                        "success": True,
                        "message": "Product license assigned successfully",
                        "data": result
                    }
                elif status_val == "already_assigned":
                    return {
                        "success": False,
                        "message": "User already has this product license",
                        "data": result
                    }
                elif status_val == "limit_exceeded":
                    # Get current count and max for detailed error
                    count_resp = await self.supabase.client.get(
                        f"{self.supabase.supabase_url}/rest/v1/rpc/get_product_license_count",
                        params={
                            "p_product_id": product_id,
                            "p_hospital_id": hospital_id
                        },
                        headers=self.supabase.headers
                    )
                    max_users_resp = await self.supabase.client.get(
                        f"{self.supabase.supabase_url}/rest/v1/rpc/get_product_plan_max_users",
                        params={
                            "p_product_id": product_id,
                            "p_hospital_id": hospital_id
                        },
                        headers=self.supabase.headers
                    )
                    max_users = None
                    if max_users_resp.status_code == 200:
                        max_data = max_users_resp.json()
                        max_users = max_data.get("max_users") if isinstance(max_data, dict) else None

                    current_count = count_resp.json() if count_resp.status_code == 200 else 0
                    return {
                        "success": False,
                        "message": f"Seat limit exceeded. Product license assignment failed.",
                        "data": {
                            "current": current_count,
                            "maximum": max_users,
                            "available": 0 if max_users is None or max_users < 0 else max(0, max_users - current_count)
                        }
                    }
                elif status_val == "no_subscription":
                    return {
                        "success": False,
                        "message": "Hospital does not have an active subscription for this product",
                        "data": result
                    }
                else:
                    return {
                        "success": False,
                        "message": f"Unknown status: {status_val}",
                        "data": result
                    }
            else:
                logger.error(f"Failed to assign product license: {response.status_code} {response.text}")
                return {
                    "success": False,
                    "message": f"Database error: {response.text}",
                    "data": None
                }

        except Exception as e:
            logger.error(f"Error assigning product license: {e}")
            return {
                "success": False,
                "message": f"Error assigning product license: {str(e)}",
                "data": None
            }

    async def remove_product_license(
        self,
        user_id: str,
        product_id: str,
    ) -> bool:
        """
        Remove a product license from a user.
        """
        try:
            response = await self.supabase.client.delete(
                f"{self.supabase.supabase_url}/rest/v1/user_product_licenses",
                params={
                    "user_id": f"eq.{user_id}",
                    "product_id": f"eq.{product_id}"
                },
                headers=self.supabase.headers
            )

            if response.status_code in [200, 204]:
                # Invalidate relevant caches
                cache_key = f"user:licenses:{user_id}"
                await self.cache_service.delete(cache_key)
                return True

            logger.error(f"Failed to remove product license: {response.status_code} {response.text}")
            return False

        except Exception as e:
            logger.error(f"Error removing product license: {e}")
            return False

    async def get_user_licenses(
        self,
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """
        Get all product licenses assigned to a user.
        """
        cache_key = f"user:licenses:{user_id}"

        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached

        try:
            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/user_product_licenses",
                params={
                    "user_id": f"eq.{user_id}",
                    "select": "*,products(*)"
                },
                headers=self.supabase.headers
            )

            if response.status_code == 200:
                licenses = response.json() or []
                await self.cache_service.set(cache_key, licenses, CacheTTL.USER_DATA)
                return licenses

            logger.error(f"Failed to get user licenses: {response.status_code} {response.text}")
            return []

        except Exception as e:
            logger.error(f"Error getting user licenses: {e}")
            return []

    async def get_hospital_product_licenses(
        self,
        hospital_id: str,
        product_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get all user licenses for a hospital, optionally filtered by product.
        Used for license management UI and seat counting.
        """
        try:
            params = {
                "hospital_id": f"eq.{hospital_id}",
                "select": "*,users(id,email,full_name,is_active),products(id,name,sku)"
            }

            if product_id:
                params["product_id"] = f"eq.{product_id}"

            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/user_product_licenses",
                params=params,
                headers=self.supabase.headers
            )

            if response.status_code == 200:
                return response.json() or []

            logger.error(f"Failed to get hospital licenses: {response.status_code} {response.text}")
            return []

        except Exception as e:
            logger.error(f"Error getting hospital licenses: {e}")
            return []


users_service = UsersService()
