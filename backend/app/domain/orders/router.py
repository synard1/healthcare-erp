"""
Order Management API Router
Endpoints for order lifecycle: checkout, approval, cancellation, and queries.
"""
from uuid import UUID
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.users.models import User
from app.domain.rbac.dependencies import RequirePermissions
from .services import order_service, OrderService
from .schemas import (
    OrderCreate,
    OrderUpdate,
    OrderResponse,
    OrderListResponse,
    OrderApprove,
    OrderReject,
    OrderCancel,
    OrderMarkInvoiceSent,
    OrderMarkPaymentReceived
)

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("/", response_model=OrderListResponse)
async def list_orders(
    status_filter: Optional[str] = Query(None, description="Filter by order status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(RequirePermissions(["orders:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    List orders with optional status filter and pagination.

    - Hospital admin: sees only their hospital's orders
    - Superadmin: sees all orders across all hospitals
    """
    try:
        orders, total, page, total_pages = await order_service.list_orders(
            hospital_id=current_user.hospital_id,
            user_id=current_user.id,
            is_superadmin=current_user.is_superadmin,
            status_filter=status_filter,
            page=page,
            limit=limit,
            db=db
        )

        # Convert to response models
        order_responses = [OrderResponse.model_validate(order) for order in orders]

        return OrderListResponse(
            data=order_responses,
            total=total,
            page=page,
            size=limit,
            total_pages=total_pages
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list orders: {str(e)}"
        )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    current_user: User = Depends(RequirePermissions(["orders:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a single order by ID.

    Ensures hospital isolation: users can only access orders from their hospital
    unless they are superadmin.
    """
    try:
        order = await order_service.get_order(
            order_id=order_id,
            user_id=current_user.id,
            is_superadmin=current_user.is_superadmin,
            hospital_id=current_user.hospital_id,
            db=db
        )

        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order {order_id} not found"
            )

        return OrderResponse.model_validate(order)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get order: {str(e)}"
        )


@router.post("/checkout", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def checkout(
    order_data: Optional[OrderCreate] = None,
    current_user: User = Depends(RequirePermissions(["orders:create"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Checkout: convert the user's shopping cart into an order.

    This endpoint:
    - Fetches the user's cart
    - Validates all items (product active, licensed, seat capacity)
    - Creates an order with itemized snapshot
    - Clears the cart

    Requires: orders:create permission (hospital admin)
    """
    try:
        order = await order_service.checkout(
            hospital_id=current_user.hospital_id,
            user_id=current_user.id,
            db=db,
            billing_name=order_data.billing_name if order_data else None,
            billing_email=order_data.billing_email if order_data else None,
            billing_address=order_data.billing_address if order_data else None,
            tax_id=order_data.tax_id if order_data else None,
            order_metadata=order_data.order_metadata if order_data else None
        )

        return OrderResponse.model_validate(order)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Checkout failed: {str(e)}"
        )


@router.post("/{order_id}/approve", response_model=OrderResponse)
async def approve_order(
    order_id: UUID,
    approval_data: OrderApprove,
    current_user: User = Depends(RequirePermissions(["orders:approve"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Approve an order (pending_approval → approved).

    Requires: orders:approve permission (typically superadmin only).
    """
    try:
        order = await order_service.approve_order(
            order_id=order_id,
            approver_id=current_user.id,
            db=db,
            notes=approval_data.notes
        )

        return OrderResponse.model_validate(order)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Approval failed: {str(e)}"
        )


@router.post("/{order_id}/reject", response_model=OrderResponse)
async def reject_order(
    order_id: UUID,
    rejection_data: OrderReject,
    current_user: User = Depends(RequirePermissions(["orders:approve"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Reject an order (pending_approval → rejected, terminal state).

    Requires: orders:approve permission.
    Rejection reason is required.
    """
    try:
        order = await order_service.reject_order(
            order_id=order_id,
            rejector_id=current_user.id,
            reason=rejection_data.reason,
            db=db
        )

        return OrderResponse.model_validate(order)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Rejection failed: {str(e)}"
        )


@router.post("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: UUID,
    cancellation_data: OrderCancel,
    current_user: User = Depends(RequirePermissions(["orders:cancel"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Cancel an order (pending_approval → cancelled, terminal state).

    Only pending_approval orders can be cancelled.
    Hospital admin can cancel their own orders; superadmin can cancel any.
    """
    try:
        order = await order_service.cancel_order(
            order_id=order_id,
            canceller_id=current_user.id,
            db=db,
            reason=cancellation_data.reason
        )

        return OrderResponse.model_validate(order)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cancellation failed: {str(e)}"
        )


@router.post("/{order_id}/mark-invoice", response_model=OrderResponse)
async def mark_invoice_sent(
    order_id: UUID,
    invoice_data: OrderMarkInvoiceSent,
    current_user: User = Depends(RequirePermissions(["orders:approve"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Mark an approved order as invoice_sent.

    Requires: orders:approve permission.
    Invoice number must be unique.
    """
    try:
        order = await order_service.mark_invoice_sent(
            order_id=order_id,
            sent_by=current_user.id,
            invoice_number=invoice_data.invoice_number,
            db=db
        )

        return OrderResponse.model_validate(order)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to mark invoice as sent: {str(e)}"
        )


@router.post("/{order_id}/mark-payment", response_model=OrderResponse)
async def mark_payment_received(
    order_id: UUID,
    payment_data: OrderMarkPaymentReceived,
    current_user: User = Depends(RequirePermissions(["orders:approve"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Mark an invoice_sent order as payment_received.

    Requires: orders:approve permission.
    """
    try:
        order = await order_service.mark_payment_received(
            order_id=order_id,
            db=db,
            payment_method=payment_data.payment_method,
            payment_reference=payment_data.payment_reference
        )

        return OrderResponse.model_validate(order)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to mark payment as received: {str(e)}"
        )


@router.post("/{order_id}/complete", response_model=OrderResponse)
async def complete_order(
    order_id: UUID,
    current_user: User = Depends(RequirePermissions(["orders:approve"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Mark a payment_received order as completed.

    Requires: orders:approve permission.
    At this point, licenses should have been activated.
    """
    try:
        order = await order_service.complete_order(
            order_id=order_id,
            db=db,
            completed_by=current_user.id
        )

        return OrderResponse.model_validate(order)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to complete order: {str(e)}"
        )


@router.get("/escalated", response_model=OrderListResponse)
async def list_escalated_orders(
    current_user: User = Depends(RequirePermissions(["orders:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    List escalated orders (pending_approval for more than 48 hours).

    Typically used by superadmin to identify overdue orders needing attention.
    """
    try:
        orders = await order_service.check_escalated_orders(db)

        # Apply hospital filter if not superadmin
        if not current_user.is_superadmin:
            orders = [o for o in orders if o.hospital_id == current_user.hospital_id]

        # Convert to responses
        order_responses = [OrderResponse.model_validate(order) for order in orders]

        return OrderListResponse(
            data=order_responses,
            total=len(order_responses),
            page=1,
            size=len(order_responses),
            total_pages=1
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch escalated orders: {str(e)}"
        )
