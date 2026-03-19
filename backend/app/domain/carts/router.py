"""
Cart Domain REST API Router
Provides endpoints for shopping cart management.
"""

import uuid
import logging
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query, Body, Request, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import EntityNotFoundException, ConflictException, ForbiddenException
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.users.models import User
from .services import CartService
from .schemas import (
    CartItemCreate,
    CartItemUpdate,
    CartItemResponse,
    CartResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/carts",
    tags=["carts"],
    dependencies=[
        Depends(RequirePermissions(["orders:cart:create", "orders:cart:update", "orders:cart:delete"]))
    ]
)

# Initialize service
cart_service = CartService()


def get_user_jwt_from_request(request: Request) -> Optional[str]:
    """Extract JWT token from Authorization header."""
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        return auth_header.split(' ')[1]
    return None


@router.get("/", response_model=CartResponse)
async def get_user_cart(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    since: Optional[str] = Query(None, description="ISO timestamp for conditional sync (304 if unchanged)")
):
    """
    Get the current user's cart.

    For authenticated users: cart scoped to user + hospital.
    For anonymous: cart scoped to session_token.

    Optional `since` parameter enables cross-device sync (304 Not Modified if unchanged).
    """
    # Get user's hospital_id (required for multi-tenancy)
    hospital_id = current_user.hospital_id
    if not hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User must be associated with a hospital"
        )

    # Get user's JWT for RBAC checks
    user_jwt = get_user_jwt_from_request(request)

    # Get or create cart
    cart = await cart_service.get_user_cart(
        hospital_id=hospital_id,
        user_id=current_user.id,
        session_token=None,
        db=db
    )

    # Check for sync conditional (if since provided)
    if since:
        try:
            since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
            if cart.updated_at <= since_dt:
                raise HTTPException(status_code=status.HTTP_304_NOT_MODIFIED)
        except ValueError:
            pass  # Ignore invalid since parameter

    return cart


@router.post("/items", response_model=CartItemResponse, status_code=status.HTTP_201_CREATED)
async def add_cart_item(
    item_in: CartItemCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Add an item to the cart.

    Validates:
    - Product exists and is active
    - Plan exists, belongs to product, and is active
    - Product is licensed for the hospital
    - Seat capacity not exceeded (for per-seat licenses)
    - No duplicate items in cart
    """
    hospital_id = current_user.hospital_id
    if not hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User must be associated with a hospital"
        )

    user_jwt = get_user_jwt_from_request(request)

    try:
        cart_item, cart = await cart_service.add_item(
            hospital_id=hospital_id,
            product_id=item_in.product_id,
            plan_id=item_in.plan_id,
            db=db,
            user_id=current_user.id,
            session_token=None,
            billing_cycle=item_in.billing_cycle,
            quantity=item_in.quantity,
            notes=item_in.notes
        )
        return cart_item
    except EntityNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except ConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.detail)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.detail)


@router.patch("/items/{item_id}", response_model=CartItemResponse)
async def update_cart_item(
    item_id: uuid.UUID,
    item_update: CartItemUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update cart item quantity and/or notes.

    The item must belong to the current user's cart.
    """
    hospital_id = current_user.hospital_id
    if not hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User must be associated with a hospital"
        )

    # Get user's cart
    cart = await cart_service.get_user_cart(
        hospital_id=hospital_id,
        user_id=current_user.id,
        session_token=None,
        db=db
    )

    try:
        cart_item, cart = await cart_service.update_item(
            item_id=item_id,
            cart_id=cart.id,
            db=db,
            quantity=item_update.quantity,
            notes=item_update.notes
        )
        return cart_item
    except EntityNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except ConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.detail)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_cart_item(
    item_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Remove an item from the cart.

    The item must belong to the current user's cart.
    """
    hospital_id = current_user.hospital_id
    if not hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User must be associated with a hospital"
        )

    # Get user's cart
    cart = await cart_service.get_user_cart(
        hospital_id=hospital_id,
        user_id=current_user.id,
        session_token=None,
        db=db
    )

    try:
        await cart_service.remove_item(
            item_id=item_id,
            cart_id=cart.id,
            db=db
        )
        return None
    except EntityNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)


@router.delete("/", status_code=status.HTTP_204_NO_CONTENT)
async def clear_cart(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Clear all items from the cart."""
    hospital_id = current_user.hospital_id
    if not hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User must be associated with a hospital"
        )

    # Get user's cart
    cart = await cart_service.get_user_cart(
        hospital_id=hospital_id,
        user_id=current_user.id,
        session_token=None,
        db=db
    )

    await cart_service.clear_cart(cart.id, db)
    return None


@router.post("/checkout", status_code=status.HTTP_201_CREATED)
async def checkout_cart(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Checkout cart and create an order.

    This is a placeholder endpoint that returns a pending order ID.
    Full order implementation will be in Phase 4-03.

    Returns:
        {"order_id": "<uuid>", "order_number": "ORD-20260309-0001", "status": "pending_approval"}
    """
    hospital_id = current_user.hospital_id
    if not hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User must be associated with a hospital"
        )

    # Get user's cart
    cart = await cart_service.get_user_cart(
        hospital_id=hospital_id,
        user_id=current_user.id,
        session_token=None,
        db=db
    )

    # Validate cart (but don't check out yet - this is Phase 4-02)
    try:
        validated_items = await cart_service.validate_cart_for_checkout(cart.id, db)
    except ConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.detail)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.detail)

    # For now, just return placeholder
    # Full order creation will be in Phase 4-03
    return {
        "order_id": str(uuid.uuid4()),
        "order_number": f"ORD-{datetime.now(timezone.utc).strftime('%Y%m%d')}-XXXX",
        "status": "pending_approval",
        "message": "Checkout initiated. Full order creation pending in Phase 4-03."
    }
