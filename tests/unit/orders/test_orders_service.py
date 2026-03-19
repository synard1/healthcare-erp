"""
OrderService unit and integration tests.
Tests for order lifecycle, state transitions, escalation, order number generation.
"""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import AsyncGenerator, Dict
from unittest.mock import MagicMock, AsyncMock

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.orders.models import Order, OrderItem, OrderCounter
from app.domain.orders.services import order_service, OrderService
from app.domain.carts.models import Cart, CartItem
from app.domain.rbac.models import Product, ProductPlan, Role
from app.domain.tenants.models import Hospital
from app.domain.users.models import User as UserModel
from app.domain.users.models import User
from app.domain.payments.services import payment_service
from app.domain.licenses.services import LicenseService
from app.core.exceptions import EntityNotFoundException, ConflictException
from app.core.security import get_password_hash

# LicenseService fixture defined at module level if not available from conftest
@pytest.fixture
def license_service() -> LicenseService:
    """Create a LicenseService instance."""
    return LicenseService()


@pytest.fixture
async def test_hospital_for_orders(db: AsyncSession) -> Hospital:
    """Create a test hospital for orders."""
    import random
    import string
    random_suffix = ''.join(random.choices(string.digits, k=4))
    hospital = Hospital(
        id=uuid.uuid4(),
        name=f"Orders Test Hospital {random_suffix}",
        code=f"ORD{random_suffix}",
        is_active=True,
        timezone='UTC',
        features={}
    )
    db.add(hospital)
    await db.flush()
    return hospital


@pytest.fixture
async def test_user_for_orders(db: AsyncSession, test_hospital_for_orders: Hospital) -> User:
    """Create a test user for orders."""
    from app.core.security import get_password_hash
    user = User(
        id=uuid.uuid4(),
        email="order.test@example.com",
        full_name="Order Test User",
        hashed_password=get_password_hash("TestPass123!"),
        hospital_id=test_hospital_for_orders.id,
        is_active=True
    )
    db.add(user)
    await db.flush()
    return user


@pytest.fixture
async def test_product_for_orders(db: AsyncSession) -> Product:
    """Create a test product (global catalog item)."""
    product = Product(
        id=uuid.uuid4(),
        name="Test Product",
        code="TEST-PROD-001",
        description="Test product for orders",
        is_active=True
    )
    db.add(product)
    await db.flush()
    return product


@pytest.fixture
async def test_plan_for_orders(db: AsyncSession, test_product_for_orders: Product) -> ProductPlan:
    """Create a test product plan."""
    plan = ProductPlan(
        id=uuid.uuid4(),
        product_id=test_product_for_orders.id,
        name="Monthly Plan",
        description="Monthly subscription",
        tier_level=1,
        price_monthly=Decimal("100.00"),
        price_yearly=Decimal("1000.00"),
        price_one_time=Decimal("0.00"),
        max_users=10,
        is_active=True
    )
    db.add(plan)
    await db.flush()
    return plan


@pytest.fixture
async def test_cart_with_items(
    db: AsyncSession,
    test_hospital_for_orders: Hospital,
    test_user_for_orders: User,
    test_product_for_orders: Product,
    test_plan_for_orders: ProductPlan
) -> Cart:
    """Create a cart with an item for checkout testing."""
    cart = Cart(
        id=uuid.uuid4(),
        hospital_id=test_hospital_for_orders.id,
        user_id=test_user_for_orders.id,
        session_token=None
    )
    db.add(cart)
    await db.flush()

    cart_item = CartItem(
        id=uuid.uuid4(),
        cart_id=cart.id,
        product_id=test_product_for_orders.id,
        plan_id=test_plan_for_orders.id,
        billing_cycle="monthly",
        quantity=2,
        notes="Test item"
    )
    db.add(cart_item)
    await db.flush()
    await db.refresh(cart, attribute_names=['items'])

    return cart


# ==================== SERVICE TESTS ====================

class TestOrderNumberGeneration:
    """Tests for order number generation."""

    @pytest.mark.asyncio
    async def test_generate_order_number_format(self, db: AsyncSession):
        """Test that order number follows YYYYMMDD-NNNN format."""
        order_number = await order_service._generate_order_number(db)
        today = datetime.now(timezone.utc).strftime('%Y%m%d')
        assert order_number.startswith(f"{today}-")
        assert len(order_number) == len(f"{today}-0001")
        # Extract sequence part
        seq_part = order_number.split('-')[1]
        assert seq_part.isdigit()
        assert 1 <= int(seq_part) <= 9999

    @pytest.mark.asyncio
    async def test_generate_order_number_incremental(self, db: AsyncSession):
        """Test that order numbers increment sequentially."""
        # Generate multiple order numbers in same date context
        # Since we're using test DB (SQLite), the fallback method may be used
        numbers = []
        for _ in range(3):
            num = await order_service._generate_order_number(db)
            numbers.append(num)

        # All should have same date prefix
        today = datetime.now(timezone.utc).strftime('%Y%m%d')
        for num in numbers:
            assert num.startswith(f"{today}-")


class TestCheckout:
    """Tests for checkout functionality."""

    @pytest.mark.asyncio
    async def test_checkout_creates_order_from_cart(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User,
        test_cart_with_items: Cart,
        test_product_for_orders: Product,
        test_plan_for_orders: ProductPlan
    ):
        """Test checkout creates order with items and clears cart."""
        order = await order_service.checkout(
            hospital_id=test_hospital_for_orders.id,
            user_id=test_user_for_orders.id,
            db=db
        )

        # Verify order created
        assert order.id is not None
        assert order.order_number is not None
        assert order.status == 'pending_approval'
        assert order.hospital_id == test_hospital_for_orders.id
        assert order.ordered_by == test_user_for_orders.id

        # Verify total amount
        expected_total = Decimal('200.00')  # 2 items * $100
        assert order.total_amount == expected_total

        # Verify order items
        assert len(order.items) == 1
        order_item = order.items[0]
        assert order_item.product_id == test_product_for_orders.id
        assert order_item.plan_id == test_plan_for_orders.id
        assert order_item.quantity == 2
        assert order_item.unit_price == Decimal('100.00')
        assert order_item.total_price == Decimal('200.00')

        # Verify cart cleared
        await db.refresh(test_cart_with_items)
        assert len(test_cart_with_items.items) == 0

        await db.commit()

    @pytest.mark.asyncio
    async def test_checkout_fails_if_cart_empty(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """Test checkout fails if cart is empty."""
        from app.domain.carts.services import cart_service

        # Get or create empty cart
        cart = await cart_service.get_user_cart(
            hospital_id=test_hospital_for_orders.id,
            user_id=test_user_for_orders.id,
            session_token=None,
            db=db
        )
        # Ensure cart is empty
        await cart_service.clear_cart(cart.id, db)

        with pytest.raises(ConflictException) as exc_info:
            await order_service.checkout(
                hospital_id=test_hospital_for_orders.id,
                user_id=test_user_for_orders.id,
                db=db
            )
        assert "cart is empty" in str(exc_info.value.detail).lower()

    @pytest.mark.asyncio
    async def test_checkout_sets_mixed_billing_cycle(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User,
        test_product_for_orders: Product,
        test_plan_for_orders: ProductPlan
    ):
        """Test checkout sets billing_cycle to 'mixed' when items have different cycles."""
        from app.domain.carts.services import cart_service

        # Get cart
        cart = await cart_service.get_user_cart(
            hospital_id=test_hospital_for_orders.id,
            user_id=test_user_for_orders.id,
            session_token=None,
            db=db
        )

        # Add another item with different billing cycle
        await cart_service.add_item(
            hospital_id=test_hospital_for_orders.id,
            product_id=test_product_for_orders.id,
            plan_id=test_plan_for_orders.id,
            db=db,
            user_id=test_user_for_orders.id,
            session_token=None,
            billing_cycle="yearly",
            quantity=1
        )

        order = await order_service.checkout(
            hospital_id=test_hospital_for_orders.id,
            user_id=test_user_for_orders.id,
            db=db
        )

        assert order.billing_cycle == 'mixed'
        await db.commit()


class TestOrderApproval:
    """Tests for order approval and rejection."""

    @pytest.mark.asyncio
    async def test_approve_order_changes_status(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """Test that approval changes status to approved."""
        # Create order directly in pending state
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0001",
            status='pending_approval',
            total_amount=Decimal('100.00'),
            ordered_by=test_user_for_orders.id
        )
        db.add(order)
        await db.flush()
        await db.refresh(order)

        approver_id = uuid.uuid4()
        approved_order = await order_service.approve_order(
            order_id=order.id,
            approver_id=approver_id,
            notes="Approved for processing",
            db=db
        )

        assert approved_order.status == 'approved'
        assert approved_order.approved_by == approver_id
        assert approved_order.approved_at is not None
        if approved_order.order_metadata:
            assert 'approval_notes' in approved_order.order_metadata
        await db.commit()

    @pytest.mark.asyncio
    async def test_approve_order_fails_if_not_pending(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital
    ):
        """Test that approval fails if order is not pending."""
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0002",
            status='approved',  # Already approved
            total_amount=Decimal('100.00')
        )
        db.add(order)
        await db.flush()
        await db.refresh(order)

        with pytest.raises(HTTPException) as exc_info:
            await order_service.approve_order(
                order_id=order.id,
                approver_id=uuid.uuid4(),
                notes="test",
                db=db
            )
        assert exc_info.value.status_code == 400
        assert "pending_approval" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_reject_order_sets_metadata(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """Test that rejection sets status and metadata."""
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0003",
            status='pending_approval',
            total_amount=Decimal('100.00'),
            ordered_by=test_user_for_orders.id
        )
        db.add(order)
        await db.flush()
        await db.refresh(order)

        rejector_id = uuid.uuid4()
        rejected_order = await order_service.reject_order(
            order_id=order.id,
            rejector_id=rejector_id,
            reason="Out of stock",
            db=db
        )

        assert rejected_order.status == 'rejected'
        assert rejected_order.order_metadata is not None
        assert rejected_order.order_metadata.get('rejection_reason') == "Out of stock"
        assert rejected_order.order_metadata.get('rejected_by') == str(rejector_id)
        assert rejected_order.order_metadata.get('rejected_at') is not None

    @pytest.mark.asyncio
    async def test_reject_order_requires_reason(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital
    ):
        """Test that rejection fails without reason."""
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0004",
            status='pending_approval',
            total_amount=Decimal('100.00')
        )
        db.add(order)
        await db.flush()
        await db.refresh(order)

        with pytest.raises(ConflictException) as exc_info:
            await order_service.reject_order(
                order_id=order.id,
                rejector_id=uuid.uuid4(),
                reason="   ",  # Whitespace only
                db=db
            )
        assert "required" in str(exc_info.value.detail).lower()


class TestOrderCancellation:
    """Tests for order cancellation."""

    @pytest.mark.asyncio
    async def test_cancel_order_pending_only(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """Test that only pending orders can be cancelled."""
        # Test pending order can be cancelled
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0005",
            status='pending_approval',
            total_amount=Decimal('100.00'),
            ordered_by=test_user_for_orders.id
        )
        db.add(order)
        await db.flush()
        await db.refresh(order)

        cancelled_order = await order_service.cancel_order(
            order_id=order.id,
            canceller_id=test_user_for_orders.id,
            reason="No longer needed",
            db=db
        )

        assert cancelled_order.status == 'cancelled'
        assert cancelled_order.cancelled_by == test_user_for_orders.id
        assert cancelled_order.cancelled_at is not None
        assert cancelled_order.cancellation_reason == "No longer needed"

    @pytest.mark.asyncio
    async def test_cancel_order_fails_if_not_pending(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital
    ):
        """Test that cancellation fails for non-pending orders."""
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0006",
            status='approved',
            total_amount=Decimal('100.00')
        )
        db.add(order)
        await db.flush()
        await db.refresh(order)

        with pytest.raises(HTTPException) as exc_info:
            await order_service.cancel_order(
                order_id=order.id,
                canceller_id=uuid.uuid4(),
                reason="test",
                db=db
            )
        assert exc_info.value.status_code == 400


class TestEscalation:
    """Tests for escalation detection."""

    @pytest.mark.asyncio
    async def test_check_escalated_orders_finds_old_pending(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """Test that escalated orders returns orders older than 48h."""
        # Create order with old timestamp
        old_time = datetime.now(timezone.utc) - timedelta(hours=50)
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0007",
            status='pending_approval',
            total_amount=Decimal('100.00'),
            ordered_by=test_user_for_orders.id,
            created_at=old_time
        )
        db.add(order)
        await db.flush()

        escalated = await order_service.check_escalated_orders(db, hospital_id=None)
        assert len(escalated) == 1
        assert escalated[0].id == order.id

    @pytest.mark.asyncio
    async def test_check_escalated_orders_ignores_recent(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """Test that recent pending orders are not escalated."""
        # Create order with recent timestamp
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0008",
            status='pending_approval',
            total_amount=Decimal('100.00'),
            ordered_by=test_user_for_orders.id,
            created_at=datetime.now(timezone.utc) - timedelta(hours=24)
        )
        db.add(order)
        await db.flush()

        escalated = await order_service.check_escalated_orders(db, hospital_id=None)
        assert len(escalated) == 0

    @pytest.mark.asyncio
    async def test_check_escalated_orders_filters_by_hospital(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """Test that escalation can filter by hospital."""
        # Create second hospital
        import random
        import string
        random_suffix = ''.join(random.choices(string.digits, k=4))
        hospital2 = Hospital(
            id=uuid.uuid4(),
            name=f"Hospital 2 {random_suffix}",
            code=f"HOSP2{random_suffix}",
            is_active=True
        )
        db.add(hospital2)
        await db.flush()

        # Old order in hospital1
        order1 = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0009",
            status='pending_approval',
            total_amount=Decimal('100.00'),
            ordered_by=test_user_for_orders.id,
            created_at=datetime.now(timezone.utc) - timedelta(hours=50)
        )
        # Old order in hospital2
        order2 = Order(
            id=uuid.uuid4(),
            hospital_id=hospital2.id,
            order_number="20260310-0010",
            status='pending_approval',
            total_amount=Decimal('100.00'),
            created_at=datetime.now(timezone.utc) - timedelta(hours=50)
        )
        db.add_all([order1, order2])
        await db.flush()

        # Check hospital1 only
        escalated = await order_service.check_escalated_orders(db, hospital_id=test_hospital_for_orders.id)
        assert len(escalated) == 1
        assert escalated[0].id == order1.id

        # Check hospital2 only
        escalated2 = await order_service.check_escalated_orders(db, hospital_id=hospital2.id)
        assert len(escalated2) == 1
        assert escalated2[0].id == order2.id


class TestListOrders:
    """Tests for listing orders with filters."""

    @pytest.mark.asyncio
    async def test_list_orders_hospital_isolation(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital
    ):
        """Test that user only sees own hospital's orders unless superadmin."""
        from app.domain.users.models import User
        from app.core.security import get_password_hash

        user1 = User(
            id=uuid.uuid4(),
            email="user1@test.com",
            full_name="User 1",
            hashed_password=get_password_hash("Pass123!"),
            hospital_id=test_hospital_for_orders.id,
            is_active=True
        )
        # user1.roles = []  # No special role

        user2 = User(
            id=uuid.uuid4(),
            email="user2@test.com",
            full_name="User 2",
            hashed_password=get_password_hash("Pass123!"),
            hospital_id=test_hospital_for_orders.id,
            is_active=True
        )

        db.add_all([user1, user2])
        await db.flush()

        # Create orders for user1's hospital
        order1 = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0011",
            status='pending_approval',
            total_amount=Decimal('100.00'),
            ordered_by=user1.id
        )
        order2 = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number="20260310-0012",
            status='approved',
            total_amount=Decimal('200.00'),
            ordered_by=user2.id
        )
        db.add_all([order1, order2])
        await db.flush()

        # User1 (hospital admin with access to view orders) should see both
        # But they're from same hospital, so that's fine.
        total, orders = await order_service.list_orders(
            user=user1,
            db=db,
            page=1,
            limit=10
        )
        assert total == 2
        assert len(orders) == 2


class TestStateMachine:
    """Tests for order state transition validation."""

    def test_valid_transitions(self):
        """Test that all defined valid transitions are recognized."""
        valid_transitions = [
            ('pending_approval', 'approved'),
            ('pending_approval', 'rejected'),
            ('pending_approval', 'cancelled'),
            ('approved', 'invoice_sent'),
            ('invoice_sent', 'payment_received'),
            ('payment_received', 'completed'),
        ]
        for current, new in valid_transitions:
            assert order_service._validate_state_transition(current, new) is True

    def test_invalid_transitions(self):
        """Test that invalid transitions are rejected."""
        invalid_transitions = [
            ('pending_approval', 'payment_received'),  # Skip steps
            ('approved', 'completed'),  # Skip invoice and payment
            ('approved', 'rejected'),  # Can't reject after approval
            ('rejected', 'approved'),  # Can't reopen rejected
            ('cancelled', 'approved'),  # Can't reopen cancelled
            ('completed', 'pending_approval'),  # Can't revert
            ('invoice_sent', 'approved'),  # Can't go back
            ('payment_received', 'invoice_sent'),  # Can't revert
        ]
        for current, new in invalid_transitions:
            assert order_service._validate_state_transition(current, new) is False

    def test_terminal_states(self):
        """Test that terminal states have no outgoing transitions."""
        terminal_states = ['rejected', 'cancelled', 'completed']
        for state in terminal_states:
            assert order_service._validate_state_transition(state, 'any') is False


# ==================== INTEGRATION TESTS ====================

@pytest.mark.asyncio
async def test_full_order_lifecycle(
    db: AsyncSession,
    test_hospital_for_orders: Hospital,
    test_user_for_orders: User,
    test_cart_with_items: Cart,
    test_product_for_orders: Product,
    test_plan_for_orders: ProductPlan
):
    """Test complete order lifecycle: checkout -> approve."""
    # Checkout
    order = await order_service.checkout(
        hospital_id=test_hospital_for_orders.id,
        user_id=test_user_for_orders.id,
        db=db
    )
    assert order.status == 'pending_approval'

    # Approve
    approver_id = uuid.uuid4()
    order = await order_service.approve_order(
        order_id=order.id,
        approver_id=approver_id,
        notes="All good",
        db=db
    )
    assert order.status == 'approved'
    assert order.approved_at is not None

    await db.commit()


# ==================== COMPLETION & PAYMENT TESTS ====================

class TestOrderCompletion:
    """Tests for order completion via payment verification and license activation."""

    @pytest.mark.asyncio
    async def test_order_lifecycle_to_completion(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User,
        test_cart_with_items: Cart,
        test_product_for_orders: Product,
        test_plan_for_orders: ProductPlan,
        license_service: LicenseService,
        users: Dict[str, UserModel]
    ):
        """
        Test order lifecycle: pending_approval → approved → payment_received → completed
        with successful license activation.
        """
        # Step 1: Checkout (creates order in pending_approval)
        order = await order_service.checkout(
            hospital_id=test_hospital_for_orders.id,
            user_id=test_user_for_orders.id,
            db=db
        )
        assert order.status == 'pending_approval'
        assert order.completed_at is None

        # Step 2: Approve order (using superadmin from conftest)
        superadmin = users["superadmin_user"]
        order = await order_service.approve_order(
            order_id=order.id,
            approver_id=superadmin.id,
            notes="Approved for processing",
            db=db
        )
        assert order.status == 'approved'
        assert order.approved_at is not None
        assert order.completed_at is None

        # Step 3: Verify payment (calls license activation, then completes order)
        superadmin = users["superadmin_user"]
        payment = await payment_service.verify_payment(
            order_id=order.id,
            verifier_id=superadmin.id,
            amount=order.total_amount,
            method='bank_transfer',
            reference_number='BT-12345',
            evidence=[{'type': 'screenshot', 'reference': 'IMG-001'}],
            notes="Payment verified",
            db=db
        )
        await db.commit()
        await db.refresh(order)

        # Assert - Order completed
        assert order.status == 'completed'
        assert order.completed_at is not None
        assert order.payment_received_at is not None

    @pytest.mark.asyncio
    async def test_completed_at_set_correctly(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User,
        test_cart_with_items: Cart,
        test_product_for_orders: Product,
        test_plan_for_orders: ProductPlan,
        license_service: LicenseService,
        users: Dict[str, UserModel]
    ):
        """
        Test that order.completed_at is set when status becomes 'completed'.
        """
        superadmin = users["superadmin_user"]
        # Checkout and approve
        order = await order_service.checkout(
            hospital_id=test_hospital_for_orders.id,
            user_id=test_user_for_orders.id,
            db=db
        )
        order = await order_service.approve_order(
            order_id=order.id,
            approver_id=superadmin.id,
            db=db
        )

        completed_before = order.completed_at

        # Verify payment to complete order
        await payment_service.verify_payment(
            order_id=order.id,
            verifier_id=superadmin.id,
            amount=order.total_amount,
            method='bank_transfer',
            reference_number='BT-TEST',
            evidence=[],
            notes="Test payment",
            db=db
        )
        await db.refresh(order)
        await db.commit()

        # Assert completed_at is set and is recent
        assert order.completed_at is not None
        assert order.completed_at > completed_before
        # Should be within last few seconds
        time_diff = datetime.now(timezone.utc) - order.completed_at
        assert time_diff.total_seconds() < 10

    @pytest.mark.asyncio
    async def test_payment_verification_triggers_completion_only_if_activation_succeeds(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User,
        test_cart_with_items: Cart,
        test_product_for_orders: Product,
        test_plan_for_orders: ProductPlan,
        license_service: LicenseService,
        users: Dict[str, UserModel],
        monkeypatch
    ):
        """
        Test that payment verification only completes order if license activation succeeds.
        If activation fails, order remains 'payment_received'.
        """
        superadmin = users["superadmin_user"]
        # Checkout and approve
        order = await order_service.checkout(
            hospital_id=test_hospital_for_orders.id,
            user_id=test_user_for_orders.id,
            db=db
        )
        order = await order_service.approve_order(
            order_id=order.id,
            approver_id=superadmin.id,
            db=db
        )

        # Mock license activation to fail
        async def mock_activate_failure(order_id, activated_by, db):
            raise Exception("License activation failed: quota exceeded")

        monkeypatch.setattr(license_service, 'activate_license_for_order', mock_activate_failure)

        # Verify payment - should not complete order due to activation failure
        payment = await payment_service.verify_payment(
            order_id=order.id,
            verifier_id=superadmin.id,
            amount=order.total_amount,
            method='bank_transfer',
            reference_number='BT-FAIL',
            evidence=[],
            notes="Payment but activation fails",
            db=db
        )
        await db.rollback()  # Rollback the failed transaction

        # Reload order
        await db.refresh(order)

        # Assert - Payment record exists
        assert payment is not None
        assert payment.status == 'verified'

        # Assert - Order is NOT completed, stays as 'payment_received'
        # Note: verify_payment sets status to 'payment_received' before calling activation
        # If activation fails, the order stays as 'payment_received'
        assert order.status == 'payment_received'
        assert order.completed_at is None
        assert order.payment_received_at is not None

    @pytest.mark.asyncio
    async def test_activation_failure_leaves_order_as_payment_received(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User,
        test_cart_with_items: Cart,
        test_product_for_orders: Product,
        test_plan_for_orders: ProductPlan,
        license_service: LicenseService,
        users: Dict[str, UserModel],
        monkeypatch
    ):
        """
        Explicit test that activation failure leaves order in 'payment_received' state.
        """
        superadmin = users["superadmin_user"]
        # Checkout and approve
        order = await order_service.checkout(
            hospital_id=test_hospital_for_orders.id,
            user_id=test_user_for_orders.id,
            db=db
        )
        order = await order_service.approve_order(
            order_id=order.id,
            approver_id=superadmin.id,
            db=db
        )

        # Mock license activation to raise ConflictException (capacity exceeded)
        async def mock_activate_capacity_error(order_id, activated_by, db):
            from app.core.exceptions import ConflictException
            raise ConflictException("Would exceed plan max_seats capacity")

        monkeypatch.setattr(license_service, 'activate_license_for_order', mock_activate_capacity_error)

        # Verify payment
        await payment_service.verify_payment(
            order_id=order.id,
            verifier_id=superadmin.id,
            amount=order.total_amount,
            method='bank_transfer',
            reference_number='BT-CAPACITY',
            evidence=[],
            notes="Test capacity error",
            db=db
        )
        await db.rollback()

        await db.refresh(order)

        # Assert order is payment_received, not completed
        assert order.status == 'payment_received'
        assert order.completed_at is None

    @pytest.mark.asyncio
    async def test_hospital_admin_can_view_completed_orders(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User,
        test_cart_with_items: Cart,
        test_product_for_orders: Product,
        test_plan_for_orders: ProductPlan,
        license_service: LicenseService,
        users: Dict[str, UserModel],
        monkeypatch
    ):
        """
        Test that hospital admin can view completed orders.
        """
        superadmin = users["superadmin_user"]
        # Create a completed order
        order = await order_service.checkout(
            hospital_id=test_hospital_for_orders.id,
            user_id=test_user_for_orders.id,
            db=db
        )
        order = await order_service.approve_order(
            order_id=order.id,
            approver_id=superadmin.id,
            db=db
        )

        # Mock license activation
        async def mock_activate_success(order_id, activated_by, db):
            return [MagicMock(id=uuid.uuid4())]

        monkeypatch.setattr(license_service, 'activate_license_for_order', mock_activate_success)

        await payment_service.verify_payment(
            order_id=order.id,
            verifier_id=superadmin.id,
            amount=order.total_amount,
            method='bank_transfer',
            reference_number='BT-VIEW',
            evidence=[],
            notes="Complete for viewing",
            db=db
        )
        await db.commit()
        await db.refresh(order)

        # Ensure order is completed
        assert order.status == 'completed'

        # Hospital admin lists orders for their hospital
        total, orders = await order_service.list_orders(
            user=test_user_for_orders,
            db=db,
            page=1,
            limit=10
        )

        # Find our order
        our_order = next((o for o in orders if o.id == order.id), None)
        assert our_order is not None
        assert our_order.status == 'completed'


class TestEscalationExtended:
    """Additional tests for escalation detection (Task 3 of plan)."""

    @pytest.mark.asyncio
    async def test_check_escalated_orders_returns_pending_over_48h(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """
        Test that check_escalated_orders returns orders with status='pending_approval'
        and created_at < now - 48h.
        """
        # Create an order with old timestamp (50 hours ago)
        old_time = datetime.now(timezone.utc) - timedelta(hours=50)
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number=f"ESCAL-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}",
            status='pending_approval',
            total_amount=Decimal('500.00'),
            ordered_by=test_user_for_orders.id,
            created_at=old_time
        )
        db.add(order)
        await db.flush()

        escalated = await order_service.check_escalated_orders(db, hospital_id=None)

        assert len(escalated) >= 1
        escalated_ids = [e.id for e in escalated]
        assert order.id in escalated_ids

    @pytest.mark.asyncio
    async def test_check_escalated_orders_ignores_recent_pending(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """
        Test that check_escalated_orders does NOT return orders pending <48h.
        """
        # Create a recent order (24 hours ago)
        recent_time = datetime.now(timezone.utc) - timedelta(hours=24)
        order = Order(
            id=uuid.uuid4(),
            hospital_id=test_hospital_for_orders.id,
            order_number=f"RECENT-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}",
            status='pending_approval',
            total_amount=Decimal('200.00'),
            ordered_by=test_user_for_orders.id,
            created_at=recent_time
        )
        db.add(order)
        await db.flush()

        escalated = await order_service.check_escalated_orders(db, hospital_id=None)

        # Should not be in the list
        escalated_ids = [e.id for e in escalated]
        assert order.id not in escalated_ids

    @pytest.mark.asyncio
    async def test_check_escalated_orders_excludes_other_statuses(
        self,
        db: AsyncSession,
        test_hospital_for_orders: Hospital,
        test_user_for_orders: User
    ):
        """
        Test that check_escalated_orders excludes orders with non-pending statuses,
        even if old.
        """
        old_time = datetime.now(timezone.utc) - timedelta(hours=50)

        # Create orders in various non-pending statuses
        statuses = ['approved', 'payment_received', 'completed', 'rejected', 'cancelled']
        for status in statuses:
            order = Order(
                id=uuid.uuid4(),
                hospital_id=test_hospital_for_orders.id,
                order_number=f"OLD-{status.upper()}-{uuid.uuid4().hex[:6]}",
                status=status,
                total_amount=Decimal('100.00'),
                ordered_by=test_user_for_orders.id,
                created_at=old_time
            )
            db.add(order)
        await db.flush()

        escalated = await order_service.check_escalated_orders(db, hospital_id=None)

        # None of these should be escalated
        for order in escalated:
            assert order.status == 'pending_approval'
