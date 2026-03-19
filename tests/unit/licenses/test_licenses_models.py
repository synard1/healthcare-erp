# This file contains comprehensive tests for the License and SeatAssignment models.
# The tests cover:
# - Model column definitions and defaults
# - Unique constraint (hospital_id, product_id)
# - CHECK constraint (seat_usage_count <= seat_capacity)
# - Seat assignment unique constraint (license_id, user_id)
# - Cascade delete behavior
# - Relationships (hospital, product, plan, user)

import pytest
import uuid
import random
import string
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from datetime import date, datetime, timezone

from app.domain.licenses.models import License, SeatAssignment
from app.domain.tenants.models import Hospital
from app.domain.rbac.models import Product, ProductPlan
from app.domain.users.models import User


def generate_random_suffix(length=4):
    """Generate random suffix for unique test data."""
    return ''.join(random.choices(string.digits, k=length))


@pytest.fixture
async def test_hospital_with_license_data(db: AsyncSession) -> Hospital:
    """Create a test hospital for licensing tests."""
    suffix = generate_random_suffix()
    hospital = Hospital(
        id=uuid.uuid4(),
        name=f"License Test Hospital {suffix}",
        code=f"LIC{suffix}",
        is_active=True,
        features={}
    )
    db.add(hospital)
    await db.flush()
    return hospital


@pytest.fixture
async def test_product(db: AsyncSession) -> Product:
    """Create a test product."""
    suffix = generate_random_suffix()
    product = Product(
        id=uuid.uuid4(),
        name=f"Test Product {suffix}",
        sku=f"TEST-PROD-{suffix}",
        is_active=True,
        price_monthly=100000
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


@pytest.fixture
async def test_plan(db: AsyncSession, test_product: Product) -> ProductPlan:
    """Create a test product plan."""
    suffix = generate_random_suffix()
    plan = ProductPlan(
        id=uuid.uuid4(),
        product_id=test_product.id,
        name=f"Basic Plan {suffix}",
        tier_level=1,
        price_monthly=50000,
        max_users=10
    )
    db.add(plan)
    await db.flush()
    await db.refresh(plan)
    return plan


@pytest.fixture
async def test_user(db: AsyncSession) -> User:
    """Create a test user."""
    suffix = generate_random_suffix()
    user = User(
        id=uuid.uuid4(),
        email=f"testuser{suffix}@example.com",
        hashed_password="hashed",
        full_name=f"Test User {suffix}",
        is_active=True
    )
    db.add(user)
    await db.flush()
    return user


@pytest.fixture
async def test_license(
    db: AsyncSession,
    test_hospital_with_license_data: Hospital,
    test_product: Product,
    test_plan: ProductPlan
) -> License:
    """Create a test license."""
    license = License(
        hospital_id=test_hospital_with_license_data.id,
        product_id=test_product.id,
        plan_id=test_plan.id,
        status="active",
        seat_capacity=5
    )
    db.add(license)
    await db.flush()
    await db.refresh(license)
    return license


@pytest.fixture
async def test_seat_assignment(
    db: AsyncSession,
    test_license: License,
    test_user: User
) -> SeatAssignment:
    """Create a test seat assignment."""
    seat = SeatAssignment(
        license_id=test_license.id,
        user_id=test_user.id,
        assigned_by=test_user.id
    )
    db.add(seat)
    await db.flush()
    await db.refresh(seat)
    return seat


# ==================== TEST CLASSES ====================

class TestLicenseModel:
    """Tests for License model."""

    @pytest.mark.asyncio
    async def test_license_creation_defaults(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan):
        """Test License model creation with default values."""
        license = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id
        )
        db.add(license)
        await db.flush()
        await db.refresh(license)

        assert license.id is not None
        assert license.status == "active"
        assert license.start_date == date.today()
        assert license.seat_capacity is None
        assert license.seat_usage_count == 0
        assert license.version == 1

    @pytest.mark.asyncio
    async def test_license_unique_constraint(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan):
        """Test unique constraint (hospital_id, product_id)."""
        license1 = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id
        )
        license2 = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id
        )
        db.add(license1)
        await db.flush()
        db.add(license2)
        with pytest.raises(IntegrityError):
            await db.flush()

    @pytest.mark.asyncio
    async def test_seat_capacity_check_constraint_allows_null(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan):
        """Test that NULL seat_capacity is allowed (unlimited seats)."""
        license = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id,
            seat_capacity=None
        )
        db.add(license)
        await db.flush()  # Should succeed

    @pytest.mark.asyncio
    async def test_seat_capacity_check_constraint_valid(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan):
        """Test that seat_usage_count <= seat_capacity when seat_capacity is set."""
        license = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id,
            seat_capacity=10,
            seat_usage_count=5
        )
        db.add(license)
        await db.flush()  # Should succeed

    @pytest.mark.asyncio
    async def test_seat_capacity_check_constraint_violation(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan):
        """Test that seat_usage_count > seat_capacity violates check constraint."""
        license = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id,
            seat_capacity=5,
            seat_usage_count=10
        )
        db.add(license)
        with pytest.raises(IntegrityError):
            await db.flush()

    @pytest.mark.asyncio
    async def test_license_relationships_hospital(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan):
        """Test License -> Hospital relationship."""
        license = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id
        )
        db.add(license)
        await db.flush()
        await db.refresh(license)

        assert license.hospital is not None
        assert license.hospital.id == test_hospital_with_license_data.id

    @pytest.mark.asyncio
    async def test_license_relationships_product(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan):
        """Test License -> Product relationship."""
        license = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id
        )
        db.add(license)
        await db.flush()
        await db.refresh(license)

        assert license.product is not None
        assert license.product.id == test_product.id

    @pytest.mark.asyncio
    async def test_license_relationships_plan(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan):
        """Test License -> ProductPlan relationship."""
        license = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id
        )
        db.add(license)
        await db.flush()
        await db.refresh(license)

        assert license.plan is not None
        assert license.plan.id == test_plan.id

    @pytest.mark.asyncio
    async def test_license_relationships_assigned_by_user(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan, test_user: User):
        """Test License -> assigned_by_user relationship."""
        license = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id,
            assigned_by=test_user.id
        )
        db.add(license)
        await db.flush()
        await db.refresh(license)

        assert license.assigned_by_user is not None
        assert license.assigned_by_user.id == test_user.id

    @pytest.mark.asyncio
    async def test_license_timestamp_fields(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_product: Product, test_plan: ProductPlan):
        """Test License timestamp fields are auto-set."""
        import datetime as dt
        before_create = dt.datetime.now(dt.timezone.utc)
        license = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=test_product.id,
            plan_id=test_plan.id
        )
        db.add(license)
        await db.flush()
        await db.refresh(license)

        # Remove timezone from license timestamps for comparison if they're naive
        lic_created = license.created_at
        lic_updated = license.updated_at
        if lic_created.tzinfo is None:
            lic_created = lic_created.replace(tzinfo=dt.timezone.utc)
        if lic_updated.tzinfo is None:
            lic_updated = lic_updated.replace(tzinfo=dt.timezone.utc)

        assert lic_created >= before_create
        assert lic_updated >= before_create


class TestSeatAssignmentModel:
    """Tests for SeatAssignment model."""

    @pytest.mark.asyncio
    async def test_seat_assignment_creation(self, db: AsyncSession, test_license: License, test_user: User):
        """Test SeatAssignment model creation."""
        seat = SeatAssignment(
            license_id=test_license.id,
            user_id=test_user.id,
            assigned_by=test_user.id
        )
        db.add(seat)
        await db.flush()
        await db.refresh(seat)

        assert seat.id is not None
        assert seat.license_id == test_license.id
        assert seat.user_id == test_user.id
        assert seat.assigned_by == test_user.id
        assert seat.revoked_at is None
        assert seat.is_active is True
        assert seat.version == 1

    @pytest.mark.asyncio
    async def test_seat_assignment_unique_constraint(self, db: AsyncSession, test_license: License, test_user: User):
        """Test unique constraint (license_id, user_id)."""
        seat1 = SeatAssignment(
            license_id=test_license.id,
            user_id=test_user.id,
            assigned_by=test_user.id
        )
        db.add(seat1)
        await db.flush()

        seat2 = SeatAssignment(
            license_id=test_license.id,
            user_id=test_user.id,
            assigned_by=test_user.id
        )
        db.add(seat2)
        with pytest.raises(IntegrityError):
            await db.flush()

    @pytest.mark.asyncio
    async def test_seat_assignment_cascade_delete(self, db: AsyncSession, test_license: License, test_user: User):
        """Test that seat assignments cascade delete when license is deleted."""
        seat = SeatAssignment(
            license_id=test_license.id,
            user_id=test_user.id,
            assigned_by=test_user.id
        )
        db.add(seat)
        await db.flush()
        seat_id = seat.id

        await db.delete(test_license)
        await db.flush()

        result = await db.execute(select(SeatAssignment).where(SeatAssignment.id == seat_id))
        assert result.scalar_one_or_none() is None

    @pytest.mark.asyncio
    async def test_seat_assignment_relationships_license(self, db: AsyncSession, test_license: License, test_user: User):
        """Test SeatAssignment -> License relationship."""
        seat = SeatAssignment(
            license_id=test_license.id,
            user_id=test_user.id,
            assigned_by=test_user.id
        )
        db.add(seat)
        await db.flush()
        await db.refresh(seat)

        assert seat.license is not None
        assert seat.license.id == test_license.id

    @pytest.mark.asyncio
    async def test_seat_assignment_relationships_user(self, db: AsyncSession, test_license: License, test_user: User):
        """Test SeatAssignment -> User relationship."""
        seat = SeatAssignment(
            license_id=test_license.id,
            user_id=test_user.id,
            assigned_by=test_user.id
        )
        db.add(seat)
        await db.flush()
        await db.refresh(seat)

        assert seat.user is not None
        assert seat.user.id == test_user.id

    @pytest.mark.asyncio
    async def test_seat_assignment_revoke(self, db: AsyncSession, test_license: License, test_user: User):
        """Test revoking a seat assignment."""
        import datetime
        seat = SeatAssignment(
            license_id=test_license.id,
            user_id=test_user.id,
            assigned_by=test_user.id
        )
        db.add(seat)
        await db.flush()
        await db.refresh(seat)

        assert seat.is_active is True
        assert seat.revoked_at is None

        seat.revoked_at = datetime.datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(seat)

        assert seat.revoked_at is not None
        assert seat.is_active is False

    @pytest.mark.asyncio
    async def test_seat_assignment_multiple_users_same_license(self, db: AsyncSession, test_license: License):
        """Test multiple users can be assigned to same license (within capacity)."""
        user1_id = uuid.uuid4()
        user2_id = uuid.uuid4()
        suffix1 = generate_random_suffix()
        suffix2 = generate_random_suffix()

        # Create fake users (we just need their IDs for the relationship)
        # The relationship only needs the ID to exist in the users table
        # We'll create minimal user records
        user1 = User(id=user1_id, email=f"user1_{suffix1}@test.com", hashed_password="test", full_name=f"User 1 {suffix1}", is_active=True)
        user2 = User(id=user2_id, email=f"user2_{suffix2}@test.com", hashed_password="test", full_name=f"User 2 {suffix2}", is_active=True)
        db.add_all([user1, user2])
        await db.flush()

        seat1 = SeatAssignment(
            license_id=test_license.id,
            user_id=user1_id,
            assigned_by=user1_id
        )
        seat2 = SeatAssignment(
            license_id=test_license.id,
            user_id=user2_id,
            assigned_by=user1_id
        )
        db.add_all([seat1, seat2])
        await db.flush()

        assert seat1.id is not None
        assert seat2.id is not None

    @pytest.mark.asyncio
    async def test_seat_assignment_same_user_different_licenses(self, db: AsyncSession, test_hospital_with_license_data: Hospital, test_user: User):
        """Test same user can have seats on different licenses (different products)."""
        # Create two different products
        product1 = Product(
            id=uuid.uuid4(),
            name=f"Product1_{generate_random_suffix()}",
            sku=f"PROD1_{generate_random_suffix()}",
            is_active=True
        )
        product2 = Product(
            id=uuid.uuid4(),
            name=f"Product2_{generate_random_suffix()}",
            sku=f"PROD2_{generate_random_suffix()}",
            is_active=True
        )
        db.add_all([product1, product2])
        await db.flush()
        await db.refresh(product1)
        await db.refresh(product2)

        # Create plans for each product
        plan1 = ProductPlan(
            id=uuid.uuid4(),
            product_id=product1.id,
            name=f"Plan1_{generate_random_suffix()}",
            tier_level=1
        )
        plan2 = ProductPlan(
            id=uuid.uuid4(),
            product_id=product2.id,
            name=f"Plan2_{generate_random_suffix()}",
            tier_level=1
        )
        db.add_all([plan1, plan2])
        await db.flush()
        await db.refresh(plan1)
        await db.refresh(plan2)

        # Create two licenses for same hospital but different products
        license1 = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=product1.id,
            plan_id=plan1.id
        )
        license2 = License(
            hospital_id=test_hospital_with_license_data.id,
            product_id=product2.id,
            plan_id=plan2.id
        )
        db.add_all([license1, license2])
        await db.flush()
        await db.refresh(license1)
        await db.refresh(license2)

        # Assign same user to both licenses
        seat1 = SeatAssignment(
            license_id=license1.id,
            user_id=test_user.id,
            assigned_by=test_user.id
        )
        seat2 = SeatAssignment(
            license_id=license2.id,
            user_id=test_user.id,
            assigned_by=test_user.id
        )
        db.add_all([seat1, seat2])
        await db.flush()

        assert seat1.id is not None
        assert seat2.id is not None
