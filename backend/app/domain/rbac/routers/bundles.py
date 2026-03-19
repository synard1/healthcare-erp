import uuid
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException

from app.core.dependencies import get_current_user_payload
from app.core.supabase_client import supabase_client
from app.domain.rbac import schemas
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.core.cache.cache_keys import CacheTTL

logger = logging.getLogger(__name__)
router = APIRouter()

# ==================== PRODUCT BUNDLE OPERATIONS ====================

@router.get("/bundles", response_model=List[schemas.ProductBundleResponse])
async def list_bundles(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None, description="Search bundles by name or description"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    current_user: dict = Depends(get_current_user_payload)
):
    """List all product bundles with caching using Supabase REST API."""
    cache_key = "rbac:product_bundles:list"
    cached = await hybrid_cache_service.get(cache_key)
    if cached:
        return cached

    try:
        params = {"select": "*,items:product_bundle_items(*,product:products(*),included_plan:product_plans(*))", "offset": skip, "limit": limit, "order": "sort_order.asc,name.asc"}
        
        if search:
            params["or"] = f"(name.ilike.%{search}%,description.ilike.%{search}%)"
            
        if is_active is not None:
            params["is_active"] = f"eq.{str(is_active).lower()}"
            
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/product_bundles",
            params=params,
            headers=supabase_client.headers
        )
        
        bundles = response.json() if response.status_code == 200 else []
        await hybrid_cache_service.set(cache_key, bundles, CacheTTL.PRODUCT_DATA)
        return bundles
    except Exception as e:
        logger.error(f"Error listing bundles: {e}")
        return []


@router.post("/bundles", response_model=schemas.ProductBundleResponse, status_code=status.HTTP_201_CREATED)
async def create_bundle(
    bundle_in: schemas.ProductBundleCreate,
    current_user: dict = Depends(get_current_user_payload)
):
    """Create a new product bundle."""
    if "superadmin" not in current_user.get("roles", []):
         raise HTTPException(status_code=403, detail="Only superadmin can create product bundles")
         
    try:
        bundle_data = bundle_in.model_dump(exclude={"product_ids"})
        
        response = await supabase_client.client.post(
            f"{supabase_client.supabase_url}/rest/v1/product_bundles",
            json=bundle_data,
            headers={"Prefer": "return=representation", **supabase_client.headers}
        )
        
        if response.status_code not in (200, 201):
            logger.error(f"Error creating bundle: {response.text}")
            raise HTTPException(status_code=400, detail="Failed to create bundle")
            
        created_bundle = response.json()[0]
        bundle_id = created_bundle["id"]
        
        if bundle_in.product_ids:
            records = [
                {
                    "bundle_id": bundle_id,
                    "product_id": str(p_id),
                    "sort_order": i
                } for i, p_id in enumerate(bundle_in.product_ids)
            ]
            
            await supabase_client.client.post(
                f"{supabase_client.supabase_url}/rest/v1/product_bundle_items",
                json=records,
                headers={"Prefer": "return=representation", **supabase_client.headers}
            )
            
        
        await hybrid_cache_service.delete("rbac:product_bundles:list")
        # return full loaded
        get_response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/product_bundles",
            params={"id": f"eq.{bundle_id}", "select": "*,items:product_bundle_items(*,product:products(*),included_plan:product_plans(*))"},
            headers=supabase_client.headers
        )
        return get_response.json()[0] if get_response.status_code == 200 and get_response.json() else created_bundle
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating bundle: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/bundles/{bundle_id}", response_model=schemas.ProductBundleResponse)
async def get_bundle(
    bundle_id: str,
    current_user: dict = Depends(get_current_user_payload)
):
    """Get a specific product bundle."""
    cache_key = f"rbac:product_bundles:{bundle_id}"
    cached = await hybrid_cache_service.get(cache_key)
    if cached:
        return cached

    try:
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/product_bundles",
            params={"id": f"eq.{bundle_id}", "select": "*,items:product_bundle_items(*,product:products(*),included_plan:product_plans(*))"},
            headers=supabase_client.headers
        )
        
        if response.status_code == 200 and response.json():
            bundle = response.json()[0]
            await hybrid_cache_service.set(cache_key, bundle, CacheTTL.PRODUCT_DATA)
            return bundle
            
        raise HTTPException(status_code=404, detail="Product bundle not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting bundle: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/bundles/{bundle_id}", response_model=schemas.ProductBundleResponse)
async def update_bundle(
    bundle_id: str,
    bundle_in: schemas.ProductBundleUpdate,
    current_user: dict = Depends(get_current_user_payload)
):
    """Update a specific product bundle."""
    if "superadmin" not in current_user.get("roles", []):
         raise HTTPException(status_code=403, detail="Only superadmin can update product bundles")
         
    try:
        update_data = bundle_in.model_dump(exclude_unset=True)
        response = await supabase_client.client.patch(
            f"{supabase_client.supabase_url}/rest/v1/product_bundles",
            params={"id": f"eq.{bundle_id}"},
            json=update_data,
            headers={"Prefer": "return=representation", **supabase_client.headers}
        )
        
        if response.status_code not in (200, 204):
            logger.error(f"Error updating bundle: {response.text}")
            raise HTTPException(status_code=400, detail="Failed to update bundle")
            
        await hybrid_cache_service.delete("rbac:product_bundles:list")
        await hybrid_cache_service.delete(f"rbac:product_bundles:{bundle_id}")
        
        # Return updated with relations
        return await get_bundle(bundle_id=bundle_id, current_user=current_user)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating bundle: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/bundles/{bundle_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bundle(
    bundle_id: str,
    current_user: dict = Depends(get_current_user_payload)
):
    """Delete a specific product bundle."""
    if "superadmin" not in current_user.get("roles", []):
         raise HTTPException(status_code=403, detail="Only superadmin can delete product bundles")
         
    try:
        response = await supabase_client.client.delete(
            f"{supabase_client.supabase_url}/rest/v1/product_bundles",
            params={"id": f"eq.{bundle_id}"},
            headers=supabase_client.headers
        )
        if response.status_code not in (200, 204):
            logger.error(f"Error deleting bundle: {response.text}")
            raise HTTPException(status_code=400, detail="Failed to delete bundle")
            
        await hybrid_cache_service.delete("rbac:product_bundles:list")
        await hybrid_cache_service.delete(f"rbac:product_bundles:{bundle_id}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting bundle: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bundles/{bundle_id}/products/{product_id}", response_model=schemas.ProductBundleItemResponse)
async def add_product_to_bundle(
    bundle_id: str,
    product_id: str,
    plan_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user_payload)
):
    """Add a product to a specific bundle."""
    if "superadmin" not in current_user.get("roles", []):
         raise HTTPException(status_code=403, detail="Only superadmin can modify product bundles")
         
    try:
        item = {
            "bundle_id": bundle_id,
            "product_id": product_id
        }
        if plan_id:
            item["included_plan_id"] = plan_id
            
        response = await supabase_client.client.post(
            f"{supabase_client.supabase_url}/rest/v1/product_bundle_items",
            json=item,
            headers={"Prefer": "return=representation", **supabase_client.headers}
        )
        
        if response.status_code not in (200, 201):
            logger.error(f"Error adding product to bundle: {response.text}")
            raise HTTPException(status_code=400, detail="Failed to add product to bundle")
            
        created_item = response.json()[0]
        
        await hybrid_cache_service.delete("rbac:product_bundles:list")
        await hybrid_cache_service.delete(f"rbac:product_bundles:{bundle_id}")
        
        # Load relationships for response
        get_resp = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/product_bundle_items",
            params={"id": f"eq.{created_item['id']}", "select": "*,product:products(*),included_plan:product_plans(*)"},
            headers=supabase_client.headers
        )
        
        return get_resp.json()[0] if get_resp.status_code == 200 and get_resp.json() else created_item
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding product to bundle: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/bundles/{bundle_id}/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_product_from_bundle(
    bundle_id: str,
    product_id: str,
    current_user: dict = Depends(get_current_user_payload)
):
    """Remove a product from a specific bundle."""
    if "superadmin" not in current_user.get("roles", []):
         raise HTTPException(status_code=403, detail="Only superadmin can modify product bundles")
         
    try:
        response = await supabase_client.client.delete(
            f"{supabase_client.supabase_url}/rest/v1/product_bundle_items",
            params={"bundle_id": f"eq.{bundle_id}", "product_id": f"eq.{product_id}"},
            headers=supabase_client.headers
        )
        if response.status_code not in (200, 204):
            logger.error(f"Error removing product from bundle: {response.text}")
            raise HTTPException(status_code=400, detail="Failed to remove product from bundle")
            
        await hybrid_cache_service.delete("rbac:product_bundles:list")
        await hybrid_cache_service.delete(f"rbac:product_bundles:{bundle_id}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing product from bundle: {e}")
        raise HTTPException(status_code=500, detail=str(e))
