"""
Inventory Items Domain - REST API Router

Provides read-only proxy access to external Inventory Management System API.
Uses JWT token forwarding for authentication, audit trail, and tenant isolation.

All endpoints require the user to have appropriate RBAC permissions (inventory:*).
ERP acts as a proxy: it forwards the user's JWT to the inventory API,
which validates the token and enforces tenant isolation.
"""

import logging
from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel

from app.core.dependencies_rate_limit import global_rate_limit_dependency
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.users.models import User
from app.core.clients.inventory_client import (
    InventoryClient,
    get_inventory_client,
    InventoryAPIError,
)
from .schemas import (
    InventoryItemListResponse,
    InventoryItemResponse,
    InventoryStockResponse,
    LowStockAlert,
    InventoryCategoryResponse,
    InventoryLocationResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/inventory",
    tags=["inventory"],
    dependencies=[Depends(global_rate_limit_dependency)],
)


def get_jwt_from_request(request: Request) -> str:
    """Extract JWT token from Authorization header."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:]
    return ""


# ─────────────────────────────────────────────────────────────
# Health Check
# ─────────────────────────────────────────────────────────────


@router.get("/health", summary="Check inventory API health")
async def health_check(
    inventory_client: InventoryClient = Depends(get_inventory_client),
):
    """
    Check if inventory API is reachable and healthy.
    Does not require authentication (public health check).
    """
    try:
        result = await inventory_client.health_check()
        if result.get("status") == "healthy":
            return {
                "status": "healthy",
                "integration": "inventory",
                "api_url": inventory_client.base_url,
                "details": result,
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Inventory API unhealthy: {result.get('error', 'Unknown error')}",
            )
    except InventoryAPIError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Inventory API error: {str(e)}",
        )


# ─────────────────────────────────────────────────────────────
# Items Endpoints
# ─────────────────────────────────────────────────────────────


@router.get(
    "/items",
    response_model=List[InventoryItemListResponse],
    summary="List inventory items (proxy to inventory API)",
    dependencies=[Depends(RequirePermissions(["inventory:items:read"]))],
)
async def api_list_items(
    request: Request,
    current_user: User = Depends(get_current_user),
    inventory_client: InventoryClient = Depends(get_inventory_client),
    category_id: Optional[UUID] = None,
    search: Optional[str] = None,
    is_active: bool = True,
    skip: int = 0,
    limit: int = 100,
):
    """
    Retrieve a list of inventory items with aggregated stock levels.
    This is a proxy endpoint that forwards the request to the Inventory API.

    **Authentication**: JWT token is forwarded to inventory API for audit trail.

    **Tenant Isolation**: Inventory API extracts hospital_id from JWT payload.

    **Filters**:
    - `category_id`: Filter by specific category
    - `search`: Text search in name, SKU, description
    - `is_active`: Show only active items (default: true)

    **Pagination**: Use `skip` and `limit` (max 500 per page)

    **Response**: Each item includes total stock quantity summed across all locations.
    """
    try:
        # Convert skip/limit to page-based pagination for inventory API
        page = (skip // limit) + 1
        page_size = min(limit, 100)

        items = await inventory_client.get_items(
            hospital_id=str(current_user.hospital_id)
            if current_user.hospital_id
            else None,
            jwt_token=get_jwt_from_request(request),
            category_id=category_id,
            search=search,
            is_active=is_active,
            page=page,
            page_size=page_size,
        )
        # Transform to match expected response model
        return [
            InventoryItemListResponse(
                item_id=item.get("item_id"),
                sku=item.get("sku", ""),
                name=item.get("name", ""),
                category_code=item.get("category", {}).get("code")
                if item.get("category")
                else None,
                category_name=item.get("category", {}).get("name")
                if item.get("category")
                else None,
                base_uom=item.get("base_uom", ""),
                cost_price=float(item.get("cost_price"))
                if item.get("cost_price") is not None
                else None,
                min_stock_level=float(item.get("min_stock_level", 0)),
                total_stock=float(item.get("quantity", 0)),
                is_critical=item.get("is_critical", False),
                is_active=item.get("is_active", True),
            )
            for item in items
        ]
    except InventoryAPIError as e:
        logger.error(f"Inventory API error in api_list_items: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Inventory service unavailable: {str(e)}",
        )


@router.get(
    "/items/{item_id}",
    response_model=InventoryItemResponse,
    summary="Get item details (proxy to inventory API)",
    dependencies=[Depends(RequirePermissions(["inventory:items:read"]))],
)
async def api_get_item(
    item_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    inventory_client: InventoryClient = Depends(get_inventory_client),
):
    """
    Get detailed information about a specific inventory item.
    This is a proxy endpoint that forwards the request to the Inventory API.

    **Authentication**: JWT token is forwarded to inventory API.

    **Includes**:
    - Item master data (name, SKU, category, vendor, etc.)
    - Stock levels broken down by location
    - Aggregated total stock quantity

    **404**: Item not found in this hospital (tenant isolation enforced by inventory API)

    **Response Model**: `InventoryItemResponse` with expanded category and vendor details.
    """
    try:
        item_data = await inventory_client.get_item(
            item_id=item_id,
            hospital_id=current_user.hospital_id,
            jwt_token=current_user.jwt_token,
        )

        # Transform inventory API response to our response model
        # The inventory API returns ItemWithDetails
        response = InventoryItemResponse(
            item_id=item_data.get("item_id"),
            hospital_id=current_user.hospital_id,  # From JWT, not from response
            category_id=item_data.get("category_id"),
            sku=item_data.get("sku", ""),
            name=item_data.get("name", ""),
            description=item_data.get("description"),
            base_uom=item_data.get("base_uom", ""),
            default_vendor_id=item_data.get("default_vendor_id"),
            min_stock_level=float(item_data.get("min_stock_level", 0)),
            max_stock_level=float(item_data.get("max_stock_level"))
            if item_data.get("max_stock_level") is not None
            else None,
            safety_stock=float(item_data.get("safety_stock", 0)),
            reorder_quantity=float(item_data.get("reorder_quantity"))
            if item_data.get("reorder_quantity") is not None
            else None,
            cost_price=float(item_data.get("cost_price"))
            if item_data.get("cost_price") is not None
            else None,
            is_critical=item_data.get("is_critical", False),
            department_type=item_data.get("department_type"),
            lead_time_days=item_data.get("lead_time_days", 0),
            traceability_level=item_data.get("traceability_level"),
            purchase_uom=item_data.get("purchase_uom"),
            purchase_uom_qty=float(item_data.get("purchase_uom_qty", 1.0)),
            issue_uom=item_data.get("issue_uom"),
            issue_uom_qty=float(item_data.get("issue_uom_qty", 1.0)),
            item_attributes=item_data.get("item_attributes", {}),
            is_active=item_data.get("is_active", True),
            total_stock=float(item_data.get("quantity", 0)),
            category=None,
            default_vendor=None,
            created_at=item_data.get("created_at"),
            updated_at=item_data.get("updated_at"),
        )
        return response
    except InventoryAPIError as e:
        logger.error(f"Inventory API error in api_get_item: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Inventory service unavailable: {str(e)}",
        )


# ─────────────────────────────────────────────────────────────
# Stock Levels Endpoints
# ─────────────────────────────────────────────────────────────


@router.get(
    "/stock-levels",
    response_model=List[InventoryStockResponse],
    summary="Query stock levels (proxy to inventory API)",
    dependencies=[Depends(RequirePermissions(["inventory:items:read"]))],
)
async def api_get_stock_levels(
    current_user: User = Depends(get_current_user),
    inventory_client: InventoryClient = Depends(get_inventory_client),
    item_id: Optional[UUID] = None,
    location_id: Optional[UUID] = None,
    skip: int = 0,
    limit: int = 100,
):
    """
    Retrieve stock levels with optional filtering.
    This is a proxy endpoint that forwards the request to the Inventory API.

    **Authentication**: JWT token is forwarded to inventory API.

    **Filters**:
    - `item_id`: Show stocks for specific item
    - `location_id`: Show stocks at specific location

    **Response**: Each record includes:
    - Current quantity, reserved quantity, available quantity
    - Expanded item and location details (from inventory API response)

    **Use Cases**:
    - Check availability of specific item at specific location
    - List all stock positions for inventory counting
    - Identify over/under-stocked items
    """
    try:
        page = (skip // limit) + 1
        page_size = min(limit, 100)

        stocks = await inventory_client.get_stock_levels(
            hospital_id=current_user.hospital_id,
            jwt_token=current_user.jwt_token,
            item_id=item_id,
            location_id=location_id,
            page=page,
            page_size=page_size,
        )

        # Transform to response model
        result = []
        for stock in stocks:
            # Build expanded item and location from flattened response
            item_data = InventoryItemListResponse(
                item_id=stock.get("item_id"),
                sku=stock.get("item_code", ""),
                name=stock.get("item_name", ""),
                category_code=None,
                category_name=None,
                base_uom="",  # Not provided in inventory response
                cost_price=None,
                min_stock_level=0,
                total_stock=float(stock.get("quantity", 0)),
                is_critical=False,
                is_active=True,
            )
            location_data = InventoryLocationResponse(
                location_id=stock.get("location_id"),
                hospital_id=current_user.hospital_id,
                parent_location_id=None,
                path=None,
                location_type="",  # Not provided in basic inventory response
                code="",
                name=stock.get("location_name", ""),
                description=None,
                room=None,
                floor=None,
                is_active=True,
                created_at=None,
                updated_at=None,
            )
            result.append(
                InventoryStockResponse(
                    inventory_id=stock.get("inventory_id"),
                    hospital_id=stock.get("hospital_id"),
                    item_id=stock.get("item_id"),
                    location_id=stock.get("location_id"),
                    quantity=float(stock.get("quantity", 0)),
                    reserved_quantity=float(stock.get("reserved_quantity", 0)),
                    available_quantity=float(stock.get("available_quantity", 0)),
                    created_at=None,  # Not provided in current inventory response
                    updated_at=None,
                    item=item_data,
                    location=location_data,
                )
            )
        return result
    except InventoryAPIError as e:
        logger.error(f"Inventory API error in api_get_stock_levels: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Inventory service unavailable: {str(e)}",
        )


# ─────────────────────────────────────────────────────────────
# Low Stock Alerts
# ─────────────────────────────────────────────────────────────


@router.get(
    "/low-stock",
    response_model=List[LowStockAlert],
    summary="Get low stock alerts (proxy to inventory API)",
    dependencies=[Depends(RequirePermissions(["inventory:items:read"]))],
)
async def api_get_low_stock(
    current_user: User = Depends(get_current_user),
    inventory_client: InventoryClient = Depends(get_inventory_client),
):
    """
    Retrieve items that are below their minimum stock level.
    This is a proxy endpoint that forwards the request to the Inventory API.

    **Authentication**: JWT token is forwarded to inventory API.

    **Automatically**:
    - Filters to current hospital only (via JWT)
    - Returns items where available_quantity < min_stock_level

    **Response**: List of `LowStockAlert` objects with details:
    - Item identification (name, SKU)
    - Location where stock is low
    - Current vs. threshold quantities
    - Deficit amount

    **Use Case**: Reorder planning, procurement triggers.
    """
    try:
        alerts = await inventory_client.get_low_stock_alerts(
            hospital_id=current_user.hospital_id, jwt_token=current_user.jwt_token
        )
        # Transform to LowStockAlert model
        return [
            LowStockAlert(
                item_id=alert.get("item_id"),
                name=alert.get("name", ""),
                sku=alert.get("sku", ""),
                location_id=alert.get("location_id"),
                location_name=alert.get("location_name"),
                current_stock=float(alert.get("current_stock", 0)),
                min_stock_level=float(alert.get("min_stock_level", 0)),
                deficit=float(alert.get("deficit", 0)),
                category_name=alert.get("category_name"),
            )
            for alert in alerts
        ]
    except InventoryAPIError as e:
        logger.error(f"Inventory API error in api_get_low_stock: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Inventory service unavailable: {str(e)}",
        )


# ─────────────────────────────────────────────────────────────
# Reference Data (Categories & Locations)
# ─────────────────────────────────────────────────────────────


@router.get(
    "/categories",
    response_model=List[InventoryCategoryResponse],
    summary="List item categories (proxy to inventory API)",
    dependencies=[Depends(RequirePermissions(["inventory:items:read"]))],
)
async def api_get_categories(
    current_user: User = Depends(get_current_user),
    inventory_client: InventoryClient = Depends(get_inventory_client),
    search: Optional[str] = None,
):
    """
    Retrieve all item categories for the current hospital.
    This is a proxy endpoint that forwards the request to the Inventory API.

    **Authentication**: JWT token is forwarded to inventory API.

    **Hierarchy**: Categories may have `parent_id` for tree structure.
    Use the `path` field for pre-computed materialized path.

    **Ordering**: Sorted by path then name for hierarchical display.

    **Response**: Full category details including code, name, description.
    """
    try:
        categories = await inventory_client.get_categories(
            hospital_id=current_user.hospital_id, jwt_token=current_user.jwt_token
        )
        # Transform to response model
        return [
            InventoryCategoryResponse(
                category_id=cat.get("category_id"),
                hospital_id=current_user.hospital_id,
                parent_id=cat.get("parent_id"),
                path=cat.get("path"),
                code=cat.get("code", ""),
                name=cat.get("name", ""),
                description=cat.get("description"),
                created_at=cat.get("created_at"),
                updated_at=cat.get("updated_at"),
            )
            for cat in categories
        ]
    except InventoryAPIError as e:
        logger.error(f"Inventory API error in api_get_categories: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Inventory service unavailable: {str(e)}",
        )


@router.get(
    "/locations",
    response_model=List[InventoryLocationResponse],
    summary="List storage locations (proxy to inventory API)",
    dependencies=[Depends(RequirePermissions(["inventory:items:read"]))],
)
async def api_get_locations(
    current_user: User = Depends(get_current_user),
    inventory_client: InventoryClient = Depends(get_inventory_client),
):
    """
    Retrieve all warehouse/ward/storage locations for the current hospital.
    This is a proxy endpoint that forwards the request to the Inventory API.

    **Authentication**: JWT token is forwarded to inventory API.

    **Hierarchy**: Locations may have `parent_location_id` for nested structure.
    Use the `path` field for materialized path (e.g., "/main/floor3/room305").

    **Types**: `location_type` can be "warehouse", "ward", "department", "storage".

    **Ordering**: Sorted by path then name.

    **Response**: Full location details including code, name, room, floor.
    """
    try:
        locations = await inventory_client.get_locations(
            hospital_id=current_user.hospital_id, jwt_token=current_user.jwt_token
        )
        # Transform to response model
        return [
            InventoryLocationResponse(
                location_id=loc.get("location_id"),
                hospital_id=current_user.hospital_id,
                parent_location_id=loc.get("parent_location_id"),
                path=loc.get("path"),
                location_type=loc.get("location_type", ""),
                code=loc.get("code", ""),
                name=loc.get("name", ""),
                description=loc.get("description"),
                room=loc.get("room"),
                floor=loc.get("floor"),
                is_active=loc.get("is_active", True),
                created_at=loc.get("created_at"),
                updated_at=loc.get("updated_at"),
            )
            for loc in locations
        ]
    except InventoryAPIError as e:
        logger.error(f"Inventory API error in api_get_locations: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Inventory service unavailable: {str(e)}",
        )
