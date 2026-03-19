"""
Payments API Router
Endpoints for payment recording, verification, and reconciliation.
"""
from uuid import UUID
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.users.models import User
from app.domain.rbac.dependencies import RequirePermissions
from .services import payment_service, PaymentService
from .schemas import (
    PaymentCreate,
    PaymentUpdate,
    PaymentResponse,
    PaymentListResponse,
    PaymentVerify
)

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("/", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def record_payment(
    payment_data: PaymentCreate,
    current_user: User = Depends(RequirePermissions(["payments:create"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Record a payment against an invoice.

    Requires: payments:create permission (typically finance/admin)
    """
    try:
        payment = await payment_service.record_payment(
            invoice_id=payment_data.invoice_id,
            hospital_id=current_user.hospital_id,
            amount=payment_data.amount,
            payment_method=payment_data.payment_method,
            payment_reference=payment_data.payment_reference,
            evidence=payment_data.evidence,
            db=db
        )

        return PaymentResponse.model_validate(payment)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to record payment: {str(e)}"
        )


@router.get("/", response_model=PaymentListResponse)
async def list_payments(
    status_filter: Optional[str] = Query(None, description="Filter by payment status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(RequirePermissions(["payments:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    List payments with optional status filter and pagination.

    - Hospital admin: sees only their hospital's payments
    - Superadmin: sees all payments across all hospitals
    """
    try:
        payments, total, page, total_pages = await payment_service.list_payments(
            hospital_id=current_user.hospital_id,
            user_id=current_user.id,
            is_superadmin=current_user.is_superadmin,
            status_filter=status_filter,
            page=page,
            limit=limit,
            db=db
        )

        payment_responses = [PaymentResponse.model_validate(p) for p in payments]

        return PaymentListResponse(
            data=payment_responses,
            total=total,
            page=page,
            size=limit,
            total_pages=total_pages
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list payments: {str(e)}"
        )


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: UUID,
    current_user: User = Depends(RequirePermissions(["payments:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a single payment by ID.
    """
    try:
        payment = await payment_service.get_payment(
            payment_id=payment_id,
            user_id=current_user.id,
            is_superadmin=current_user.is_superadmin,
            hospital_id=current_user.hospital_id,
            db=db
        )

        if not payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Payment {payment_id} not found"
            )

        return PaymentResponse.model_validate(payment)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get payment: {str(e)}"
        )


@router.post("/{payment_id}/verify", response_model=PaymentResponse)
async def verify_payment(
    payment_id: UUID,
    verify_data: PaymentVerify,
    current_user: User = Depends(RequirePermissions(["payments:verify"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Verify a payment (approve or reject).

    Requires: payments:verify permission (typically finance manager)
    """
    try:
        payment = await payment_service.verify_payment(
            payment_id=payment_id,
            hospital_id=current_user.hospital_id,
            verifier_id=current_user.id,
            status=verify_data.status,
            db=db,
            notes=verify_data.notes,
            evidence=verify_data.evidence
        )

        return PaymentResponse.model_validate(payment)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to verify payment: {str(e)}"
        )


@router.get("/pending", response_model=PaymentListResponse)
async def list_pending_payments(
    current_user: User = Depends(RequirePermissions(["payments:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    List all pending payments requiring verification.

    Used by finance team to process incoming payments.
    """
    try:
        stmt = select(Payment).where(Payment.status == 'pending')
        if not current_user.is_superadmin:
            stmt = stmt.where(Payment.hospital_id == current_user.hospital_id)
        stmt = stmt.order_by(Payment.recorded_at.asc())

        result = await db.execute(stmt)
        payments = result.scalars().all()

        responses = [PaymentResponse.model_validate(p) for p in payments]

        return PaymentListResponse(
            data=responses,
            total=len(responses),
            page=1,
            size=len(responses),
            total_pages=1
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch pending payments: {str(e)}"
        )
