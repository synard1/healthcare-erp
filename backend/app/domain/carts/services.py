"""
CartService - Business logic for shopping cart operations.
Handles cart management, item validation, price calculation, and license checks.
"""

import uuid
import logging
from typing import Optional, List, Tuple, TYPE_CHECKING
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, update, and_
from sqlalchemy.exc import IntegrityError, NoResultFound
from app.core.exceptions import EntityNotFoundException, ConflictException, ForbiddenException
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.domain.tenants.models import Hospital
from app.domain.users.models import User

# Import models
from .models import Cart, CartItem
# Import services for validation
from app.domain.products.services import products_service

if TYPE_CHECKING:
    from app.domain.licenses.services import LicenseService

logger = logging.getLogger(__name__)

# Cache TTLs
CART_TTL = 300  # 5 minutes
CART_ITEMS_TTL = 300  # 5 minutes


def _cache_key_cart(cart_id: str) -> str:
    """Generate cache key for cart."""
    return f"cart:{cart_id}"


def _cache_key_cart_items(cart_id: str) -> str:
    """Generate cache key for cart items list."""
    return f"cart_items:{cart_id}"


def _cache_key_user_cart(hospital_id: str, user_id: Optional[str], session_token: Optional[str]) -> str:
    """Generate cache key for user's cart lookup."""
    if user_id:
        return f"user_cart:{hospital_id}:user:{user_id}"
    elif session_token:
        return f"user_cart:{hospital_id}:session:{session_token}"
    else:
        return f"user_cart:{hospital_id}:anon"


async def _invalidate_cart_caches(cart: Cart) -> None:
    """Invalidate all cache entries for a cart."""
    cache_keys = [
        _cache_key_cart(str(cart.id)),
        _cache_key_cart_items(str(cart.id)),
        _cache_key_user_cart(str(cart.hospital_id), str(cart.user_id) if cart.user_id else None, cart.session_token),
    ]
    for key in cache_keys:
        try:
            await hybrid_cache_service.delete(key)
        except Exception as e:
            logger.warning(f"Failed to invalidate cart cache key {key}: {e}")


class CartService:
    """Service for shopping cart operations with validation and synchronization."""

    def __init__(self):
        self.cache_service = hybrid_cache_service

    # ==================== CART MANAGEMENT ====================

    async def get_user_cart(
        self,
        hospital_id: uuid.UUID,
        user_id: Optional[uuid.UUID] = None,
        session_token: Optional[str] = None,
        db: AsyncSession = None
    ) -> Cart:
        """
        Get or create a cart for a user/session.

        Args:
            hospital_id: Hospital ID (tenant)
            user_id: Optional user ID (for authenticated users)
            session_token: Optional session token (for anonymous carts)
            db: Database session

        Returns:
            Cart object

        Note: One cart per user/session per hospital. Creates new cart if none exists.
        """
        # Build cache key
        cache_key = _cache_key_user_cart(str(hospital_id), str(user_id) if user_id else None, session_token)

        # Try cache first (if db not provided, we need fresh cart)
        if db is not None:
            cached = await self.cache_service.get(cache_key)
            if cached:
                logger.debug("Cart cache hit", hospital_id=str(hospital_id), user_id=str(user_id) if user_id else None)
                return cached

        # Query for existing cart
        stmt = select(Cart).where(
            Cart.hospital_id == hospital_id,
            Cart.user_id == user_id if user_id else None,
            Cart.session_token == session_token if session_token else None
        ).order_by(Cart.created_at.desc())

        result = await db.execute(stmt)
        cart = result.scalar_one_or_none()

        if not cart:
            # Create new cart
            cart = Cart(
                hospital_id=hospital_id,
                user_id=user_id,
                session_token=session_token,
                cart_metadata={}
            )
            db.add(cart)
            await db.flush()
            await db.refresh(cart)
            logger.info("Created new cart", cart_id=str(cart.id), hospital_id=str(hospital_id))
        else:
            logger.debug("Found existing cart", cart_id=str(cart.id))

        # Cache the cart
        if db is not None:
            await self.cache_service.set(cache_key, cart, ttl=CART_TTL)
            # Also cache by cart ID
            await self.cache_service.set(_cache_key_cart(str(cart.id)), cart, ttl=CART_TTL)

        return cart

    async def add_item(
        self,
        hospital_id: uuid.UUID,
        product_id: uuid.UUID,
        plan_id: uuid.UUID,
        db: AsyncSession,
        user_id: Optional[uuid.UUID] = None,
        session_token: Optional[str] = None,
        billing_cycle: str = "monthly",
        quantity: int = 1,
        notes: Optional[str] = None
    ) -> Tuple[CartItem, Cart]:
        """
        Add an item to the cart with validation.

        Args:
            hospital_id: Hospital ID
            product_id: Product ID
            plan_id: Product plan ID
            db: Database session
            user_id: Optional user ID
            session_token: Optional session token
            billing_cycle: monthly, yearly, or one-time
            quantity: Quantity (>= 1)
            notes: Optional notes

        Returns:
            Tuple of (created CartItem, updated Cart)

        Raises:
            EntityNotFoundException: If product or plan doesn't exist
            ConflictException: If plan doesn't belong to product, or product not licensed
            ForbiddenException: If seat capacity would be exceeded
            ConflictException: If duplicate item exists
        """
        # Validate product exists and belongs to hospital
        try:
            product = await products_service.get_product(product_id, hospital_id=hospital_id)
        except EntityNotFoundException:
            raise EntityNotFoundException(entity_name="Product", entity_id=product_id)

        # Validate product is active
        if not product.get("is_active", True):
            raise ConflictException(f"Product '{product.get('name')}' is not active")

        # Validate plan exists, belongs to product, and is active
        try:
            plan = await products_service.get_product_plan(product_id, plan_id)
        except EntityNotFoundException:
            raise EntityNotFoundException(entity_name="ProductPlan", entity_id=plan_id)

        if plan.get("product_id") != product_id:
            raise ConflictException(f"Plan {plan_id} does not belong to product {product_id}")

        if not plan.get("is_active", True):
            raise ConflictException(f"Plan '{plan.get('name')}' is not active")

        # Validate billing cycle matches plan type (if plan is only one type)
        # For now, we allow any billing_cycle; price will be looked up accordingly

        # Check if product is licensed for this hospital
        # Note: We check license by product code (from product.code), not product_id
        product_code = product.get("sku") or product.get("code")
        if not product_code:
            # If no code, we can't check license - assume allowed (or raise error?)
            logger.warning("Product has no code for license validation", product_id=product_id)

        license_obj = None
        if product_code:
            # Lazy import to avoid circular dependency
            from app.domain.licenses.services import license_service as _license_service
            license_obj = await _license_service.validate_access(
                db=db,
                user_id=user_id if user_id else uuid.UUID('00000000-0000-0000-0000-000000000000'),  # Dummy for system check
                hospital_id=hospital_id,
                product_code=product_code
            )
            if not license_obj:
                raise ForbiddenException(detail=f"Product '{product.get('name')}' is not licensed for this hospital")

        # For per-seat products, check seat capacity vs cart quantity
        if license_obj and license_obj.seat_capacity is not None:
            # Current usage including existing assignments
            current_usage = license_obj.seat_usage_count or 0
            # Check if adding this quantity would exceed capacity
            # Note: We need to consider existing cart items for this product
            # Get or create cart
            cart = await self.get_user_cart(hospital_id, user_id, session_token, db)

            # Sum existing cart quantities for same product (across all plans)
            existing_cart_qty = 0
            for item in cart.items:
                if item.product_id == product_id:
                    existing_cart_qty += item.quantity

            if current_usage + existing_cart_qty + quantity > license_obj.seat_capacity:
                raise ForbiddenException(
                    detail=f"Seat capacity exceeded. License allows {license_obj.seat_capacity} seats. "
                           f"Currently assigned: {current_usage}, in cart: {existing_cart_qty}, requested: {quantity}"
                )

        # Get or create cart
        cart = await self.get_user_cart(hospital_id, user_id, session_token, db)

        # Check for duplicate item (same product, plan, billing_cycle)
        for existing_item in cart.items:
            if (existing_item.product_id == product_id and
                existing_item.plan_id == plan_id and
                existing_item.billing_cycle == billing_cycle):
                raise ConflictException(
                    f"Item with product '{product.get('name')}', plan '{plan.get('name')}', "
                    f"and billing cycle '{billing_cycle}' already in cart"
                )

        # Determine unit price based on billing_cycle
        unit_price = Decimal('0.00')
        if billing_cycle == 'monthly':
            unit_price = Decimal(str(plan.get("price_monthly") or 0))
        elif billing_cycle == 'yearly':
            unit_price = Decimal(str(plan.get("price_yearly") or 0))
        elif billing_cycle == 'one-time':
            unit_price = Decimal(str(plan.get("price_one_time") or 0))
        else:
            raise ConflictException(f"Invalid billing cycle: {billing_cycle}")

        # Create cart item
        cart_item = CartItem(
            cart_id=cart.id,
            product_id=product_id,
            plan_id=plan_id,
            billing_cycle=billing_cycle,
            quantity=quantity,
            notes=notes,
            unit_price=unit_price  # Store price at time of addition (for price lock)
        )
        db.add(cart_item)
        await db.flush()
        await db.refresh(cart_item)

        # Update cart total and timestamp
        cart.updated_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(cart)

        # Invalidate caches
        await _invalidate_cart_caches(cart)

        logger.info(
            "Added item to cart",
            cart_id=str(cart.id),
            product_id=str(product_id),
            plan_id=str(plan_id),
            quantity=quantity,
            unit_price=str(unit_price)
        )

        return cart_item, cart

    async def update_item(
        self,
        item_id: uuid.UUID,
        cart_id: uuid.UUID,
        db: AsyncSession,
        quantity: Optional[int] = None,
        notes: Optional[str] = None
    ) -> Tuple[CartItem, Cart]:
        """
        Update cart item quantity and/or notes.

        Args:
            item_id: Cart item ID
            cart_id: Cart ID (for ownership validation)
            db: Database session
            quantity: New quantity (must be >= 1)
            notes: New notes

        Returns:
            Tuple of (updated CartItem, updated Cart)

        Raises:
            EntityNotFoundException: If item not found or doesn't belong to cart
        """
        # Fetch item
        item = await db.get(CartItem, item_id)
        if not item or item.cart_id != cart_id:
            raise EntityNotFoundException(entity_name="CartItem", entity_id=item_id)

        # Update fields
        if quantity is not None:
            if quantity < 1:
                raise ConflictException("Quantity must be >= 1")
            item.quantity = quantity
        if notes is not None:
            item.notes = notes

        item.updated_at = datetime.now(timezone.utc)

        # Update cart timestamp
        cart = await db.get(Cart, cart_id)
        if not cart:
            raise EntityNotFoundException(entity_name="Cart", entity_id=cart_id)
        cart.updated_at = datetime.now(timezone.utc)

        await db.flush()
        await db.refresh(item)
        await db.refresh(cart)

        # Invalidate caches
        await _invalidate_cart_caches(cart)

        logger.info("Updated cart item", item_id=str(item_id), quantity=quantity)

        return item, cart

    async def remove_item(
        self,
        item_id: uuid.UUID,
        cart_id: uuid.UUID,
        db: AsyncSession
    ) -> Cart:
        """
        Remove an item from the cart.

        Args:
            item_id: Cart item ID
            cart_id: Cart ID (for ownership validation)
            db: Database session

        Returns:
            Updated Cart

        Raises:
            EntityNotFoundException: If item not found or doesn't belong to cart
        """
        # Fetch item
        item = await db.get(CartItem, item_id)
        if not item or item.cart_id != cart_id:
            raise EntityNotFoundException(entity_name="CartItem", entity_id=item_id)

        # Get cart before deletion
        cart = await db.get(Cart, cart_id)
        if not cart:
            raise EntityNotFoundException(entity_name="Cart", entity_id=cart_id)

        # Delete item
        await db.delete(item)
        cart.updated_at = datetime.now(timezone.utc)

        await db.flush()
        await db.refresh(cart)

        # Invalidate caches
        await _invalidate_cart_caches(cart)

        logger.info("Removed cart item", item_id=str(item_id), cart_id=str(cart_id))

        return cart

    async def clear_cart(self, cart_id: uuid.UUID, db: AsyncSession) -> None:
        """
        Remove all items from a cart.

        Args:
            cart_id: Cart ID
            db: Database session
        """
        # Delete all items
        stmt = delete(CartItem).where(CartItem.cart_id == cart_id)
        await db.execute(stmt)

        # Update cart timestamp
        cart = await db.get(Cart, cart_id)
        if cart:
            cart.updated_at = datetime.now(timezone.utc)
            await db.flush()
            await db.refresh(cart)

            # Invalidate caches
            await _invalidate_cart_caches(cart)

        logger.info("Cleared cart", cart_id=str(cart_id))

    # ==================== VALIDATION & CHECKOUT ====================

    async def validate_cart_for_checkout(
        self,
        cart_id: uuid.UUID,
        db: AsyncSession
    ) -> List[dict]:
        """
        Validate cart items before checkout.

        Checks:
        - Cart has items
        - All products are still active
        - All products are licensed
        - Seat capacity not exceeded

        Args:
            cart_id: Cart ID
            db: Database session

        Returns:
            List of validated items with computed prices

        Raises:
            EntityNotFoundException: If cart not found
            ForbiddenException: If validation fails (license, capacity)
            ConflictException: If cart is empty or product inactive
        """
        cart = await db.get(Cart, cart_id)
        if not cart:
            raise EntityNotFoundException(entity_name="Cart", entity_id=cart_id)

        if not cart.items:
            raise ConflictException("Cannot checkout: cart is empty")

        validated_items = []
        hospital_id = cart.hospital_id

        for item in cart.items:
            # Validate product is active
            try:
                product = await products_service.get_product(item.product_id, hospital_id=hospital_id)
            except EntityNotFoundException:
                raise ConflictException(
                    f"Product '{item.product_id}' no longer exists or is not accessible"
                )

            if not product.get("is_active", True):
                raise ConflictException(f"Product '{product.get('name')}' is no longer active")

            # Validate license
            product_code = product.get("sku") or product.get("code")
            if product_code:
                # Lazy import to avoid circular dependency
                from app.domain.licenses.services import license_service as _license_service
                license_obj = await _license_service.validate_access(
                    db=db,
                    user_id=cart.user_id if cart.user_id else uuid.UUID('00000000-0000-0000-0000-000000000000'),
                    hospital_id=hospital_id,
                    product_code=product_code
                )
                if not license_obj:
                    raise ForbiddenException(
                        detail=f"Product '{product.get('name')}' is no longer licensed for this hospital"
                    )

                # Check seat capacity for per-seat licenses
                if license_obj.seat_capacity is not None:
                    current_usage = license_obj.seat_usage_count or 0
                    # Sum all cart items for this product (not just current item)
                    all_product_qty = 0
                    for ci in cart.items:
                        if ci.product_id == item.product_id:
                            all_product_qty += ci.quantity

                    if current_usage + all_product_qty > license_obj.seat_capacity:
                        raise ForbiddenException(
                            f"Seat capacity exceeded for product '{product.get('name')}'. "
                            f"License capacity: {license_obj.seat_capacity}, "
                            f"currently assigned: {current_usage}, in cart: {all_product_qty}"
                        )

            # Compute unit price based on plan
            plan = item.plan
            unit_price = Decimal('0.00')
            if item.billing_cycle == 'monthly':
                unit_price = Decimal(str(plan.price_monthly or 0)) if plan else Decimal('0.00')
            elif item.billing_cycle == 'yearly':
                unit_price = Decimal(str(plan.price_yearly or 0)) if plan else Decimal('0.00')
            elif item.billing_cycle == 'one-time':
                unit_price = Decimal(str(plan.price_one_time or 0)) if plan else Decimal('0.00')

            validated_items.append({
                'item': item,
                'product': product,
                'plan': plan,
                'unit_price': unit_price,
                'total_price': unit_price * item.quantity
            })

        logger.info("Cart validated for checkout", cart_id=str(cart_id), item_count=len(validated_items))
        return validated_items

    # ==================== CLEANUP & SYNC ====================

    async def cleanup_abandoned_carts(
        self,
        hospital_id: uuid.UUID,
        db: AsyncSession,
        older_than_days: int = 30
    ) -> int:
        """
        Delete abandoned carts (no orders, updated more than X days ago).

        Args:
            hospital_id: Hospital ID (tenant scoped)
            db: Database session
            older_than_days: Age threshold in days (default 30)

        Returns:
            Number of carts deleted
        """
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=older_than_days)

        # Find carts with no orders and old updated_at
        stmt = delete(Cart).where(
            and_(
                Cart.hospital_id == hospital_id,
                Cart.updated_at < cutoff_date,
                # Note: We don't have orders table yet; placeholder for future join
                # For now, we check if cart has no items (empty) OR very old
                # In future, this will join with orders to ensure no linked order
                # For Phase 4-02, we'll do simple deletion
                Cart.items == []  # Empty carts only for now (will be enhanced in Phase 4-03)
            )
        ).returning(Cart.id)

        result = await db.execute(stmt)
        deleted_ids = result.scalars().all()
        count = len(deleted_ids)

        # Invalidate cache for each deleted cart (if needed)
        for cart_id in deleted_ids:
            try:
                await self.cache_service.delete(_cache_key_cart(str(cart_id)))
            except Exception:
                pass

        logger.info("Cleaned up abandoned carts", hospital_id=str(hospital_id), deleted_count=count)
        return count

    async def sync_cart_across_devices(
        self,
        cart_id: uuid.UUID,
        db: AsyncSession
    ) -> Cart:
        """
        Get cart for cross-device synchronization.

        Args:
            cart_id: Cart ID
            db: Database session

        Returns:
            Cart with items (bypasses cache to get latest)

        Note: Client should poll this endpoint periodically. The server returns
        the current cart state; client compares last_updated_at with local.
        """
        # Bypass cache to get freshest data
        cart = await db.get(Cart, cart_id)
        if not cart:
            raise EntityNotFoundException(entity_name="Cart", entity_id=cart_id)

        # Eager load items
        await db.refresh(cart, attribute_names=['items'])

        logger.debug("Synced cart across devices", cart_id=str(cart_id))
        return cart

    async def get_cart_last_updated(self, cart_id: uuid.UUID, db: AsyncSession) -> datetime:
        """
        Get the last_updated_at timestamp for a cart.

        Args:
            cart_id: Cart ID
            db: Database session

        Returns:
            datetime of last cart update
        """
        cart = await db.get(Cart, cart_id)
        if not cart:
            raise EntityNotFoundException(entity_name="Cart", entity_id=cart_id)
        return cart.updated_at


# Global service instance
cart_service = CartService()

