"""
OrderService - Business logic for order management and lifecycle.
Handles checkout, approval workflow, state transitions, and escalation detection.
"""
import uuid
from uuid import UUID
import logging
from typing import Optional, List, Tuple, Dict, Any
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, and_, or_
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import (
    EntityNotFoundException,
    ConflictException,
    ForbiddenException,
    InvalidStateTransitionException
)
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.domain.tenants.models import Hospital
from app.domain.users.models import User
from app.domain.carts.models import Cart, CartItem
from app.domain.carts.services import cart_service
from .models import Order, OrderItem

logger = logging.getLogger(__name__)

# Cache TTLs
ORDER_TTL = 300  # 5 minutes
ORDERS_LIST_TTL = 60  # 1 minute for list views


def _cache_key_order(order_id: str) -> str:
    """Generate cache key for a single order."""
    return f"order:{order_id}"


def _cache_key_orders_list(hospital_id: str, status: Optional[str] = None) -> str:
    """Generate cache key for orders list."""
    if status:
        return f"orders:hospital:{hospital_id}:status:{status}"
    return f"orders:hospital:{hospital_id}:all"


async def _invalidate_order_caches(order: Order) -> None:
    """Invalidate cache entries for an order."""
    cache_keys = [
        _cache_key_order(str(order.id)),
        _cache_key_orders_list(str(order.hospital_id)),
    ]
    if order.status:
        cache_keys.append(_cache_key_orders_list(str(order.hospital_id), order.status))

    for key in cache_keys:
        try:
            await hybrid_cache_service.delete(key)
        except Exception as e:
            logger.warning(f"Failed to invalidate order cache key {key}: {e}")


async def _invalidate_orders_list_caches(hospital_id: UUID) -> None:
    """Invalidate all orders list caches for a hospital."""
    cache_keys = [
        _cache_key_orders_list(str(hospital_id)),
        _cache_key_orders_list(str(hospital_id), "pending_approval"),
        _cache_key_orders_list(str(hospital_id), "approved"),
        _cache_key_orders_list(str(hospital_id), "rejected"),
        _cache_key_orders_list(str(hospital_id), "cancelled"),
        _cache_key_orders_list(str(hospital_id), "payment_received"),
        _cache_key_orders_list(str(hospital_id), "completed"),
    ]
    for key in cache_keys:
        try:
            await hybrid_cache_service.delete(key)
        except Exception as e:
            logger.warning(f"Failed to invalidate orders list cache: {e}")


class OrderService:
    """Service for order management with state machine enforcement."""

    def __init__(self):
        self.cache_service = hybrid_cache_service

    # ==================== ORDER NUMBER GENERATION ====================

    def _generate_order_number_from_id(self, order_id: UUID, created_at: datetime) -> str:
        """
        Generate order number in format YYYYMMDD-NNNN.
        Uses last 4 digits of UUID as sequence, plus date prefix.

        Args:
            order_id: Order UUID (used for deterministic sequence)
            created_at: Order creation timestamp

        Returns:
            Order number string like "20260310-0042"
        """
        date_part = created_at.strftime('%Y%m%d')
        seq_part = str(order_id.int % 10000).zfill(4)
        return f"{date_part}-{seq_part}"

    # ==================== STATE MACHINE ====================

    @staticmethod
    def _validate_order_transition(current_status: str, new_status: str) -> bool:
        """
        Validate if a status transition is allowed.

        State machine:
        pending_approval → approved ✓
        pending_approval → rejected ✓ (terminal)
        pending_approval → cancelled ✓ (terminal)
        approved → invoice_sent ✓
        invoice_sent → payment_received ✓
        payment_received → completed ✓
        Any other → rejected

        Args:
            current_status: Current order status
            new_status: Target status

        Returns:
            True if transition allowed, False otherwise
        """
        allowed_transitions = {
            'pending_approval': {'approved', 'rejected', 'cancelled'},
            'approved': {'invoice_sent'},
            'invoice_sent': {'payment_received'},
            'payment_received': {'completed'},
            # Terminal states have no outgoing transitions
            'rejected': set(),
            'cancelled': set(),
            'completed': set(),
        }

        return new_status in allowed_transitions.get(current_status, set())

    # ==================== CORE OPERATIONS ====================

    async def checkout(
        self,
        hospital_id: UUID,
        user_id: UUID,
        db: AsyncSession,
        billing_name: Optional[str] = None,
        billing_email: Optional[str] = None,
        billing_address: Optional[str] = None,
        tax_id: Optional[str] = None,
        order_metadata: Optional[Dict[str, Any]] = None
    ) -> Order:
        """
        Checkout: convert user's cart into an order.

        This is the main checkout entry point. It:
        1. Fetches the user's cart
        2. Validates all items (product active, licensed, seat capacity)
        3. Calculates total amount
        4. Creates Order with items (snapshot product/plan details)
        5. Clears the cart
        6. Returns the created order

        Args:
            hospital_id: Hospital/tenant UUID
            user_id: User UUID (who is checking out)
            db: Database session
            billing_name: Billing contact name (optional)
            billing_email: Billing email (optional)
            billing_address: Billing address (optional)
            tax_id: Tax ID (NPWP for Indonesia)
            order_metadata: Additional metadata (optional)

        Returns:
            Created Order object with items

        Raises:
            EntityNotFoundException: If cart not found
            ConflictException: If cart is empty or validation fails
            ForbiddenException: If product not licensed or seat capacity exceeded
        """
        # Get user's cart
        cart = await cart_service.get_user_cart(
            hospital_id=hospital_id,
            user_id=user_id,
            db=db
        )

        if not cart.items:
            raise ConflictException("Cannot checkout: cart is empty")

        # Validate cart items (license, active status, capacity)
        validation_results = await cart_service.validate_cart_for_checkout(cart.id, db)

        if not validation_results:
            raise ConflictException("Cart validation failed: no valid items")

        # Calculate total amount
        total_amount = Decimal('0.00')
        for validation in validation_results:
            total_amount += validation['total_price']

        # Create order and order items in a transaction
        order = Order(
            hospital_id=hospital_id,
            ordered_by=user_id,
            status='pending_approval',
            total_amount=total_amount,
            currency='IDR',
            billing_cycle=None,  # Will be derived from items or set to most common
            billing_name=billing_name,
            billing_email=billing_email,
            billing_address=billing_address,
            tax_id=tax_id,
            order_metadata=order_metadata or {}
        )
        db.add(order)
        await db.flush()
        await db.refresh(order)

        # Generate order number based on creation timestamp
        order.order_number = self._generate_order_number_from_id(order.id, order.created_at)
        await db.flush()

        # Track billing cycles to set order-level default (optional)
        billing_cycles = []

        # Create order items from cart items
        order_items = []
        for validation in validation_results:
            cart_item = validation['item']
            product = validation['product']
            plan = validation['plan']
            unit_price = validation['unit_price']
            total_price = validation['total_price']
            billing_cycle = cart_item.billing_cycle
            billing_cycles.append(billing_cycle)

            order_item = OrderItem(
                order_id=order.id,
                product_id=cart_item.product_id,
                plan_id=cart_item.plan_id,
                cart_item_id=cart_item.id,  # Track origin
                product_name=product.get('name', 'Unknown Product'),
                plan_name=plan.get('name') if plan else None,
                sku=product.get('sku') or product.get('code'),
                unit_price=unit_price,
                quantity=cart_item.quantity,
                billing_cycle=billing_cycle,
                total_price=total_price
            )
            db.add(order_item)
            await db.flush()
            await db.refresh(order_item)
            order_items.append(order_item)

        # Set order billing_cycle to most common among items (or first)
        if billing_cycles:
            from collections import Counter
            most_common = Counter(billing_cycles).most_common(1)[0][0]
            order.billing_cycle = most_common

        await db.flush()
        await db.refresh(order)

        # Clear the cart (but keep cart record)
        await cart_service.clear_cart(cart.id, db)

        # Invalidate orders list caches for this hospital
        await _invalidate_orders_list_caches(hospital_id)

        logger.info(
            "Order created via checkout",
            order_id=str(order.id),
            order_number=order.order_number,
            hospital_id=str(hospital_id),
            user_id=str(user_id),
            item_count=len(order_items),
            total=float(total_amount)
        )

        return order

    async def approve_order(
        self,
        order_id: UUID,
        approver_id: UUID,
        db: AsyncSession,
        notes: Optional[str] = None
    ) -> Order:
        """
        Approve an order (pending_approval → approved).

        Args:
            order_id: Order UUID
            approver_id: User UUID who is approving
            db: Database session
            notes: Optional approval notes

        Returns:
            Updated Order object

        Raises:
            EntityNotFoundException: If order not found
            InvalidStateTransitionException: If order is not pending_approval
        """
        # Fetch order
        order = await db.get(Order, order_id)
        if not order:
            raise EntityNotFoundException(entity_name="Order", entity_id=order_id)

        # Validate current status
        if order.status != 'pending_approval':
            raise InvalidStateTransitionException(
                f"Cannot approve order in '{order.status}' status"
            )

        # Update order
        order.status = 'approved'
        order.approved_by = approver_id
        order.approved_at = datetime.now(timezone.utc)
        if notes:
            order.approval_notes = notes

        await db.flush()
        await db.refresh(order)

        # Invalidate caches
        await _invalidate_order_caches(order)
        await _invalidate_orders_list_caches(order.hospital_id)

        # Auto-generate invoice when order is approved (async, non-blocking)
        # We don't wait for completion - invoices can be created later
        try:
            # Ensure order.items are loaded (they should be from earlier query with selectinload)
            if not order.items:
                from sqlalchemy.orm import selectinload
                stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
                result = await db.execute(stmt)
                order = result.scalar_one_or_none()
                if not order:
                    raise EntityNotFoundException(entity_name="Order", entity_id=order_id)

            if order.items:
                # Lazy import to avoid circular dependency
                from app.domain.invoices.services import InvoiceService
                invoice_service_instance = InvoiceService()
                invoice = await invoice_service_instance.create_invoice_from_order(
                    order_id=order_id,
                    hospital_id=order.hospital_id,
                    user_id=approver_id,
                    db=db,
                    due_days=30,
                    send_immediately=False  # Don't auto-send; manual review
                )
                logger.info(
                    "Invoice auto-created on order approval",
                    order_id=str(order_id),
                    invoice_id=str(invoice.id),
                    invoice_number=invoice.invoice_number
                )
        except Exception as e:
            # Don't fail order approval if invoice creation fails
            logger.error(
                f"Failed to auto-create invoice on order approval: {str(e)}"
            )

        logger.info(
            "Order approved",
            order_id=str(order_id),
            approver_id=str(approver_id)
        )

        return order

    async def reject_order(
        self,
        order_id: UUID,
        rejector_id: UUID,
        reason: str,
        db: AsyncSession
    ) -> Order:
        """
        Reject an order (pending_approval → rejected, terminal state).

        Args:
            order_id: Order UUID
            rejector_id: User UUID who is rejecting
            db: Database session
            reason: Rejection reason (required, max 1000 chars)

        Returns:
            Updated Order object

        Raises:
            EntityNotFoundException: If order not found
            InvalidStateTransitionException: If order is not pending_approval
        """
        # Fetch order
        order = await db.get(Order, order_id)
        if not order:
            raise EntityNotFoundException(entity_name="Order", entity_id=order_id)

        # Validate current status
        if order.status != 'pending_approval':
            raise InvalidStateTransitionException(
                f"Cannot reject order in '{order.status}' status"
            )

        # Update order
        order.status = 'rejected'
        order.order_metadata = {**(order.order_metadata or {}), 'rejection_reason': reason}
        order.order_metadata['rejected_at'] = datetime.now(timezone.utc).isoformat()
        order.order_metadata['rejected_by'] = str(rejector_id)

        await db.flush()
        await db.refresh(order)

        # Invalidate caches
        await _invalidate_order_caches(order)
        await _invalidate_orders_list_caches(order.hospital_id)

        logger.info(
            "Order rejected",
            order_id=str(order_id),
            rejector_id=str(rejector_id),
            reason=reason[:100]
        )

        return order

    async def cancel_order(
        self,
        order_id: UUID,
        canceller_id: UUID,
        db: AsyncSession,
        reason: Optional[str] = None
    ) -> Order:
        """
        Cancel an order (pending_approval → cancelled, terminal state).

        Args:
            order_id: Order UUID
            canceller_id: User UUID who is cancelling
            db: Database session
            reason: Optional cancellation reason

        Returns:
            Updated Order object

        Raises:
            EntityNotFoundException: If order not found
            InvalidStateTransitionException: If order is not pending_approval
        """
        # Fetch order
        order = await db.get(Order, order_id)
        if not order:
            raise EntityNotFoundException(entity_name="Order", entity_id=order_id)

        # Validate current status (only pending_approval can be cancelled)
        if order.status != 'pending_approval':
            raise InvalidStateTransitionException(
                f"Cannot cancel order in '{order.status}' status"
            )

        # Update order
        order.status = 'cancelled'
        order.cancelled_by = canceller_id
        order.cancelled_at = datetime.now(timezone.utc)
        if reason:
            order.cancellation_reason = reason
            order.order_metadata = {**(order.order_metadata or {}), 'cancellation_reason': reason}

        await db.flush()
        await db.refresh(order)

        # Invalidate caches
        await _invalidate_order_caches(order)
        await _invalidate_orders_list_caches(order.hospital_id)

        logger.info(
            "Order cancelled",
            order_id=str(order_id),
            canceller_id=str(canceller_id),
            reason=reason[:100] if reason else None
        )

        return order

    async def list_orders(
        self,
        hospital_id: Optional[UUID],
        user_id: UUID,
        is_superadmin: bool = False,
        status_filter: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
        db: AsyncSession = None
    ) -> Tuple[List[Order], int, int, int]:
        """
        List orders with filtering, pagination, and hospital isolation.

        Args:
            hospital_id: Hospital ID filter (None for superadmin = all)
            user_id: Current user ID (for permission context)
            is_superadmin: Whether the user is superadmin (sees all)
            status_filter: Optional status filter
            page: Page number (1-based)
            limit: Items per page (max 100)
            db: Database session

        Returns:
            Tuple of (orders_list, total, page, total_pages)
        """
        limit = min(limit, 100)
        offset = (page - 1) * limit

        # Build query
        stmt = select(Order)

        # Hospital isolation
        if not is_superadmin:
            if not hospital_id:
                raise ForbiddenException("User must be associated with a hospital")
            stmt = stmt.where(Order.hospital_id == hospital_id)

        # Status filter
        if status_filter:
            stmt = stmt.where(Order.status == status_filter)

        # Order by created_at DESC
        stmt = stmt.order_by(Order.created_at.desc())

        # Count total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        result = await db.execute(count_stmt)
        total = result.scalar_one()

        # Pagination with eager loading
        from sqlalchemy.orm import selectinload
        stmt = stmt.options(selectinload(Order.items)).offset(offset).limit(limit)
        result = await db.execute(stmt)
        orders = result.scalars().all()

        total_pages = (total + limit - 1) // limit

        return list(orders), total, page, total_pages

    async def get_order(
        self,
        order_id: UUID,
        user_id: UUID,
        is_superadmin: bool = False,
        hospital_id: Optional[UUID] = None,
        db: AsyncSession = None
    ) -> Optional[Order]:
        """
        Get a single order by ID with hospital isolation check.

        Args:
            order_id: Order UUID
            user_id: Current user ID
            is_superadmin: Whether user is superadmin
            hospital_id: User's hospital ID (for non-superadmin)
            db: Database session

        Returns:
            Order object if found and accessible, None if not found

        Raises:
            ForbiddenException: If order belongs to different hospital
        """
        # Try cache first
        cache_key = _cache_key_order(str(order_id))
        cached = await self.cache_service.get(cache_key)
        if cached:
            if not is_superadmin and cached.hospital_id != hospital_id:
                raise ForbiddenException("Order does not belong to your hospital")
            return cached

        # Fetch with items
        from sqlalchemy.orm import selectinload
        stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
        result = await db.execute(stmt)
        order = result.scalar_one_or_none()

        if not order:
            return None

        # Check hospital access
        if not is_superadmin:
            if order.hospital_id != hospital_id:
                raise ForbiddenException("Order does not belong to your hospital")

        # Cache the order
        await self.cache_service.set(cache_key, order, ttl=ORDER_TTL)

        return order

    async def check_escalated_orders(self, db: AsyncSession) -> List[Order]:
        """
        Find orders that have been pending_approval for more than 48 hours (escalated).

        Returns:
            List of escalated Order objects
        """
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=48)

        stmt = select(Order).where(
            and_(
                Order.status == 'pending_approval',
                Order.created_at < cutoff_time
            )
        ).order_by(Order.created_at.asc())

        result = await db.execute(stmt)
        orders = result.scalars().all()

        return list(orders)

    # ==================== INVOICE & PAYMENT WORKFLOW ====================

    async def mark_invoice_sent(
        self,
        order_id: UUID,
        sent_by: UUID,
        db: AsyncSession,
        invoice_number: Optional[str] = None
    ) -> Order:
        """
        Mark an approved order as invoice_sent.

        Args:
            order_id: Order UUID
            sent_by: User UUID who sent the invoice
            db: Database session
            invoice_number: Optional invoice number (stored in order_metadata if provided)

        Returns:
            Updated Order object

        Raises:
            EntityNotFoundException: If order not found
            InvalidStateTransitionException: If order is not approved
        """
        order = await db.get(Order, order_id)
        if not order:
            raise EntityNotFoundException(entity_name="Order", entity_id=order_id)

        if order.status != 'approved':
            raise InvalidStateTransitionException(
                f"Cannot send invoice for order in '{order.status}' status"
            )

        order.status = 'invoice_sent'
        order.invoice_sent_at = datetime.now(timezone.utc)
        order.invoice_sent_by = sent_by

        # Store invoice number in order_metadata if provided
        if invoice_number:
            order.order_metadata = {**(order.order_metadata or {}), 'invoice_number': invoice_number}

        await db.flush()
        await db.refresh(order)

        await _invalidate_order_caches(order)
        await _invalidate_orders_list_caches(order.hospital_id)

        logger.info("Invoice marked as sent", order_id=str(order_id), invoice_number=invoice_number)

        return order

    async def mark_payment_received(
        self,
        order_id: UUID,
        db: AsyncSession,
        payment_method: Optional[str] = None,
        payment_reference: Optional[str] = None
    ) -> Order:
        """
        Mark an invoice_sent order as payment_received.

        Args:
            order_id: Order UUID
            db: Database session
            payment_method: Payment method (bank transfer, etc.)
            payment_reference: Payment reference/transaction ID

        Returns:
            Updated Order object

        Raises:
            EntityNotFoundException: If order not found
            InvalidStateTransitionException: If order is not invoice_sent
        """
        order = await db.get(Order, order_id)
        if not order:
            raise EntityNotFoundException(entity_name="Order", entity_id=order_id)

        if order.status != 'invoice_sent':
            raise InvalidStateTransitionException(
                f"Cannot mark payment for order in '{order.status}' status"
            )

        order.status = 'payment_received'
        order.payment_received_at = datetime.now(timezone.utc)

        await db.flush()
        await db.refresh(order)

        await _invalidate_order_caches(order)
        await _invalidate_orders_list_caches(order.hospital_id)

        logger.info("Payment received", order_id=str(order_id), payment_method=payment_method)

        return order

    async def complete_order(
        self,
        order_id: UUID,
        db: AsyncSession,
        completed_by: Optional[UUID] = None
    ) -> Order:
        """
        Mark a payment_received order as completed and activate licenses.

        Args:
            order_id: Order UUID
            db: Database session
            completed_by: User ID who is completing the order (optional, defaults to order.ordered_by)

        Returns:
            Updated Order object

        Raises:
            EntityNotFoundException: If order not found
            InvalidStateTransitionException: If order is not payment_received
        """
        # Fetch order with items eagerly loaded to avoid lazy load issues
        from sqlalchemy.orm import selectinload
        stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
        result = await db.execute(stmt)
        order = result.scalar_one_or_none()

        if not order:
            raise EntityNotFoundException(entity_name="Order", entity_id=order_id)

        if order.status != 'payment_received':
            raise InvalidStateTransitionException(
                f"Cannot complete order in '{order.status}' status"
            )

        # Determine who activated the license (system or admin)
        activated_by = completed_by if completed_by else (order.ordered_by if order.ordered_by else order.id)

        # Activate licenses for the order BEFORE changing status to completed
        # License activation expects order to be in 'payment_received' state
        try:
            # Lazy import to avoid circular dependency
            from app.domain.licenses.services import LicenseService
            license_service_instance = LicenseService()
            # Activate licenses (assign seats to users)
            # order.items is already loaded via selectinload above
            seat_assignments = await license_service_instance.activate_license_for_order(
                db=db,
                order=order,
                order_items=order.items,
                activated_by=activated_by
            )

            logger.info(
                f"Licenses activated for order {order_id}: {len(seat_assignments)} seats created"
            )
        except Exception as e:
            logger.error(
                f"Failed to activate licenses for order {order_id}: {str(e)}",
                exc_info=True
            )
            # Don't fail the order completion - just log
            # TODO: Could implement retry mechanism or alert

        # Now mark order as completed after licenses are activated
        order.status = 'completed'
        order.completed_at = datetime.now(timezone.utc)

        await db.flush()
        # Note: Do NOT refresh order here because that would expire order.items relationship

        await _invalidate_order_caches(order)
        await _invalidate_orders_list_caches(order.hospital_id)

        logger.info(f"Order completed: {order_id}")

        return order


# Global service instance
order_service = OrderService()
