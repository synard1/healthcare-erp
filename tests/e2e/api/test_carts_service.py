"""
Cart Service Unit Tests
Tests for CartService business logic.
"""

import pytest
from uuid import uuid4
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.carts.services import CartService
from app.domain.carts.models import Cart, CartItem
from app.domain.rbac.models import Product, ProductPlan
from app.domain.licenses.models import License
from app.domain.tenants.models import Hospital
from app.domain.users.models import User
from app.core.exceptions import EntityNotFoundException, ConflictException, ForbiddenException

# No external conftest imports needed - fixtures are auto-discovered


@pytest.fixture
async def cart_service() -> CartService:
    """Fixture for CartService."""
    return CartService()


@pytest.fixture
async def product_with_plan(
    db: AsyncSession
) -> tuple[Product, ProductPlan]:
    """Create a product with an active plan for testing."""
    product = Product(
        id=uuid4(),
        sku="TEST001",
        name="Test Product",
        description="A test product",
        is_active=True
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)

    plan = ProductPlan(
        id=uuid4(),
        product_id=product.id,
        name="Test Plan",
        sku="TESTPLAN001",
        price_monthly=Decimal('99.00'),
        price_yearly=Decimal('990.00'),
        price_one_time=Decimal('1990.00'),
        is_active=True,
        tier_level=1
    )
    db.add(plan)
    await db.flush()
    await db.refresh(plan)

    return product, plan


@pytest.fixture
async def license_for_product(
    db: AsyncSession,
    test_hospital: Hospital,
    product_with_plan: tuple[Product, ProductPlan]
) -> License:
    """Create a license for the test product."""
    product, plan = product_with_plan

    license_obj = License(
        id=uuid4(),
        hospital_id=test_hospital.id,
        product_id=product.id,
        plan_id=plan.id,
        assigned_by=uuid4(),  # dummy
        status='active',
        seat_capacity=None,  # unlimited
        seat_usage_count=0
    )
    db.add(license_obj)
    await db.flush()
    await db.refresh(license_obj)

    return license_obj


class TestCartService:
    """Tests for CartService."""

    @pytest.mark.asyncio
    async def test_get_user_cart_creates_new_if_none(
        self, db: AsyncSession, users: dict, test_hospital: Hospital, cart_service: CartService
    ):
        """Test get_user_cart creates a new cart if none exists."""
        admin_user = users["hospital_admin_user"]

        cart = await cart_service.get_user_cart(
            hospital_id=test_hospital.id,
            user_id=admin_user.id,
            session_token=None,
            db=db
        )

        assert cart is not None
        assert cart.hospital_id == test_hospital.id
        assert cart.user_id == admin_user.id
        assert cart.session_token is None
        assert cart.id is not None

    @pytest.mark.asyncio
    async def test_get_user_cart_returns_existing(
        self, db: AsyncSession, users: dict, test_hospital: Hospital, cart_service: CartService
    ):
        """Test get_user_cart returns existing cart."""
        admin_user = users["hospital_admin_user"]

        cart1 = await cart_service.get_user_cart(
            hospital_id=test_hospital.id,
            user_id=admin_user.id,
            session_token=None,
            db=db
        )

        cart2 = await cart_service.get_user_cart(
            hospital_id=test_hospital.id,
            user_id=admin_user.id,
            session_token=None,
            db=db
        )

        assert cart1.id == cart2.id

    @pytest.mark.asyncio
    async def test_add_item_creates_cart_item(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], license_for_product: License,
        cart_service: CartService
    ):
        """Test add_item creates a cart item with correct price."""
        admin_user = users["hospital_admin_user"]
        product, product_plan = product_with_plan

        cart_item, cart = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=product_plan.id,
            db=db,
            user_id=admin_user.id,
            session_token=None,
            billing_cycle='monthly',
            quantity=2
        )

        assert cart_item.id is not None
        assert cart_item.cart_id == cart.id
        assert cart_item.product_id == product.id
        assert cart_item.plan_id == product_plan.id
        assert cart_item.billing_cycle == 'monthly'
        assert cart_item.quantity == 2

        # Check price calculation from plan
        expected_unit_price = Decimal(str(product_plan.price_monthly or 0))
        assert cart_item.unit_price == expected_unit_price
        assert cart_item.total_price == expected_unit_price * 2

    @pytest.mark.asyncio
    async def test_add_item_price_calculation_yearly(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], license_for_product: License,
        cart_service: CartService
    ):
        """Test add_item calculates price correctly for yearly billing."""
        admin_user = users["hospital_admin_user"]
        product, product_plan = product_with_plan

        cart_item, _ = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=product_plan.id,
            db=db,
            user_id=admin_user.id,
            billing_cycle='yearly',
            quantity=1
        )

        expected_price = Decimal(str(product_plan.price_yearly or 0))
        assert cart_item.unit_price == expected_price
        assert cart_item.total_price == expected_price

    @pytest.mark.asyncio
    async def test_add_item_price_calculation_one_time(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], license_for_product: License,
        cart_service: CartService
    ):
        """Test add_item calculates price correctly for one-time billing."""
        admin_user = users["hospital_admin_user"]
        product, product_plan = product_with_plan

        cart_item, _ = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=product_plan.id,
            db=db,
            user_id=admin_user.id,
            billing_cycle='one-time',
            quantity=1
        )

        expected_price = Decimal(str(product_plan.price_one_time or 0))
        assert cart_item.unit_price == expected_price
        assert cart_item.total_price == expected_price

    @pytest.mark.asyncio
    async def test_add_item_raises_for_nonexistent_product(
        self, db: AsyncSession, users: dict, test_hospital: Hospital, cart_service: CartService
    ):
        """Test add_item raises EntityNotFoundException for non-existent product."""
        admin_user = users["hospital_admin_user"]
        fake_product_id = uuid4()
        fake_plan_id = uuid4()

        with pytest.raises(EntityNotFoundException) as exc_info:
            await cart_service.add_item(
                hospital_id=test_hospital.id,
                product_id=fake_product_id,
                plan_id=fake_plan_id,
                db=db,
                user_id=admin_user.id,
                billing_cycle='monthly'
            )
        assert "Product" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_add_item_raises_for_invalid_plan(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], cart_service: CartService
    ):
        """Test add_item raises EntityNotFoundException for invalid plan."""
        admin_user = users["hospital_admin_user"]
        product, _ = product_with_plan  # we have product, but we need a fake plan
        fake_plan_id = uuid4()

        with pytest.raises(EntityNotFoundException) as exc_info:
            await cart_service.add_item(
                hospital_id=test_hospital.id,
                product_id=product.id,
                plan_id=fake_plan_id,
                db=db,
                user_id=admin_user.id,
                billing_cycle='monthly'
            )
        assert "ProductPlan" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_add_item_prevents_duplicate(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], license_for_product: License,
        cart_service: CartService
    ):
        """Test add_item raises ConflictException for duplicate item."""
        admin_user = users["hospital_admin_user"]
        product, product_plan = product_with_plan

        # Add to cart once
        cart_item1, _ = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=product_plan.id,
            db=db,
            user_id=admin_user.id,
            billing_cycle='monthly',
            quantity=1
        )

        # Add same item again - should raise ConflictException
        with pytest.raises(ConflictException) as exc_info:
            await cart_service.add_item(
                hospital_id=hospital.id,
                product_id=product.id,
                plan_id=product_plan.id,
                db=db,
                user_id=admin_user.id,
                billing_cycle='monthly',
                quantity=1
            )
        assert "already in cart" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_update_item_changes_quantity(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], license_for_product: License,
        cart_service: CartService
    ):
        """Test update_item changes quantity correctly."""
        admin_user = users["hospital_admin_user"]
        product, product_plan = product_with_plan

        cart_item, cart = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=product_plan.id,
            db=db,
            user_id=admin_user.id,
            billing_cycle='monthly',
            quantity=1
        )

        updated_item, updated_cart = await cart_service.update_item(
            item_id=cart_item.id,
            cart_id=cart.id,
            db=db,
            quantity=5
        )

        assert updated_item.quantity == 5
        assert updated_item.total_price == updated_item.unit_price * 5
        assert updated_cart.updated_at > cart.updated_at

    @pytest.mark.asyncio
    async def test_remove_item_deletes_from_cart(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], license_for_product: License,
        cart_service: CartService
    ):
        """Test remove_item removes item from cart."""
        admin_user = users["hospital_admin_user"]
        product, product_plan = product_with_plan

        cart_item, cart = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=product_plan.id,
            db=db,
            user_id=admin_user.id,
            billing_cycle='monthly'
        )

        result_cart = await cart_service.remove_item(
            item_id=cart_item.id,
            cart_id=cart.id,
            db=db
        )

        # Verify item is gone
        with pytest.raises(EntityNotFoundException):
            await cart_service.update_item(
                item_id=cart_item.id,
                cart_id=cart.id,
                db=db,
                quantity=2
            )

        assert result_cart.updated_at > cart.updated_at

    @pytest.mark.asyncio
    async def test_clear_cart_removes_all_items(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], license_for_product: License,
        cart_service: CartService
    ):
        """Test clear_cart removes all items from cart."""
        admin_user = users["hospital_admin_user"]
        product, product_plan = product_with_plan

        # Add multiple items
        cart_item1, _ = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=product_plan.id,
            db=db,
            user_id=admin_user.id,
            billing_cycle='monthly'
        )

        # Create second product for variety
        product2 = Product(
            id=uuid4(),
            sku="TEST002",
            name="Test Product 2",
            is_active=True
        )
        db.add(product2)
        await db.flush()
        await db.refresh(product2)

        plan2 = ProductPlan(
            id=uuid4(),
            product_id=product2.id,
            name="Test Plan 2",
            price_monthly=Decimal('50.00'),
            price_yearly=Decimal('500.00'),
            is_active=True,
            tier_level=1
        )
        db.add(plan2)
        await db.flush()
        await db.refresh(plan2)

        cart_item2, _ = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product2.id,
            plan_id=plan2.id,
            db=db,
            user_id=admin_user.id,
            billing_cycle='monthly'
        )

        cart = await db.get(Cart, cart_item2.cart_id)
        assert len(cart.items) >= 2

        await cart_service.clear_cart(cart.id, db)

        cart_cleared = await db.get(Cart, cart.id)
        assert len(cart_cleared.items) == 0

    @pytest.mark.asyncio
    async def test_validate_cart_for_checkout_success(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], license_for_product: License,
        cart_service: CartService
    ):
        """Test validate_cart_for_checkout succeeds with valid items."""
        admin_user = users["hospital_admin_user"]
        product, product_plan = product_with_plan

        cart_item, _ = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=product_plan.id,
            db=db,
            user_id=admin_user.id,
            billing_cycle='monthly',
            quantity=1
        )

        validated = await cart_service.validate_cart_for_checkout(
            cart_id=cart_item.cart_id,
            db=db
        )

        assert len(validated) == 1
        assert validated[0]['product']['id'] == product.id
        assert validated[0]['plan']['id'] == product_plan.id
        assert validated[0]['quantity'] == 1

    @pytest.mark.asyncio
    async def test_validate_cart_for_checkout_raises_for_empty_cart(
        self, db: AsyncSession, users: dict, test_hospital: Hospital, cart_service: CartService
    ):
        """Test validate_cart_for_checkout raises ConflictException for empty cart."""
        admin_user = users["hospital_admin_user"]

        cart = await cart_service.get_user_cart(
            hospital_id=test_hospital.id,
            user_id=admin_user.id,
            db=db
        )

        with pytest.raises(ConflictException) as exc_info:
            await cart_service.validate_cart_for_checkout(cart.id, db)
        assert "empty" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_cleanup_abandoned_carts_deletes_old_carts(
        self, db: AsyncSession, users: dict, test_hospital: Hospital, cart_service: CartService
    ):
        """Test cleanup_abandoned_carts deletes carts older than threshold."""
        admin_user = users["hospital_admin_user"]

        # Create a cart
        cart = await cart_service.get_user_cart(
            hospital_id=test_hospital.id,
            user_id=admin_user.id,
            db=db
        )

        # Manually set updated_at to old date
        old_date = datetime.now(timezone.utc) - timedelta(days=60)
        cart.updated_at = old_date
        await db.flush()
        await db.refresh(cart)

        # Run cleanup
        deleted_count = await cart_service.cleanup_abandoned_carts(
            hospital_id=test_hospital.id,
            db=db,
            older_than_days=30
        )

        assert deleted_count >= 1

        # Verify cart is deleted
        deleted_cart = await db.get(Cart, cart.id)
        assert deleted_cart is None

    @pytest.mark.asyncio
    async def test_cleanup_abandoned_carts_keeps_recent_carts(
        self, db: AsyncSession, users: dict, test_hospital: Hospital, cart_service: CartService
    ):
        """Test cleanup_abandoned_carts keeps recent carts."""
        admin_user = users["hospital_admin_user"]

        # Create a cart (should have recent updated_at)
        cart = await cart_service.get_user_cart(
            hospital_id=test_hospital.id,
            user_id=admin_user.id,
            db=db
        )

        # Run cleanup with 30 day threshold
        deleted_count = await cart_service.cleanup_abandoned_carts(
            hospital_id=test_hospital.id,
            db=db,
            older_than_days=30
        )

        # Should not delete this recently created cart
        still_exists = await db.get(Cart, cart.id)
        assert still_exists is not None
        assert deleted_count == 0

    @pytest.mark.asyncio
    async def test_sync_cart_across_devices(
        self, db: AsyncSession, users: dict, test_hospital: Hospital,
        product_with_plan: tuple[Product, ProductPlan], license_for_product: License,
        cart_service: CartService
    ):
        """Test sync_cart_across_devices returns fresh cart."""
        admin_user = users["hospital_admin_user"]
        product, product_plan = product_with_plan

        cart_item, cart = await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=product_plan.id,
            db=db,
            user_id=admin_user.id,
            billing_cycle='monthly',
            quantity=3
        )

        synced_cart = await cart_service.sync_cart_across_devices(cart.id, db)

        assert synced_cart.id == cart.id
        assert len(synced_cart.items) == 1
        assert synced_cart.items[0].quantity == 3

    @pytest.mark.asyncio
    async def test_get_cart_last_updated(
        self, db: AsyncSession, users: dict, test_hospital: Hospital, cart_service: CartService
    ):
        """Test get_cart_last_updated returns cart.updated_at."""
        admin_user = users["hospital_admin_user"]

        cart = await cart_service.get_user_cart(
            hospital_id=test_hospital.id,
            user_id=admin_user.id,
            db=db
        )

        last_updated = await cart_service.get_cart_last_updated(cart.id, db)

        assert last_updated == cart.updated_at
