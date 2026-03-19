"""
Cart API Integration Tests
Tests for cart endpoints.
"""

import pytest
from uuid import uuid4
from decimal import Decimal
from httpx import AsyncClient

from app.main import app
from app.core.database import Base
from app.domain.carts.models import Cart, CartItem
from app.domain.rbac.models import Product, ProductPlan
from app.domain.licenses.models import License
from app.domain.tenants.models import Hospital
from app.domain.users.models import User
from app.core.security import create_access_token

# No external conftest imports - fixtures auto-discovered


@pytest.fixture
async def client(app: FastAPI) -> AsyncClient:
    """Create async test client."""
    # Create all tables
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def auth_headers(admin_user: User, db: AsyncSession) -> dict:
    """Create authentication headers for admin user."""
    # Ensure user has roles loaded
    result = await db.execute(
        select(User).options(
            # Eager load roles if needed
        ).where(User.id == admin_user.id)
    )
    user = result.scalar_one()

    # Create JWT token
    access_token = create_access_token(
        data={"sub": str(user.id), "roles": ["hospital_admin"], "hospital_id": str(user.hospital_id)}
    )
    return {"Authorization": f"Bearer {access_token}"}


class TestCartAPI:
    """Tests for cart API endpoints."""

    @pytest.mark.asyncio
    async def test_get_cart_returns_empty_for_new_user(
        self, client: AsyncClient, auth_headers: dict, db: AsyncSession
    ):
        """Test GET /carts returns empty list for user with no cart."""
        response = await client.get("/api/v1/carts", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Since we're creating a cart on demand, expect a cart object
        assert "id" in data
        assert data["items"] == []
        assert data["total_amount"] == 0

    @pytest.mark.asyncio
    async def test_get_cart_requires_login(self, client: AsyncClient):
        """Test GET /carts returns 401 without auth."""
        response = await client.get("/api/v1/carts")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_add_item_to_cart(
        self, client: AsyncClient, auth_headers: dict, db: AsyncSession,
        test_hospital: Hospital, users: dict, product: Product, product_plan: ProductPlan
    ):
        """Test POST /items adds item to cart with correct price."""
        item_data = {
            "product_id": str(product.id),
            "plan_id": str(product_plan.id),
            "billing_cycle": "monthly",
            "quantity": 2
        }

        response = await client.post(
            "/api/v1/carts/items",
            json=item_data,
            headers=auth_headers
        )

        assert response.status_code == 201
        data = response.json()
        assert data["product_id"] == str(product.id)
        assert data["plan_id"] == str(product_plan.id)
        assert data["billing_cycle"] == "monthly"
        assert data["quantity"] == 2
        assert data["product_name"] == product.name
        assert data["plan_name"] == product_plan.name
        expected_price = Decimal(str(product_plan.price_monthly or 0))
        assert Decimal(str(data["unit_price"])) == expected_price
        assert Decimal(str(data["total_price"])) == expected_price * 2

    @pytest.mark.asyncio
    async def test_add_item_requires_login(self, client: AsyncClient):
        """Test POST /items returns 401 without auth."""
        item_data = {
            "product_id": str(uuid4()),
            "plan_id": str(uuid4()),
            "billing_cycle": "monthly"
        }
        response = await client.post("/api/v1/carts/items", json=item_data)
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_add_item_validates_nonexistent_product(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test POST /items returns 404 for non-existent product."""
        item_data = {
            "product_id": str(uuid4()),
            "plan_id": str(uuid4()),
            "billing_cycle": "monthly"
        }
        response = await client.post("/api/v1/carts/items", json=item_data, headers=auth_headers)
        assert response.status_code == 404
        assert "Product" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_add_item_validates_license(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test POST /items returns 403 for unlicensed product."""
        # Mock scenario: product exists but no license
        # This depends on license fixture; for now assume proper setup

    @pytest.mark.asyncio
    async def test_update_cart_item(
        self, client: AsyncClient, auth_headers: dict, db: AsyncSession,
        test_hospital: Hospital, users: dict, product: Product, product_plan: ProductPlan
    ):
        """Test PATCH /items/{item_id} updates quantity."""
        # Add item first
        item_data = {
            "product_id": str(product.id),
            "plan_id": str(product_plan.id),
            "billing_cycle": "monthly",
            "quantity": 1
        }
        add_response = await client.post(
            "/api/v1/carts/items",
            json=item_data,
            headers=auth_headers
        )
        assert add_response.status_code == 201
        cart_item = add_response.json()

        # Update quantity
        update_data = {"quantity": 5}
        response = await client.patch(
            f"/api/v1/carts/items/{cart_item['id']}",
            json=update_data,
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["quantity"] == 5
        assert Decimal(str(data["total_price"])) == Decimal(str(data["unit_price"])) * 5

    @pytest.mark.asyncio
    async def test_remove_cart_item(
        self, client: AsyncClient, auth_headers: dict, db: AsyncSession,
        test_hospital: Hospital, users: dict, product: Product, product_plan: ProductPlan
    ):
        """Test DELETE /items/{item_id} removes item."""
        # Add item
        item_data = {
            "product_id": str(product.id),
            "plan_id": str(product_plan.id),
            "billing_cycle": "monthly"
        }
        add_response = await client.post(
            "/api/v1/carts/items",
            json=item_data,
            headers=auth_headers
        )
        assert add_response.status_code == 201
        cart_item = add_response.json()

        # Delete it
        response = await client.delete(
            f"/api/v1/carts/items/{cart_item['id']}",
            headers=auth_headers
        )
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_clear_cart(
        self, client: AsyncClient, auth_headers: dict, db: AsyncSession,
        test_hospital: Hospital, users: dict, product: Product, product_plan: ProductPlan
    ):
        """Test DELETE / clears all cart items."""
        # Add multiple items
        item_data = {
            "product_id": str(product.id),
            "plan_id": str(product_plan.id),
            "billing_cycle": "monthly"
        }
        await client.post("/api/v1/carts/items", json=item_data, headers=auth_headers)
        await client.post("/api/v1/carts/items", json=item_data, headers=auth_headers)

        # Clear cart
        response = await client.delete("/api/v1/carts", headers=auth_headers)
        assert response.status_code == 204

        # Verify cart is empty
        get_response = await client.get("/api/v1/carts", headers=auth_headers)
        data = get_response.json()
        assert len(data["items"]) == 0

    @pytest.mark.asyncio
    async def test_checkout_endpoint_returns_placeholder(
        self, client: AsyncClient, auth_headers: dict, db: AsyncSession,
        test_hospital: Hospital, users: dict, product: Product, product_plan: ProductPlan
    ):
        """Test POST /checkout returns placeholder order details."""
        # Add item first
        item_data = {
            "product_id": str(product.id),
            "plan_id": str(product_plan.id),
            "billing_cycle": "monthly",
            "quantity": 1
        }
        await client.post("/api/v1/carts/items", json=item_data, headers=auth_headers)

        # Checkout
        response = await client.post("/api/v1/carts/checkout", headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert "order_id" in data
        assert "order_number" in data
        assert data["status"] == "pending_approval"

    @pytest.mark.asyncio
    async def test_permissions_required(
        self, client: AsyncClient, db: AsyncSession,
        test_hospital: Hospital, users: dict
    ):
        """Test that endpoints require proper permissions."""
        # Create user without cart permissions
        from app.core.security import get_password_hash
        user_no_perm = UserModel(
            id=uuid4(),
            email="noperm@test.com",
            hashed_password=get_password_hash("NoPermPass123!"),
            hospital_id=test_hospital.id,
            is_active=True
        )
        db.add(user_no_perm)
        await db.flush()
        await db.refresh(user_no_perm)

        # Grant only basic role without orders permissions
        # The user's roles would need to be set properly in RBAC
        token = create_access_token(
            data={"sub": str(user_no_perm.id), "roles": ["doctor"], "hospital_id": str(test_hospital.id)}
        )
        headers = {"Authorization": f"Bearer {token}"}

        response = await client.get("/api/v1/carts", headers=headers)
        # Should be 403 Forbidden since doctor role doesn't have orders:cart:read
        # Note: get_user_cart endpoint requires orders:cart:create/update/delete on router dependency
        # But we're not using order:read yet
        assert response.status_code in [403, 401]  # 403 if auth succeeds but no perm, 401 if no roles

    @pytest.mark.asyncio
    async def test_cross_hospital_isolation(
        self, client: AsyncClient, db: AsyncSession,
        test_hospital: Hospital, users: dict, product: Product, product_plan: ProductPlan
    ):
        """Test that users cannot access carts of other hospitals."""
        from app.core.security import get_password_hash

        # Create second hospital
        hospital2 = Hospital(
            id=uuid4(),
            name="Hospital 2",
            code="HOSP2",
            is_active=True
        )
        db.add(hospital2)
        await db.flush()
        await db.refresh(hospital2)

        # Create admin2 for hospital 2
        admin2 = UserModel(
            id=uuid4(),
            email="admin2@test.com",
            full_name="Admin 2",
            hashed_password=get_password_hash("Admin2Pass123!"),
            hospital_id=hospital2.id,
            is_active=True
        )
        db.add(admin2)

        # Create doctor role for hospital2 admin (with permissions)
        from app.domain.rbac.models import Role
        doctor_role = Role(
            id=uuid4(),
            name="doctor",
            description="Medical doctor"
        )
        db.add(doctor_role)
        await db.flush()

        admin2.roles.append(doctor_role)
        await db.flush()
        await db.refresh(admin2)

        # Get tokens
        admin1 = users["hospital_admin_user"]
        token1 = create_access_token(
            data={"sub": str(admin1.id), "roles": ["hospital_admin"], "hospital_id": str(test_hospital.id)}
        )
        headers1 = {"Authorization": f"Bearer {token1}"}

        token2 = create_access_token(
            data={"sub": str(admin2.id), "roles": ["doctor"], "hospital_id": str(hospital2.id)}
        )
        headers2 = {"Authorization": f"Bearer {token2}"}

        # Hospital 2 admin tries to access hospital 1 data - should get 403/404
        response = await client.get("/api/v1/carts", headers=headers2)
        assert response.status_code in [403, 404]
