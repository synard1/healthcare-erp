"""
Integration Tests for License Lifecycle
End-to-end tests verifying complete license workflow from creation to access control.
"""

import pytest
import uuid
from datetime import date, timedelta
from typing import Dict, List
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.domain.rbac.models import Product, ProductPlan
from app.domain.users.models import User as UserModel
from app.domain.tenants.models import Hospital
from app.domain.rbac.models import Role
from app.domain.licenses.models import License, SeatAssignment
from app.domain.licenses.services import LicenseService
from app.core.cache.hybrid_cache import hybrid_cache_service


# ==================== FIXTURES ====================

@pytest.fixture
async def integ_product(db: AsyncSession) -> Product:
    """Create a test product for integration tests."""
    unique_id = uuid.uuid4().hex[:8]
    product = Product(
        id=uuid.uuid4(),
        name=f"Integration Test Product {unique_id}",
        sku=f"INTEG-{unique_id}",
        description="Product for integration testing",
        is_active=True,
        sort_order=1
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


@pytest.fixture
async def integ_plan(db: AsyncSession, integ_product: Product) -> ProductPlan:
    """Create a test plan for integration tests."""
    unique_id = uuid.uuid4().hex[:6]
    plan = ProductPlan(
        id=uuid.uuid4(),
        product_id=integ_product.id,
        name=f"Integration Plan {unique_id}",
        sku=f"INTEG-{unique_id}",
        tier_level=2,
        price_monthly=100.0,
        max_seats=10,
        is_active=True,
        sort_order=1
    )
    db.add(plan)
    await db.flush()
    await db.refresh(plan)
    return plan


@pytest.fixture
async def integ_superadmin(
    db: AsyncSession,
    test_hospital: Hospital,
    roles: Dict[str, Role]
) -> UserModel:
    """Create superadmin user for integration tests."""
    from app.core.security import get_password_hash
    from app.domain.rbac.models import user_roles

    unique_id = uuid.uuid4().hex[:8]
    user = UserModel(
        id=uuid.uuid4(),
        email=f"superadmin_integ_{unique_id}@test.com",
        full_name="Super Admin Integration",
        hashed_password=get_password_hash("SuperPass123!"),
        hospital_id=test_hospital.id,
        is_active=True
    )
    db.add(user)
    user.roles.append(roles["superadmin"])
    await db.flush()
    await db.refresh(user)
    return user


@pytest.fixture
async def integ_regular_user(
    db: AsyncSession,
    test_hospital: Hospital,
    roles: Dict[str, Role]
) -> UserModel:
    """Create a regular user for integration tests."""
    from app.core.security import get_password_hash
    from app.domain.rbac.models import user_roles

    unique_id = uuid.uuid4().hex[:8]
    user = UserModel(
        id=uuid.uuid4(),
        email=f"regular_integ_{unique_id}@test.com",
        full_name="Regular Integration User",
        hashed_password=get_password_hash("RegularPass123!"),
        hospital_id=test_hospital.id,
        is_active=True
    )
    db.add(user)
    user.roles.append(roles["doctor"])
    await db.flush()
    await db.refresh(user)
    return user


@pytest.fixture
def license_service() -> LicenseService:
    """Create a LicenseService instance."""
    return LicenseService()


@pytest.fixture
async def integ_workflow(
    db: AsyncSession,
    test_hospital: Hospital,
    integ_product: Product,
    integ_plan: ProductPlan,
    integ_superadmin: UserModel,
    license_service: LicenseService
) -> Dict:
    """
    Create complete license testing workflow:
    - License with seat capacity
    - Regular user (no seat assigned yet)
    Returns dict with license, product, superadmin, user
    """
    # Create license
    license = await license_service.create_license(
        db=db,
        hospital_id=test_hospital.id,
        product_id=integ_product.id,
        plan_id=integ_plan.id,
        assigned_by=integ_superadmin.id,
        start_date=date.today(),
        seat_capacity=5,
        notes="Integration test license"
    )
    await db.flush()
    await db.refresh(license)

    # Create regular user
    from app.domain.users.models import User
    unique_id = uuid.uuid4().hex[:8]
    user = User(
        id=uuid.uuid4(),
        email=f"workflow_user_{unique_id}@test.com",
        full_name="Workflow Test User",
        hashed_password="hashed_test_password",
        hospital_id=test_hospital.id,
        is_active=True
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    return {
        "license": license,
        "product": integ_product,
        "user": user,
        "superadmin": integ_superadmin
    }


# ==================== INTEGRATION TESTS ====================

class TestLicenseLifecycle:
    """End-to-end license lifecycle integration tests."""

    @pytest.mark.asyncio
    async def test_full_license_lifecycle_with_seat_assignment(
        self, db: AsyncSession, integ_workflow: Dict, license_service: LicenseService
    ):
        """
        Test complete workflow:
        1. License exists (created by fixture)
        2. User has access to product via hospital license (validate_access returns license)
        3. Assign seat to user
        4. Access still works
        5. Revoke license
        6. Access denied
        """
        from app.domain.licenses.services import LicenseService

        license = integ_workflow["license"]
        product = integ_workflow["product"]
        user = integ_workflow["user"]
        superadmin = integ_workflow["superadmin"]

        # Step 2: User should have access (license active)
        access_before = await license_service.validate_access(
            db=db,
            user_id=user.id,
            hospital_id=user.hospital_id,
            product_code=product.code
        )
        assert access_before is not None, "User should have access to licensed product"

        # Step 3: Assign seat
        seat = await license_service.assign_seat(
            db=db,
            license_id=license.id,
            user_id=user.id,
            assigned_by=superadmin.id
        )
        await db.commit()
        assert seat is not None
        assert seat.user_id == user.id
        assert seat.revoked_at is None

        # Step 4: Access should still work
        access_after_seat = await license_service.validate_access(
            db=db,
            user_id=user.id,
            hospital_id=user.hospital_id,
            product_code=product.code
        )
        assert access_after_seat is not None

        # Step 5: Revoke license
        await license_service.revoke_license(
            db=db,
            license_id=license.id,
            revoked_by=superadmin.id
        )
        await db.commit()

        # Step 6: Access denied
        access_after_revoke = await license_service.validate_access(
            db=db,
            user_id=user.id,
            hospital_id=user.hospital_id,
            product_code=product.code
        )
        assert access_after_revoke is None, "Access should be denied after license revocation"

    @pytest.mark.asyncio
    async def test_seat_capacity_enforcement_integration(
        self, db: AsyncSession, test_hospital: Hospital, integ_product: Product, integ_plan: ProductPlan, integ_superadmin: UserModel, license_service: LicenseService
    ):
        """
        Test atomic seat capacity enforcement:
        - Assign up to capacity (succeeds)
        - Exceeding capacity fails with proper error
        - Revoking frees up capacity
        """
        # License with capacity 2
        license = await license_service.create_license(
            db=db,
            hospital_id=test_hospital.id,
            product_id=integ_product.id,
            plan_id=integ_plan.id,
            assigned_by=integ_superadmin.id,
            seat_capacity=2
        )
        await db.commit()

        user1_id, user2_id, user3_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()

        seat1 = await license_service.assign_seat(db, license.id, user1_id, integ_superadmin.id)
        seat2 = await license_service.assign_seat(db, license.id, user2_id, integ_superadmin.id)
        await db.commit()
        assert seat1 and seat2

        # Extract IDs before rollback to avoid lazy-loading issues
        seat1_id = seat1.id
        superadmin_id = integ_superadmin.id

        # Third assignment must fail
        with pytest.raises(Exception) as exc:
            await license_service.assign_seat(db, license.id, user3_id, superadmin_id)
        await db.rollback()
        assert "capacity" in str(exc.value).lower() or "limit" in str(exc.value).lower()

        # Revoke one seat (use extracted ID, not seat1.id)
        await license_service.revoke_seat(db, seat1_id, superadmin_id)
        await db.commit()

        # Now assign user3 should succeed (use extracted superadmin_id)
        seat3 = await license_service.assign_seat(db, license.id, user3_id, superadmin_id)
        await db.commit()
        assert seat3 is not None

    @pytest.mark.asyncio
    async def test_bulk_seat_assignment_transactionality(
        self, db: AsyncSession, test_hospital: Hospital, integ_product: Product, integ_plan: ProductPlan, integ_superadmin: UserModel, license_service: LicenseService
    ):
        """
        Bulk assignment all-or-nothing:
        - All valid users -> all seats created
        - Any duplicate -> entire transaction rolls back, no seats created
        """
        license = await license_service.create_license(
            db=db,
            hospital_id=test_hospital.id,
            product_id=integ_product.id,
            plan_id=integ_plan.id,
            assigned_by=integ_superadmin.id,
            seat_capacity=10
        )
        await db.commit()

        user_ids = [uuid.uuid4() for _ in range(3)]

        # First bulk assign: success
        seats = await license_service.bulk_assign_seats(
            db=db,
            license_id=license.id,
            user_ids=user_ids,
            assigned_by=integ_superadmin.id
        )
        await db.commit()
        assert len(seats) == 3

        # Extract license ID before rollback
        license_id = license.id

        # Second bulk assign includes duplicate -> fails entirely
        user_ids_with_dup = [user_ids[0], uuid.uuid4()]
        with pytest.raises(Exception) as exc:
            await license_service.bulk_assign_seats(
                db=db,
                license_id=license_id,
                user_ids=user_ids_with_dup,
                assigned_by=integ_superadmin.id
            )
        await db.rollback()
        assert "already" in str(exc.value).lower() or "exist" in str(exc.value).lower()

        # Verify no new seats created (use extracted license_id)
        all_seats = await license_service.get_license_seats(db, license_id)
        assert len(all_seats) == 3  # Still only original 3

    @pytest.mark.asyncio
    async def test_cache_invalidation_on_mutations(
        self, db: AsyncSession, test_hospital: Hospital, integ_product: Product, integ_plan: ProductPlan, integ_superadmin: UserModel, license_service: LicenseService
    ):
        """Cache invalidation works on license mutations."""
        from app.core.cache.hybrid_cache import hybrid_cache_service

        license = await license_service.create_license(
            db=db,
            hospital_id=test_hospital.id,
            product_id=integ_product.id,
            plan_id=integ_plan.id,
            assigned_by=integ_superadmin.id,
            seat_capacity=5
        )
        await db.commit()

        # Validate to populate cache
        await license_service.validate_access(
            db=db,
            user_id=integ_superadmin.id,
            hospital_id=test_hospital.id,
            product_code=integ_product.code
        )

        cache_key = f"license:hospital:{test_hospital.id}:product:{integ_product.id}"
        assert await hybrid_cache_service.get(cache_key) is not None

        # Revoke should invalidate
        await license_service.revoke_license(db, license.id, integ_superadmin.id)
        await db.commit()

        assert await hybrid_cache_service.get(cache_key) is None

    @pytest.mark.asyncio
    async def test_license_expiration_scheduler(
        self, db: AsyncSession, test_hospital: Hospital, integ_product: Product, integ_plan: ProductPlan, integ_superadmin: UserModel, license_service: LicenseService
    ):
        """Daily expiration job expires outdated licenses."""
        from app.domain.licenses.models import License as LicenseModel

        yesterday = date.today() - timedelta(days=1)
        license = await license_service.create_license(
            db=db,
            hospital_id=test_hospital.id,
            product_id=integ_product.id,
            plan_id=integ_plan.id,
            assigned_by=integ_superadmin.id,
            start_date=date.today() - timedelta(days=30),
            expiration_date=yesterday,
            seat_capacity=3
        )
        await db.commit()
        assert license.status == "active"

        # Run expiration job
        count = await license_service.expire_old_licenses(db)
        await db.commit()

        assert count >= 1
        reloaded = await db.get(LicenseModel, license.id)
        assert reloaded.status == "expired"
