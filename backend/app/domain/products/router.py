import uuid
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, Body, Request, status
from pydantic import BaseModel
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.products import schemas, services

router = APIRouter()

class ItemSearchRequest(BaseModel):
    """Request body for POST /search endpoint with complex filtering."""
    filters: Dict[str, Any] = {}
    page: int = 1
    page_size: int = 20

# Initialize service
products_service = services.products_service

def get_user_jwt_from_request(request: Request) -> Optional[str]:
    """Extract JWT token from Authorization header."""
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        return auth_header.split(' ')[1]
    return None

# ==================== CATEGORY ENDPOINTS ====================

@router.post("/categories", response_model=schemas.CategoryResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["inventory:categories:create"]))])
async def create_category(
    category_in: schemas.CategoryCreate,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Create a new item category."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        if not category_in.hospital_id:
            from app.core.exceptions import BadRequestException
            raise BadRequestException(detail="Superadmin must specify hospital_id")
        effective_hospital_id = category_in.hospital_id
    else:
        if category_in.hospital_id and category_in.hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot create category for another hospital")
        effective_hospital_id = current_user.hospital_id

    user_jwt = get_user_jwt_from_request(request)
    create_data = category_in.model_dump()
    result = await products_service.create_category(category_in=create_data, hospital_id=effective_hospital_id, user_jwt=user_jwt)
    return result

@router.get("/categories", dependencies=[Depends(RequirePermissions(["inventory:categories:view"]))])
async def list_categories(
    request: Request,
    current_user = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
    hospital_id: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1)
):
    """List all categories (global catalog)."""
    # Categories are global; do not filter by hospital_id
    user_jwt = get_user_jwt_from_request(request)
    result = await products_service.list_categories(
        skip=skip,
        limit=limit,
        hospital_id=None,  # Global categories
        is_active=is_active,
        search=search,
        page=page,
        user_jwt=user_jwt
    )
    return result

@router.get("/categories/{category_id}", response_model=schemas.CategoryResponse, dependencies=[Depends(RequirePermissions(["inventory:categories:view"]))])
async def get_category(
    category_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user),
    hospital_id: Optional[str] = Query(None)
):
    """Get a specific category by ID (global catalog)."""
    user_jwt = get_user_jwt_from_request(request)
    return await products_service.get_category(category_id=category_id, hospital_id=None, user_jwt=user_jwt)

@router.patch("/categories/{category_id}", response_model=schemas.CategoryResponse, dependencies=[Depends(RequirePermissions(["inventory:categories:update"]))])
async def update_category(
    category_id: uuid.UUID,
    category_in: schemas.CategoryUpdate,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Update a category."""
    update_data = category_in.model_dump(exclude_unset=True)
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    user_jwt = get_user_jwt_from_request(request)
    result = await products_service.update_category(
        category_id=category_id,
        update_data=update_data,
        hospital_id=effective_hospital_id,
        user_jwt=user_jwt
    )
    return result

@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["inventory:categories:delete"]))])
async def delete_category(
    category_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Soft delete a category (set is_active=False)."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    user_jwt = get_user_jwt_from_request(request)
    await products_service.soft_delete_category(
        category_id=category_id,
        hospital_id=effective_hospital_id,
        user_jwt=user_jwt
    )
    return None

# ==================== ITEM ENDPOINTS ====================

@router.post("/", response_model=schemas.ProductResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["inventory:items:create"]))])
async def create_item(
    item_in: schemas.ProductCreate,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Create a new product suite."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        if not item_in.hospital_id:
            from app.core.exceptions import BadRequestException
            raise BadRequestException(detail="Superadmin must specify hospital_id")
        effective_hospital_id = item_in.hospital_id
    else:
        if item_in.hospital_id and item_in.hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot create product for another hospital")
        effective_hospital_id = current_user.hospital_id

    user_jwt = get_user_jwt_from_request(request)
    create_data = item_in.model_dump()
    result = await products_service.create_product(product_in=create_data, hospital_id=effective_hospital_id, user_jwt=user_jwt)
    return result

@router.get("/", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def list_items(
    request: Request,
    current_user = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
    hospital_id: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1)
):
    """List all products with optional filters and pagination.
    Products are global catalog - visible to all hospitals. hospital_id filter is ignored for read."""
    # Note: Products are global catalog items. Do not filter by user's hospital.
    # If hospital_id is explicitly provided, it's used only if the user is superadmin (for their own filtering purposes),
    # but not enforced. For regular users, we pass None to get all global products.

    user_jwt = get_user_jwt_from_request(request)
    result = await products_service.list_products(
        skip=skip,
        limit=limit,
        hospital_id=None,  # Always query global products (hospital_id IS NULL)
        is_active=is_active,
        search=search,
        page=page,
        user_jwt=user_jwt
    )
    return result

@router.post("/search", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def search_items_post(
    search_req: ItemSearchRequest,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Search products with complex filters via POST body."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = search_req.filters.get('hospital_id')
    else:
        effective_hospital_id = current_user.hospital_id

    user_jwt = get_user_jwt_from_request(request)
    result = await products_service.search_products(
        filters=search_req.filters,
        skip=0,
        limit=search_req.page_size,
        hospital_id=effective_hospital_id,
        page=search_req.page,
        user_jwt=user_jwt
    )
    return result

@router.get("/{item_id}", response_model=schemas.ProductResponse, dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def get_item(
    request: Request,
    item_id: uuid.UUID,
    hospital_id: Optional[str] = Query(None),
    current_user = Depends(get_current_user)
):
    """Get a specific product by ID (global catalog)."""
    # Products are global; hospital_id filter not applied for reads
    user_jwt = get_user_jwt_from_request(request)
    return await products_service.get_product(product_id=item_id, hospital_id=None, user_jwt=user_jwt)

@router.patch("/{item_id}", response_model=schemas.ProductResponse, dependencies=[Depends(RequirePermissions(["inventory:items:update"]))])
async def update_item(
    item_id: uuid.UUID,
    item_in: schemas.ProductUpdate,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Update a product."""
    update_data = item_in.model_dump(exclude_unset=True)
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    user_jwt = get_user_jwt_from_request(request)
    result = await products_service.update_product(
        product_id=item_id,
        update_data=update_data,
        hospital_id=effective_hospital_id,
        user_jwt=user_jwt
    )
    return result

@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["inventory:items:delete"]))])
async def delete_item(
    item_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Soft delete a product (set is_active=False)."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    user_jwt = get_user_jwt_from_request(request)
    await products_service.soft_delete_product(
        product_id=item_id,
        hospital_id=effective_hospital_id,
        user_jwt=user_jwt
    )
    return None

# ==================== PRODUCT MODULES ENDPOINTS ====================
# These endpoints manage the relationship between products and modules

@router.get("/{product_id}/modules", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def get_product_modules(
    product_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Get all modules belonging to a product."""
    # For now, return empty list since modules are managed separately
    # In a full implementation, this would query a product_modules table
    return []

@router.post("/{product_id}/modules/{module_id}", dependencies=[Depends(RequirePermissions(["inventory:items:update"]))])
async def assign_module_to_product(
    product_id: uuid.UUID,
    module_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Assign a module to a product."""
    # In a full implementation, this would create a product_module relationship
    user_jwt = get_user_jwt_from_request(request)
    # Placeholder: return module info (would normally fetch from modules table)
    return {"message": "Module assigned", "product_id": str(product_id), "module_id": str(module_id)}

@router.delete("/{product_id}/modules/{module_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["inventory:items:update"]))])
async def unassign_module_from_product(
    product_id: uuid.UUID,
    module_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Remove a module from a product."""
    user_jwt = get_user_jwt_from_request(request)
    # In a full implementation, this would delete the product_module relationship
    return None

@router.get("/{product_id}/available-modules", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def get_available_modules(
    product_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Get modules that can be added to this product."""
    # In a full implementation, this would return modules not yet assigned to the product
    return []

@router.get("/{product_id}/hierarchy", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def get_product_hierarchy(
    product_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Get the hierarchical structure of modules and submodules for a product."""
    user_jwt = get_user_jwt_from_request(request)

    effective_hospital_id = None
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names
    if not is_superadmin:
        effective_hospital_id = current_user.hospital_id

    result = await products_service.get_product_hierarchy(
        product_id=product_id,
        hospital_id=effective_hospital_id,
        user_jwt=user_jwt
    )
    return result

@router.get("/{product_id}/available-submodules", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def get_available_submodules(
    product_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Get available submodules to add to the product hierarchy."""
    return []

@router.get("/{product_id}/uniqueness", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def get_product_uniqueness(
    product_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Get uniqueness rules for this product."""
    return {"uniqueness": []}

@router.get("/{product_id}/plans", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def list_product_plans(
    product_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
    is_active: Optional[bool] = Query(None)
):
    """Get all pricing plans for a product."""
    user_jwt = get_user_jwt_from_request(request)
    result = await products_service.list_product_plans(
        product_id=product_id,
        skip=skip,
        limit=limit,
        is_active=is_active,
        user_jwt=user_jwt
    )
    return result

@router.get("/{product_id}/plans/{plan_id}", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def get_product_plan(
    product_id: uuid.UUID,
    plan_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Get a specific product plan."""
    user_jwt = get_user_jwt_from_request(request)
    result = await products_service.get_product_plan(
        product_id=product_id,
        plan_id=plan_id,
        user_jwt=user_jwt
    )
    return result

@router.post("/{product_id}/plans", response_model=schemas.ProductPlanResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["inventory:items:create"]))])
async def create_product_plan(
    product_id: uuid.UUID,
    plan_in: schemas.ProductPlanCreate,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Create a new product plan."""
    user_jwt = get_user_jwt_from_request(request)
    result = await products_service.create_product_plan(
        product_id=product_id,
        plan_data=plan_in.model_dump(),
        user_jwt=user_jwt
    )
    return result

@router.patch("/{product_id}/plans/{plan_id}", response_model=schemas.ProductPlanResponse, dependencies=[Depends(RequirePermissions(["inventory:items:update"]))])
async def update_product_plan(
    product_id: uuid.UUID,
    plan_id: uuid.UUID,
    plan_in: schemas.ProductPlanUpdate,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Update a product plan."""
    user_jwt = get_user_jwt_from_request(request)
    result = await products_service.update_product_plan(
        product_id=product_id,
        plan_id=plan_id,
        update_data=plan_in.model_dump(exclude_unset=True),
        user_jwt=user_jwt
    )
    return result

@router.delete("/{product_id}/plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["inventory:items:delete"]))])
async def delete_product_plan(
    product_id: uuid.UUID,
    plan_id: uuid.UUID,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Delete a product plan."""
    user_jwt = get_user_jwt_from_request(request)
    await products_service.delete_product_plan(
        product_id=product_id,
        plan_id=plan_id,
        user_jwt=user_jwt
    )
    return None

@router.get("/products/suggest-bundles/{target_market}", dependencies=[Depends(RequirePermissions(["inventory:items:view"]))])
async def suggest_bundles(
    target_market: str,
    request: Request,
    current_user = Depends(get_current_user)
):
    """Get AI-suggested bundle recommendations for a target market."""
    return []
