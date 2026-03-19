"""
PaymentService - Business logic for payment processing, verification, and reconciliation.
"""
import uuid
import logging
from typing import Optional, List, Tuple, Dict, Any
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, and_
from app.core.exceptions import (
    EntityNotFoundException,
    ConflictException,
    ForbiddenException,
    InvalidStateTransitionException
)
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.domain.tenants.models import Hospital
from app.domain.users.models import User
from app.domain.invoices.models import Invoice, Payment

logger = logging.getLogger(__name__)

# Cache TTLs
PAYMENT_TTL = 300
PAYMENTS_LIST_TTL = 60


def _cache_key_payment(payment_id: str) -> str:
    return f"payment:{payment_id}"


def _cache_key_payments_list(hospital_id: str, status: Optional[str] = None) -> str:
    if status:
        return f"payments:hospital:{hospital_id}:status:{status}"
    return f"payments:hospital:{hospital_id}:all"


async def _invalidate_payment_caches(payment: Payment) -> None:
    cache_keys = [
        _cache_key_payment(str(payment.id)),
        _cache_key_payments_list(str(payment.hospital_id)),
    ]
    if payment.status:
        cache_keys.append(_cache_key_payments_list(str(payment.hospital_id), payment.status))

    for key in cache_keys:
        try:
            await hybrid_cache_service.delete(key)
        except Exception as e:
            logger.warning(f"Failed to invalidate payment cache key {key}: {e}")


async def _invalidate_payments_list_caches(hospital_id: UUID) -> None:
    cache_keys = [
        _cache_key_payments_list(str(hospital_id)),
        _cache_key_payments_list(str(hospital_id), "pending"),
        _cache_key_payments_list(str(hospital_id), "verified"),
        _cache_key_payments_list(str(hospital_id), "failed"),
        _cache_key_payments_list(str(hospital_id), "disputed"),
    ]
    for key in cache_keys:
        try:
            await hybrid_cache_service.delete(key)
        except Exception as e:
            logger.warning(f"Failed to invalidate payments list cache: {e}")


class PaymentService:
    """Service for payment processing and verification."""

    def __init__(self):
        self.cache_service = hybrid_cache_service

    async def record_payment(
        self,
        invoice_id: UUID,
        hospital_id: UUID,
        amount: Decimal,
        payment_method: str,
        payment_reference: Optional[str] = None,
        evidence: Optional[Dict[str, Any]] = None,
        db: AsyncSession = None
    ) -> Payment:
        """
        Record a payment against an invoice.

        Args:
            invoice_id: Invoice UUID
            hospital_id: Hospital/tenant UUID
            amount: Payment amount (must match invoice total or partial)
            payment_method: Payment method (bank_transfer, credit_card, etc.)
            payment_reference: External payment transaction ID
            evidence: Payment evidence (receipt URL, bank statement, etc.)
            db: Database session

        Returns:
            Created Payment object

        Raises:
            EntityNotFoundException: If invoice not found
            ConflictException: If amount exceeds balance or invoice invalid
        """
        # Fetch invoice with payments eagerly loaded to avoid lazy load in balance_due property
        from sqlalchemy.orm import selectinload
        stmt = select(Invoice).options(selectinload(Invoice.payments)).where(
            Invoice.id == invoice_id
        )
        result = await db.execute(stmt)
        invoice = result.scalar_one_or_none()
        if not invoice or invoice.hospital_id != hospital_id:
            raise EntityNotFoundException(entity_name="Invoice", entity_id=invoice_id)

        # Validate invoice status (can only receive payment on sent/invoice_sent or payment_received)
        if invoice.status not in ('sent', 'payment_received'):
            raise InvalidStateTransitionException(
                f"Cannot record payment for invoice in '{invoice.status}' status"
            )

        # Check balance due
        balance_due = invoice.balance_due
        if amount > balance_due:
            raise ConflictException(
                f"Payment amount {amount} exceeds balance due {balance_due}"
            )

        # Create payment record - use relationship to keep invoice.payments collection in sync
        payment = Payment(
            invoice=invoice,  # Set relationship, not just invoice_id
            hospital_id=hospital_id,
            amount=amount,
            currency=invoice.currency,
            payment_method=payment_method,
            payment_reference=payment_reference,
            evidence=evidence or {},
            status='pending'  # Requires verification
        )
        db.add(payment)
        await db.flush()
        await db.refresh(payment)

        logger.info(
            "Payment recorded",
            payment_id=str(payment.id),
            invoice_id=str(invoice_id),
            amount=float(amount),
            reference=payment_reference
        )

        return payment

    async def verify_payment(
        self,
        payment_id: UUID,
        hospital_id: UUID,
        verifier_id: UUID,
        status: str,
        db: AsyncSession,
        notes: Optional[str] = None,
        evidence: Optional[Dict[str, Any]] = None
    ) -> Payment:
        """
        Verify a payment (approve or reject).

        Args:
            payment_id: Payment UUID
            hospital_id: Hospital/tenant UUID
            verifier_id: User ID verifying the payment
            status: Verification outcome (verified, failed, disputed)
            db: Database session
            notes: Verification notes
            evidence: Additional evidence (if provided)

        Returns:
            Updated Payment object

        Raises:
            EntityNotFoundException: If payment not found
            InvalidStateTransitionException: If payment already verified/failed
        """
        payment = await db.get(Payment, payment_id)
        if not payment or payment.hospital_id != hospital_id:
            raise EntityNotFoundException(entity_name="Payment", entity_id=payment_id)

        if payment.status != 'pending':
            raise InvalidStateTransitionException(
                f"Cannot verify payment in '{payment.status}' status"
            )

        payment.status = status
        payment.verified_by = verifier_id
        payment.verified_at = datetime.now(timezone.utc)

        if evidence:
            payment.evidence = {**(payment.evidence or {}), **evidence}

        await db.flush()
        await db.refresh(payment)

        # If payment verified and completes the invoice, mark invoice as paid
        if status == 'verified':
            # Fetch invoice with payments eagerly loaded to avoid lazy load in balance_due property
            from sqlalchemy.orm import selectinload
            invoice_stmt = select(Invoice).options(selectinload(Invoice.payments)).where(
                Invoice.id == payment.invoice_id
            )
            result = await db.execute(invoice_stmt)
            invoice = result.scalar_one_or_none()

            if invoice:
                # Check if invoice is fully paid
                balance_due = invoice.balance_due
                logger.info(f"Invoice balance due: {balance_due}, total: {invoice.total_amount}")

                if balance_due <= Decimal('0.00'):
                    invoice.status = 'paid'
                    invoice.paid_date = datetime.now(timezone.utc)
                    invoice.payment_method = payment.payment_method
                    invoice.payment_reference = payment.payment_reference
                    await db.flush()
                    logger.info(
                        f"Invoice fully paid: invoice={invoice.id}, payment={payment.id}"
                    )

                    # Integrate with order management: transition order and activate licenses
                    if invoice.order_id:
                        try:
                            # Local imports to avoid circular dependencies
                            from app.domain.orders.models import Order
                            from app.domain.orders.services import order_service

                            # Fetch order with items eagerly loaded
                            order_stmt = select(Order).options(selectinload(Order.items)).where(
                                Order.id == invoice.order_id
                            )
                            result = await db.execute(order_stmt)
                            order = result.scalar_one_or_none()

                            if order:
                                logger.info(f"Order current status: {order.status}")

                                # If order is in 'invoice_sent', mark as payment_received
                                if order.status == 'invoice_sent':
                                    order = await order_service.mark_payment_received(
                                        order_id=order.id,
                                        db=db,
                                        payment_method=payment.payment_method,
                                        payment_reference=payment.payment_reference
                                    )
                                    await db.flush()
                                    await db.refresh(order)
                                    logger.info(
                                        f"Order marked as payment_received after payment: order={order.id}, payment={payment.id}, status={order.status}"
                                    )

                                # If order is now 'payment_received' and not completed, auto-complete to activate licenses
                                if order.status == 'payment_received' and not order.completed_at:
                                    order = await order_service.complete_order(
                                        order_id=order.id,
                                        db=db,
                                        completed_by=verifier_id  # The verifier triggers completion
                                    )
                                    await db.flush()
                                    await db.refresh(order)
                                    logger.info(
                                        f"Order auto-completed after full payment, licenses activated: order={order.id}, payment={payment.id}, status={order.status}"
                                    )
                        except Exception as e:
                            logger.error(
                                f"Failed to auto-transition order after payment: invoice={invoice.order_id}, payment={payment.id}, error={str(e)}",
                                exc_info=True
                            )
                            # Don't fail payment verification due to order transition issues

        await _invalidate_payment_caches(payment)
        await _invalidate_payments_list_caches(hospital_id)

        logger.info(
            "Payment verification completed",
            payment_id=str(payment_id),
            status=status,
            verifier_id=str(verifier_id)
        )

        return payment

    async def list_payments(
        self,
        hospital_id: Optional[UUID],
        user_id: UUID,
        is_superadmin: bool = False,
        status_filter: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
        db: AsyncSession = None
    ) -> Tuple[List[Payment], int, int, int]:
        """
        List payments with filtering and pagination.

        Args:
            hospital_id: Hospital ID filter
            user_id: Current user ID
            is_superadmin: Whether user is superadmin
            status_filter: Optional status filter
            page: Page number (1-based)
            limit: Items per page
            db: Database session

        Returns:
            Tuple of (payments_list, total, page, total_pages)
        """
        limit = min(limit, 100)
        offset = (page - 1) * limit

        stmt = select(Payment)

        # Hospital isolation
        if not is_superadmin:
            if not hospital_id:
                raise ForbiddenException("User must be associated with a hospital")
            stmt = stmt.where(Payment.hospital_id == hospital_id)

        # Status filter
        if status_filter:
            stmt = stmt.where(Payment.status == status_filter)

        stmt = stmt.order_by(Payment.recorded_at.desc())

        # Count total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        result = await db.execute(count_stmt)
        total = result.scalar_one()

        # Pagination
        stmt = stmt.offset(offset).limit(limit)
        result = await db.execute(stmt)
        payments = result.scalars().all()

        total_pages = (total + limit - 1) // limit

        return list(payments), total, page, total_pages

    async def get_payment(
        self,
        payment_id: UUID,
        user_id: UUID,
        is_superadmin: bool = False,
        hospital_id: Optional[UUID] = None,
        db: AsyncSession = None
    ) -> Optional[Payment]:
        """
        Get a single payment by ID with hospital isolation.

        Args:
            payment_id: Payment UUID
            user_id: Current user ID
            is_superadmin: Whether user is superadmin
            hospital_id: User's hospital ID
            db: Database session

        Returns:
            Payment object if found and accessible, None otherwise
        """
        # Try cache first
        cache_key = _cache_key_payment(str(payment_id))
        cached = await self.cache_service.get(cache_key)
        if cached:
            if not is_superadmin and cached.hospital_id != hospital_id:
                raise ForbiddenException("Payment does not belong to your hospital")
            return cached

        # Fetch payment
        stmt = select(Payment).where(Payment.id == payment_id)
        result = await db.execute(stmt)
        payment = result.scalar_one_or_none()

        if not payment:
            return None

        # Check hospital access
        if not is_superadmin:
            if payment.hospital_id != hospital_id:
                raise ForbiddenException("Payment does not belong to your hospital")

        # Cache payment
        await self.cache_service.set(cache_key, payment, ttl=PAYMENT_TTL)

        return payment


# Global service instance
payment_service = PaymentService()
