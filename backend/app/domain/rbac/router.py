"""
RBAC Router - Role-Based Access Control endpoints using Supabase REST API.
"""
import logging
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status, Path, Path
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user_payload
from app.domain.rbac.services import RBACService
from app.core.supabase_client import supabase_client
from app.domain.rbac.menu_service import MenuService

logger = logging.getLogger(__name__)

router = APIRouter()
rbac_service = RBACService()
menu_service = MenuService()


@router.get("/permissions")
async def list_permissions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None),
    module_id: Optional[str] = Query(None),
):
    """List permissions using Supabase REST API."""
    try:
        params = {"select": "*", "offset": skip, "limit": limit, "order": "name.asc"}
        
        if search:
            params["name"] = f"ilike.%{search}%"
        
        if module_id:
            params["module_id"] = f"eq.{module_id}"
        
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/permissions",
            params=params,
            headers=supabase_client.headers
        )
        
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error listing permissions: {e}")
        return []


@router.get("/permissions/{permission_id}")
async def get_permission(permission_id: str):
    """Get a specific permission."""
    try:
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/permissions",
            params={"id": f"eq.{permission_id}", "select": "*"},
            headers=supabase_client.headers
        )
        
        if response.status_code == 200:
            data = response.json()
            return data[0] if data else None
        return None
    except Exception as e:
        logger.error(f"Error getting permission: {e}")
        return None


@router.get("/roles")
async def list_roles(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None),
):
    """List roles using Supabase REST API."""
    try:
        params = {"select": "*", "offset": skip, "limit": limit, "order": "name.asc"}
        
        if search:
            params["name"] = f"ilike.%{search}%"
        
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/roles",
            params=params,
            headers=supabase_client.headers
        )
        
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error listing roles: {e}")
        return []


@router.get("/roles/{role_id}")
async def get_role(
    role_id: str,
    include_permissions: bool = Query(False),
):
    """Get a specific role."""
    try:
        params = {"id": f"eq.{role_id}", "select": "*"}
        
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/roles",
            params=params,
            headers=supabase_client.headers
        )
        
        if response.status_code == 200:
            data = response.json()
            if not data:
                return None
            role = data[0]
            
            if include_permissions:
                perms_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/role_permissions",
                    params={
                        "role_id": f"eq.{role_id}",
                        "select": "permission_id,permissions(id,name,description)"
                    },
                    headers=supabase_client.headers
                )
                
                if perms_response.status_code == 200:
                    perm_data = perms_response.json()
                    role["permissions"] = [p.get("permissions") for p in perm_data if p.get("permissions")]
            
            return role
        return None
    except Exception as e:
        logger.error(f"Error getting role: {e}")
        return None


@router.get("/modules")
async def list_modules(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
):
    """List modules using Supabase REST API with sub_modules."""
    try:
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/modules",
            params={"select": "*", "offset": skip, "limit": limit, "order": "name.asc"},
            headers=supabase_client.headers
        )
        
        if response.status_code == 200:
            modules = response.json()
            
            # Fetch sub_modules for all modules
            sub_modules_response = await supabase_client.client.get(
                f"{supabase_client.supabase_url}/rest/v1/sub_modules",
                params={"select": "*", "order": "sort_order.asc"},
                headers=supabase_client.headers
            )
            
            if sub_modules_response.status_code == 200:
                all_sub_modules = sub_modules_response.json()
                
                # Group sub_modules by module_id
                sub_modules_by_module = {}
                for sm in all_sub_modules:
                    mod_id = sm.get("module_id")
                    if mod_id:
                        if mod_id not in sub_modules_by_module:
                            sub_modules_by_module[mod_id] = []
                        sub_modules_by_module[mod_id].append(sm)
                
                # Add sub_modules to each module
                for module in modules:
                    module_id = module.get("id")
                    module["sub_modules"] = sub_modules_by_module.get(module_id, [])
            
            return modules
        return []
    except Exception as e:
        logger.error(f"Error listing modules: {e}")
        return []


@router.get("/modules/{module_id}")
async def get_module(module_id: str):
    """Get a specific module."""
    try:
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/modules",
            params={"id": f"eq.{module_id}", "select": "*"},
            headers=supabase_client.headers
        )
        
        if response.status_code == 200:
            data = response.json()
            return data[0] if data else None
        return None
    except Exception as e:
        logger.error(f"Error getting module: {e}")
        return None


@router.get("/sub-modules")
async def list_sub_modules(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    module_id: Optional[str] = Query(None),
):
    """List sub-modules using Supabase REST API."""
    try:
        # Include joined module and features data
        params = {"select": "*,module:modules(*),features(*)", "offset": skip, "limit": limit, "order": "name.asc"}
        
        if module_id:
            params["module_id"] = f"eq.{module_id}"
        
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/sub_modules",
            params=params,
            headers=supabase_client.headers
        )
        
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error listing sub-modules: {e}")
        return []


@router.get("/features")
async def list_features(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
):
    """List features using Supabase REST API."""
    try:
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/features",
            params={"select": "*", "offset": skip, "limit": limit, "order": "name.asc"},
            headers=supabase_client.headers
        )
        
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error listing features: {e}")
        return []


# Products endpoints removed - now handled by products_router which has full CRUD operations


@router.get("/subscriptions")
async def list_subscriptions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    hospital_id: Optional[str] = Query(None),
):
    """List subscriptions using Supabase REST API."""
    try:
        params = {"select": "*", "offset": skip, "limit": limit, "order": "created_at.desc"}
        
        if hospital_id:
            params["hospital_id"] = f"eq.{hospital_id}"
        
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/subscriptions",
            params=params,
            headers=supabase_client.headers
        )
        
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error listing subscriptions: {e}")
        return []


@router.get("/menu")
async def get_menu(
    current_user: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db)
):
    """Get dynamic menu for current user based on permissions."""
    try:
        user_id = current_user.get("sub")
        if not user_id:
            return []

        # Use MenuService to build and filter menu tree
        menu = await menu_service.get_user_menu(db=db, user_id=user_id)
        return menu
    except Exception as e:
        logger.error(f"Error getting menu: {e}")
        return []


# ==================== ROLE MANAGEMENT (02-01) ====================

@router.post("/roles", status_code=status.HTTP_201_CREATED)
async def create_role(
    name: str = Query(...),
    description: Optional[str] = Query(None),
    hospital_id: Optional[uuid.UUID] = Query(None),
    is_system: bool = Query(False),
    current_user: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db)
):
    """Create a new role (superadmin only)."""
    # Only superadmin can create roles
    user_roles = [r.get("name") if isinstance(r, dict) else r.name for r in current_user.get("roles", [])]
    if "superadmin" not in user_roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only superadmin can create roles")

    try:
        role = await rbac_service.create_role(
            db=db,
            name=name,
            description=description,
            hospital_id=hospital_id,
            is_system=is_system
        )
        return role
    except Exception as e:
        logger.error(f"Error creating role: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/roles/{role_id}")
async def update_role(
    role_id: str,
    name: Optional[str] = Query(None),
    description: Optional[str] = Query(None),
    is_system: Optional[bool] = Query(None),
    current_user: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db)
):
    """Update an existing role (superadmin only)."""
    user_roles = [r.get("name") if isinstance(r, dict) else r.name for r in current_user.get("roles", [])]
    if "superadmin" not in user_roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only superadmin can update roles")

    update_data = {}
    if name is not None:
        update_data["name"] = name
    if description is not None:
        update_data["description"] = description
    if is_system is not None:
        update_data["is_system"] = is_system

    try:
        role = await rbac_service.update_role(db=db, role_id=role_id, update_data=update_data)
        return role
    except EntityNotFoundException:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating role: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(
    role_id: str,
    current_user: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db)
):
    """Delete a role (superadmin only)."""
    user_roles = [r.get("name") if isinstance(r, dict) else r.name for r in current_user.get("roles", [])]
    if "superadmin" not in user_roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only superadmin can delete roles")

    try:
        await rbac_service.delete_role(db=db, role_id=role_id)
        return None
    except EntityNotFoundException:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting role: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/roles/{role_id}/permissions")
async def assign_permission_to_role(
    role_id: str,
    permission_id: uuid.UUID = Query(...),
    current_user: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db)
):
    """Assign a permission to a role (superadmin only)."""
    user_roles = [r.get("name") if isinstance(r, dict) else r.name for r in current_user.get("roles", [])]
    if "superadmin" not in user_roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only superadmin can assign permissions")

    try:
        success = await rbac_service.assign_permission_to_role(db=db, role_id=role_id, permission_id=permission_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to assign permission")
        return {"message": "Permission assigned successfully"}
    except Exception as e:
        logger.error(f"Error assigning permission: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/roles/{role_id}/permissions/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_permission_from_role(
    role_id: str,
    permission_id: str = Path(..., description="Permission UUID"),
    current_user: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db)
):
    """Revoke a permission from a role (superadmin only)."""
    user_roles = [r.get("name") if isinstance(r, dict) else r.name for r in current_user.get("roles", [])]
    if "superadmin" not in user_roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only superadmin can revoke permissions")

    try:
        success = await rbac_service.revoke_permission_from_role(db=db, role_id=role_id, permission_id=permission_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Permission not found or not assigned")
        return None
    except Exception as e:
        logger.error(f"Error revoking permission: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
