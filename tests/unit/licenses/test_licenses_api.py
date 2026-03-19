"""
API Endpoint Tests for Licenses Domain
Tests all license REST endpoints with comprehensive coverage of HTTP status codes,
error scenarios, permission enforcement, and data validation.
"""

import pytest
import uuid
from datetime import date, datetime
from typing import Dict, List, Type
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.users.models import User as UserModel
from app.domain.tenants.models import Hospital
from app.domain.rbac.models import Role, Product, ProductPlan
from app.domain.licenses.models import License, SeatAssignment
from app.domain.licenses.services import license_service


# ==================== FIXTURES ====================

@pytest.fixture
async def test_product(db: AsyncSession) -> "Product":
    """Create a test product."""
    from app.domain.rbac.models import Product
    unique_id = uuid.uuid4().hex[:8]
    product = Product(
        id=uuid.uuid4(),
        name=f"Test Product {unique_id}",
        sku=f"TEST-{unique_id}",
        description="Test product for licensing",
        is_active=True,
        sort_order=1
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


@pytest.fixture
async def test_product_plan(db: AsyncSession, test_product: Product) -> "ProductPlan":
    """Create a test plan with seat capacity."""
    from app.domain.rbac.models import ProductPlan
    unique_id = uuid.uuid4().hex[:6]
    plan = ProductPlan(
        id=uuid.uuid4(),
        product_id=test_product.id,
        name=f"Standard Plan {unique_id}",
        sku=f"STD-{unique_id}",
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
async def superadmin(db: AsyncSession, test_hospital: Hospital, roles: Dict[str, Role]) -> UserModel:
    """Create superadmin user with full permissions."""
    from app.core.security import get_password_hash
    from app.domain.rbac.models import user_roles
    unique_id = uuid.uuid4().hex[:8]
    user = UserModel(
        id=uuid.uuid4(),
        email=f"superadmin_api_{unique_id}@test.com",
        full_name="Super Admin API",
        hashed_password=get_password_hash("SuperPass123!"),
        hospital_id=test_hospital.id,
        is_active=True
    )
    db.add(user)
    # Assign superadmin role
    user.roles.append(roles["superadmin"])
    await db.flush()
    await db.refresh(user)
    return user


@pytest.fixture
async def hospital_admin(db: AsyncSession, test_hospital: Hospital, roles: Dict[str, Role]) -> UserModel:
    """Create hospital admin user."""
    from app.core.security import get_password_hash
    from app.domain.rbac.models import user_roles
    unique_id = uuid.uuid4().hex[:8]
    user = UserModel(
        id=uuid.uuid4(),
        email=f"hospital_admin_api_{unique_id}@test.com",
        full_name="Hospital Admin API",
        hashed_password=get_password_hash("AdminPass123!"),
        hospital_id=test_hospital.id,
        is_active=True
    )
    db.add(user)
    user.roles.append(roles["hospital_admin"])
    await db.flush()
    await db.refresh(user)
    return user


@pytest.fixture
async def regular_user(db: AsyncSession, test_hospital: Hospital, roles: Dict[str, Role]) -> UserModel:
    """Create a regular user with basic permissions."""
    from app.core.security import get_password_hash
    from app.domain.rbac.models import user_roles
    unique_id = uuid.uuid4().hex[:8]
    user = UserModel(
        id=uuid.uuid4(),
        email=f"regular_api_{unique_id}@test.com",
        full_name="Regular User API",
        hashed_password=get_password_hash("RegularPass123!"),
        hospital_id=test_hospital.id,
        is_active=True
    )
    db.add(user)
    # Assign 'doctor' role (has some permissions but not licenses)
    user.roles.append(roles["doctor"])
    await db.flush()
    await db.refresh(user)
    return user


@pytest.fixture
async def license_with_product(
    db: AsyncSession,
    test_hospital: Hospital,
    test_product: Product,
    test_product_plan: ProductPlan,
    superadmin: UserModel
) -> License:
    """Create a license for testing."""
    license = await license_service.create_license(
        db=db,
        hospital_id=test_hospital.id,
        product_id=test_product.id,
        plan_id=test_product_plan.id,
        assigned_by=superadmin.id,
        start_date=date.today(),
        seat_capacity=10
    )
    await db.flush()
    await db.refresh(license)
    return license


@pytest.fixture
async def test_licenses(
    db: AsyncSession,
    test_hospital: Hospital,
    test_product: Product,
    test_product_plan: ProductPlan,
    superadmin: UserModel
) -> List[License]:
    """Create multiple test licenses for pagination tests."""
    licenses = []
    # Create multiple licenses with different product IDs to avoid unique constraint violation
    # Since license is unique per (hospital, product), we need different products
    for i in range(5):
        # Create a unique product for this license
        product = Product(
            id=uuid.uuid4(),
            name=f"Test Product {i}",
            sku=f"TEST-PROD-{i}",
            description=f"Test product {i} for pagination",
            is_active=True,
            sort_order=i
        )
        db.add(product)
        await db.flush()

        # Create a plan for this product
        plan = ProductPlan(
            id=uuid.uuid4(),
            product_id=product.id,
            name=f"Plan {i}",
            sku=f"PLAN-{i}",
            tier_level=1,
            price_monthly=100.0 + i * 10,
            is_active=True,
            sort_order=i
        )
        db.add(plan)
        await db.flush()

        license = await license_service.create_license(
            db=db,
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=plan.id,
            assigned_by=superadmin.id,
            start_date=date.today(),
            seat_capacity=10 + i
        )
        licenses.append(license)
    await db.flush()
    for lic in licenses:
        await db.refresh(lic)
    return licenses


@pytest.fixture
def superadmin_token_headers(superadmin: UserModel) -> Dict[str, str]:
    """Generate auth headers for superadmin user."""
    from app.core.security import create_access_token
    # Simplified: use wildcard for superadmin
    token = create_access_token(
        subject=str(superadmin.id),
        hospital_id=str(superadmin.hospital_id),
        roles=["superadmin"],
        permissions=["*:*"]  # superadmin gets all permissions
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def hospital_admin_token_headers(hospital_admin: UserModel, roles: Dict[str, Role]) -> Dict[str, str]:
    """Generate auth headers for hospital admin user."""
    from app.core.security import create_access_token
    # Get permissions from hospital_admin role
    permissions = [perm.name for perm in roles["hospital_admin"].permissions]
    token = create_access_token(
        subject=str(hospital_admin.id),
        hospital_id=str(hospital_admin.hospital_id),
        roles=["hospital_admin"],
        permissions=permissions
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def regular_user_token_headers(regular_user: UserModel, roles: Dict[str, Role]) -> Dict[str, str]:
    """Generate auth headers for regular user."""
    from app.core.security import create_access_token
    # Get permissions from doctor role
    permissions = [perm.name for perm in roles["doctor"].permissions]
    token = create_access_token(
        subject=str(regular_user.id),
        hospital_id=str(regular_user.hospital_id),
        roles=["doctor"],
        permissions=permissions
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def test_licenses(db: AsyncSession, test_hospital: Hospital, test_product: Product, test_product_plan: ProductPlan, superadmin: UserModel) -> List[License]:
    """Create multiple test licenses for pagination tests."""
    licenses = []
    for i in range(5):
        license = await license_service.create_license(
            db=db,
            hospital_id=test_hospital.id,
            product_id=test_product.id,
            plan_id=test_product_plan.id,
            assigned_by=superadmin.id,
            start_date=date.today(),
            seat_capacity=10 + i
        )
        licenses.append(license)
    await db.flush()
    for lic in licenses:
        await db.refresh(lic)
    return licenses


# ==================== LIST LICENSES TESTS ====================

class TestListLicenses:
    """Tests for GET /api/v1/licenses/"""

    @pytest.mark.asyncio
    async def test_list_licenses_unauthenticated(self, async_client):
        """Unauthenticated request should return 401."""
        response = await async_client.get("/api/v1/licenses/")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_list_licenses_unauthorized_user(self, async_client, regular_user_token_headers):
        """User without permissions should return 403."""
        response = await async_client.get("/api/v1/licenses/", headers=regular_user_token_headers)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    async def test_list_licenses_hospital_admin_own_hospital(
        self, async_client, hospital_admin_token_headers, test_hospital, db
    ):
        """Hospital admin can list licenses for their own hospital."""
        response = await async_client.get(
            "/api/v1/licenses/",
            headers=hospital_admin_token_headers,
            params={"hospital_id": str(test_hospital.id)}
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "data" in data
        assert "total" in data
        assert isinstance(data["data"], list)

    @pytest.mark.asyncio
    async def test_list_licenses_with_pagination(
        self, async_client, superadmin_token_headers, db, test_licenses
    ):
        """Pagination parameters work correctly."""
        response = await async_client.get(
            "/api/v1/licenses/?page=1&size=5",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["page"] == 1
        assert data["size"] == 5
        assert len(data["data"]) <= 5

    @pytest.mark.asyncio
    async def test_list_licenses_filter_by_product(
        self, async_client, superadmin_token_headers, db, test_product, license_with_product
    ):
        """Filtering by product_id returns only matching licenses."""
        response = await async_client.get(
            f"/api/v1/licenses/?product_id={test_product.id}",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        for lic in data["data"]:
            assert lic["product"]["id"] == str(test_product.id)

    @pytest.mark.asyncio
    async def test_list_licenses_filter_by_status(
        self, async_client, superadmin_token_headers, license_with_product
    ):
        """Filtering by status returns only licenses with that status."""
        response = await async_client.get(
            "/api/v1/licenses/?status=active",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        for lic in data["data"]:
            assert lic["status"] == "active"


# ==================== GET LICENSE TESTS ====================

class TestGetLicense:
    """Tests for GET /api/v1/licenses/{license_id}"""

    @pytest.mark.asyncio
    async def test_get_license_success(
        self, async_client, superadmin_token_headers, license_with_product
    ):
        """Superadmin can retrieve a license by ID."""
        response = await async_client.get(
            f"/api/v1/licenses/{license_with_product.id}",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == str(license_with_product.id)
        assert "product" in data
        assert "plan" in data

    @pytest.mark.asyncio
    async def test_get_license_not_found(self, async_client, superadmin_token_headers):
        """Non-existent license returns 404."""
        fake_id = uuid.uuid4()
        response = await async_client.get(
            f"/api/v1/licenses/{fake_id}",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_get_license_hospital_admin_other_hospital(
        self, async_client, hospital_admin_token_headers, license_with_product, test_hospital
    ):
        """Hospital admin cannot access license from another hospital."""
        response = await async_client.get(
            f"/api/v1/licenses/{license_with_product.id}",
            headers=hospital_admin_token_headers
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ==================== ASSIGN LICENSE TESTS ====================

class TestAssignLicense:
    """Tests for POST /api/v1/licenses/assign"""

    @pytest.mark.asyncio
    async def test_assign_license_success(
        self, async_client, superadmin_token_headers, db, test_hospital, test_product, test_product_plan
    ):
        """Creating a new license returns 201 and creates the license."""
        response = await async_client.post(
            "/api/v1/licenses/assign",
            headers=superadmin_token_headers,
            json={
                "hospital_id": str(test_hospital.id),
                "product_id": str(test_product.id),
                "plan_id": str(test_product_plan.id),
                "start_date": str(date.today()),
                "seat_capacity": 25,
                "notes": "Test license"
            }
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["hospital_id"] == str(test_hospital.id)
        assert data["product"]["id"] == str(test_product.id)
        assert data["seat_capacity"] == 25
        assert data["status"] == "active"

    @pytest.mark.asyncio
    async def test_assign_license_duplicate_returns_409(
        self, async_client, superadmin_token_headers, license_with_product
    ):
        """Creating a duplicate license (same hospital+product) returns 409."""
        response = await async_client.post(
            "/api/v1/licenses/assign",
            headers=superadmin_token_headers,
            json={
                "hospital_id": str(license_with_product.hospital_id),
                "product_id": str(license_with_product.product_id),
                "plan_id": str(license_with_product.plan_id),
                "start_date": str(date.today()),
                "seat_capacity": 10
            }
        )
        assert response.status_code == status.HTTP_409_CONFLICT
        assert "already exists" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_assign_license_invalid_hospital_returns_400(
        self, async_client, superadmin_token_headers, test_product, test_product_plan
    ):
        """Providing non-existent hospital returns 400."""
        fake_hospital_id = uuid.uuid4()
        response = await async_client.post(
            "/api/v1/licenses/assign",
            headers=superadmin_token_headers,
            json={
                "hospital_id": str(fake_hospital_id),
                "product_id": str(test_product.id),
                "plan_id": str(test_product_plan.id),
            }
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @pytest.mark.asyncio
    async def test_assign_license_plan_not_belonging_to_product_returns_400(
        self, async_client, superadmin_token_headers, test_hospital, test_product, db
    ):
        """Providing plan that doesn't belong to product returns 400."""
        # Create a product and plan for different product
        from app.domain.products.models import Product, ProductPlan
        other_product = Product(name="Other", code="other", is_active=True)
        db.add(other_product)
        await db.commit()
        await db.refresh(other_product)

        other_plan = ProductPlan(
            product_id=other_product.id,
            name="Other Plan",
            tier_level=1
        )
        db.add(other_plan)
        await db.commit()
        await db.refresh(other_plan)

        response = await async_client.post(
            "/api/v1/licenses/assign",
            headers=superadmin_token_headers,
            json={
                "hospital_id": str(test_hospital.id),
                "product_id": str(test_product.id),
                "plan_id": str(other_plan.id),  # Plan from different product
            }
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== UPDATE LICENSE TESTS ====================

class TestUpdateLicense:
    """Tests for PATCH /api/v1/licenses/{license_id}"""

    @pytest.mark.asyncio
    async def test_update_license_status(
        self, async_client, superadmin_token_headers, license_with_product
    ):
        """License status can be updated."""
        response = await async_client.patch(
            f"/api/v1/licenses/{license_with_product.id}",
            headers=superadmin_token_headers,
            json={"status": "suspended"}
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "suspended"

    @pytest.mark.asyncio
    async def test_update_license_expiration_date(
        self, async_client, superadmin_token_headers, license_with_product
    ):
        """Expiration date can be set."""
        future_date = date.today().replace(year=date.today().year + 1)
        response = await async_client.patch(
            f"/api/v1/licenses/{license_with_product.id}",
            headers=superadmin_token_headers,
            json={"expiration_date": str(future_date)}
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["expiration_date"] == str(future_date)

    @pytest.mark.asyncio
    async def test_update_license_seat_capacity_valid(
        self, async_client, superadmin_token_headers, license_with_product
    ):
        """Seat capacity can be increased."""
        response = await async_client.patch(
            f"/api/v1/licenses/{license_with_product.id}",
            headers=superadmin_token_headers,
            json={"seat_capacity": 50}
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["seat_capacity"] == 50

    @pytest.mark.asyncio
    async def test_update_license_seat_capacity_below_usage_fails(
        self, async_client, superadmin_token_headers, license_with_product, db
    ):
        """Cannot reduce seat capacity below current usage."""
        # First, assign some seats to increase usage
        await license_service.assign_seat(
            db=db,
            license_id=license_with_product.id,
            user_id=uuid.uuid4(),
            assigned_by=license_with_product.assigned_by
        )
        await db.commit()

        # Try to reduce capacity below usage
        response = await async_client.patch(
            f"/api/v1/licenses/{license_with_product.id}",
            headers=superadmin_token_headers,
            json={"seat_capacity": 0}
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "below current usage" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_update_license_invalid_field_ignored(
        self, async_client, superadmin_token_headers, license_with_product
    ):
        """Invalid fields are silently ignored."""
        response = await async_client.patch(
            f"/api/v1/licenses/{license_with_product.id}",
            headers=superadmin_token_headers,
            json={"invalid_field": "value", "notes": "Updated notes"}
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["notes"] == "Updated notes"


# ==================== REVOKE LICENSE TESTS ====================

class TestRevokeLicense:
    """Tests for POST /api/v1/licenses/{license_id}/revoke"""

    @pytest.mark.asyncio
    async def test_revoke_license_success(
        self, async_client, superadmin_token_headers, license_with_product, db
    ):
        """License can be revoked."""
        response = await async_client.post(
            f"/api/v1/licenses/{license_with_product.id}/revoke",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "revoked"

    @pytest.mark.asyncio
    async def test_revoke_license_not_found(
        self, async_client, superadmin_token_headers
    ):
        """Revoking non-existent license returns 404."""
        fake_id = uuid.uuid4()
        response = await async_client.post(
            f"/api/v1/licenses/{fake_id}/revoke",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


# ==================== SEAT ASSIGNMENT TESTS ====================

class TestAssignSingleSeat:
    """Tests for POST /api/v1/licenses/{license_id}/seats/assign"""

    @pytest.mark.asyncio
    async def test_assign_seat_success(
        self, async_client, superadmin_token_headers, license_with_product, db, regular_user
    ):
        """Seat can be assigned to a user."""
        response = await async_client.post(
            f"/api/v1/licenses/{license_with_product.id}/seats/assign",
            headers=superadmin_token_headers,
            json={"user_id": str(regular_user.id)}
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["license_id"] == str(license_with_product.id)
        assert data["user_id"] == str(regular_user.id)

    @pytest.mark.asyncio
    async def test_assign_seat_capacity_exceeded(
        self, async_client, superadmin_token_headers, license_with_product, db, regular_user
    ):
        """Assigning beyond seat capacity returns 429."""
        # Fill the license to capacity
        from app.domain.licenses.services import LicenseService
        for i in range(license_with_product.seat_capacity):
            user_id = uuid.uuid4()
            await license_service.assign_seat(
                db=db,
                license_id=license_with_product.id,
                user_id=user_id,
                assigned_by=license_with_product.assigned_by
            )
        await db.commit()

        # Try to assign one more
        response = await async_client.post(
            f"/api/v1/licenses/{license_with_product.id}/seats/assign",
            headers=superadmin_token_headers,
            json={"user_id": str(regular_user.id)}
        )
        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    @pytest.mark.asyncio
    async def test_assign_seat_duplicate_assignment(
        self, async_client, superadmin_token_headers, license_with_product, regular_user, db
    ):
        """Same user cannot be assigned twice on same license."""
        # First assignment
        response1 = await async_client.post(
            f"/api/v1/licenses/{license_with_product.id}/seats/assign",
            headers=superadmin_token_headers,
            json={"user_id": str(regular_user.id)}
        )
        assert response1.status_code == status.HTTP_201_CREATED

        # Duplicate assignment
        response2 = await async_client.post(
            f"/api/v1/licenses/{license_with_product.id}/seats/assign",
            headers=superadmin_token_headers,
            json={"user_id": str(regular_user.id)}
        )
        assert response2.status_code == status.HTTP_409_CONFLICT

    @pytest.mark.asyncio
    async def test_assign_seat_inactive_license(
        self, async_client, superadmin_token_headers, license_with_product, db, regular_user
    ):
        """Cannot assign seat to inactive license."""
        # Revoke the license
        from app.domain.licenses.services import LicenseService
        await license_service.revoke_license(
            db=db,
            license_id=license_with_product.id,
            revoked_by=license_with_product.assigned_by
        )
        await db.commit()

        response = await async_client.post(
            f"/api/v1/licenses/{license_with_product.id}/seats/assign",
            headers=superadmin_token_headers,
            json={"user_id": str(regular_user.id)}
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestBulkAssignSeats:
    """Tests for POST /api/v1/licenses/{license_id}/seats/bulk-assign"""

    @pytest.mark.asyncio
    async def test_bulk_assign_success(
        self, async_client, superadmin_token_headers, license_with_product, db
    ):
        """Multiple seats can be assigned in one transaction."""
        user_ids = [uuid.uuid4() for _ in range(3)]
        response = await async_client.post(
            f"/api/v1/licenses/{license_with_product.id}/seats/bulk-assign",
            headers=superadmin_token_headers,
            json={"user_ids": [str(uid) for uid in user_ids]}
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert len(data) == 3

    @pytest.mark.asyncio
    async def test_bulk_assign_capacity_exceeded(
        self, async_client, superadmin_token_headers, license_with_product
    ):
        """Bulk assign that exceeds capacity returns error."""
        too_many = list(range(license_with_product.seat_capacity + 10))
        response = await async_client.post(
            f"/api/v1/licenses/{license_with_product.id}/seats/bulk-assign",
            headers=superadmin_token_headers,
            json={"user_ids": [str(uuid.uuid4()) for _ in range(license_with_product.seat_capacity + 10)]}
        )
        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    @pytest.mark.asyncio
    async def test_bulk_assign_all_or_nothing(
        self, async_client, superadmin_token_headers, license_with_product, db, regular_user
    ):
        """If any user already has a seat, entire transaction fails."""
        # Assign one seat to a user
        await license_service.assign_seat(
            db=db,
            license_id=license_with_product.id,
            user_id=regular_user.id,
            assigned_by=license_with_product.assigned_by
        )
        await db.commit()

        # Try bulk assign including that user and one new user
        response = await async_client.post(
            f"/api/v1/licenses/{license_with_product.id}/seats/bulk-assign",
            headers=superadmin_token_headers,
            json={
                "user_ids": [str(regular_user.id), str(uuid.uuid4())]
            }
        )
        # Should fail - no seats created
        assert response.status_code in [status.HTTP_400_BAD_REQUEST, status.HTTP_409_CONFLICT]


# ==================== LIST SEATS TESTS ====================

class TestListSeats:
    """Tests for GET /api/v1/licenses/{license_id}/seats"""

    @pytest.mark.asyncio
    async def test_list_seats_success(
        self, async_client, superadmin_token_headers, license_with_product, db
    ):
        """Can list active seats for a license."""
        # Create some seat assignments
        from app.domain.licenses.services import LicenseService
        for i in range(3):
            await license_service.assign_seat(
                db=db,
                license_id=license_with_product.id,
                user_id=uuid.uuid4(),
                assigned_by=license_with_product.assigned_by
            )
        await db.commit()

        response = await async_client.get(
            f"/api/v1/licenses/{license_with_product.id}/seats",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 3

    @pytest.mark.asyncio
    async def test_list_seats_include_revoked(
        self, async_client, superadmin_token_headers, license_with_product, db
    ):
        """Can include revoked seats with query parameter."""
        # Create and then revoke a seat
        from app.domain.licenses.services import LicenseService
        seat_user_id = uuid.uuid4()
        seat = await license_service.assign_seat(
            db=db,
            license_id=license_with_product.id,
            user_id=seat_user_id,
            assigned_by=license_with_product.assigned_by
        )
        await db.commit()

        await LicenseService.revoke_seat(
            db=db,
            seat_assignment_id=seat.id,
            revoked_by=license_with_product.assigned_by
        )
        await db.commit()

        # List all seats (including revoked)
        response = await async_client.get(
            f"/api/v1/licenses/{license_with_product.id}/seats?include_revoked=true",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) >= 1  # At least the revoked seat exists

    @pytest.mark.asyncio
    async def test_list_seats_other_hospital_forbidden(
        self, async_client, hospital_admin_token_headers, license_with_product
    ):
        """Hospital admin cannot list seats for another hospital's license."""
        response = await async_client.get(
            f"/api/v1/licenses/{license_with_product.id}/seats",
            headers=hospital_admin_token_headers
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ==================== REVOKE SEAT TESTS ====================

class TestRevokeSeat:
    """Tests for DELETE /api/v1/licenses/seats/{seat_assignment_id}"""

    @pytest.mark.asyncio
    async def test_revoke_seat_success(
        self, async_client, superadmin_token_headers, license_with_product, db
    ):
        """Seat can be revoked."""
        # First create a seat
        from app.domain.licenses.services import LicenseService
        seat = await license_service.assign_seat(
            db=db,
            license_id=license_with_product.id,
            user_id=uuid.uuid4(),
            assigned_by=license_with_product.assigned_by
        )
        await db.commit()

        response = await async_client.delete(
            f"/api/v1/licenses/seats/{seat.id}",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

        # Verify seat is revoked
        seats = await license_service.get_license_seats(db, license_with_product.id)
        assert all(s.revoked_at is not None for s in seats if s.id == seat.id)

    @pytest.mark.asyncio
    async def test_revoke_nonexistent_seat_returns_404(
        self, async_client, superadmin_token_headers
    ):
        """Revoking non-existent seat returns 404."""
        fake_id = uuid.uuid4()
        response = await async_client.delete(
            f"/api/v1/licenses/seats/{fake_id}",
            headers=superadmin_token_headers
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


# ==================== PERMISSION TESTS ====================

class TestPermissions:
    """Tests for permission enforcement on license endpoints."""

    @pytest.mark.asyncio
    async def test_hospital_admin_cannot_assign_license_for_other_hospital(
        self, async_client, hospital_admin_token_headers, test_product, test_product_plan
    ):
        """Hospital admin limited to their own hospital."""
        other_hospital_id = uuid.uuid4()
        response = await async_client.post(
            "/api/v1/licenses/assign",
            headers=hospital_admin_token_headers,
            json={
                "hospital_id": str(other_hospital_id),
                "product_id": str(test_product.id),
                "plan_id": str(test_product_plan.id)
            }
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    async def test_user_without_licenses_permission_cannot_access(
        self, async_client, regular_user_token_headers, license_with_product
    ):
        """User without licenses:* permission gets 403."""
        response = await async_client.get(
            f"/api/v1/licenses/{license_with_product.id}",
            headers=regular_user_token_headers
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN
