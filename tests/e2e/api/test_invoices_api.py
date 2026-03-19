"""
Invoices API Tests
Tests for invoice generation, retrieval, and download endpoints.
"""

import uuid
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.domain.users.models import User as UserModel
from app.domain.tenants.models import Hospital
from app.domain.orders.models import Order
from app.domain.invoices.models import Invoice
from app.domain.rbac.models import Product, ProductPlan, Role as RBACRole
from app.core.security import get_password_hash, create_access_token


class TestInvoicesAPI:
    """Invoice API tests."""

    @pytest.mark.asyncio
    async def test_403_without_permission(
        self,
        async_client: AsyncClient,
        test_hospital: Hospital,
        db: AsyncSession,
        test_settings
    ):
        """Test that missing invoices:read permission returns 403."""
        # Get nurse role (which lacks invoices:read)
        result = await db.execute(select(RBACRole).where(RBACRole.name == "nurse"))
        nurse_role = result.scalar_one_or_none()
        if not nurse_role:
            pytest.skip("Nurse role not found")

        # Create user with nurse role
        user = UserModel(
            id=uuid.uuid4(),
            email="noinv@test.com",
            full_name="No Inv User",
            hashed_password=get_password_hash("Pass123!"),
            hospital_id=test_hospital.id,
            is_active=True
        )
        user.roles.append(nurse_role)  # This should work because nurse_role is already in session
        db.add(user)
        await db.flush()

        token = create_access_token(
            subject=str(user.id),
            hospital_id=str(user.hospital_id),
            roles=["nurse"],
            permissions=[]
        )

        response = await async_client.get(
            "/api/v1/invoices/invoices/",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_list_invoices_empty(
        self,
        async_client: AsyncClient,
        test_hospital: Hospital,
        db: AsyncSession,
        roles: dict,
        test_settings
    ):
        """Test listing invoices returns empty list when none exist."""
        # Create hospital admin user directly
        hospital_admin_role = roles.get("hospital_admin")
        if not hospital_admin_role:
            pytest.skip("hospital_admin role not available")

        user = UserModel(
            id=uuid.uuid4(),
            email="list.inv@test.com",
            full_name="List Inv User",
            hashed_password=get_password_hash("ListPass123!"),
            hospital_id=test_hospital.id,
            is_active=True
        )
        db.add(user)
        await db.flush()
        user.roles.append(hospital_admin_role)
        await db.flush()

        # Generate token with invoices:read permission
        token = create_access_token(
            subject=str(user.id),
            hospital_id=str(user.hospital_id),
            roles=["hospital_admin"],
            permissions=["invoices:read"]
        )

        response = await async_client.get(
            "/api/v1/invoices/invoices/",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["data"] == []

    @pytest.mark.asyncio
    async def test_generate_invoice_success(
        self,
        async_client: AsyncClient,
        test_hospital: Hospital,
        db: AsyncSession,
        roles: dict,
        test_settings
    ):
        """Test invoice generation for approved order."""
        from app.domain.carts.services import cart_service
        from app.domain.orders.services import order_service

        # Get product and plan
        product_result = await db.execute(select(Product).limit(1))
        product = product_result.scalar_one_or_none()
        if not product:
            pytest.skip("No products available")

        plan_result = await db.execute(select(ProductPlan).where(ProductPlan.product_id == product.id).limit(1))
        plan = plan_result.scalar_one_or_none()
        if not plan:
            pytest.skip("No product plans available")

        # Get/create superadmin for approval
        result = await db.execute(select(RBACRole).where(RBACRole.name == "superadmin"))
        superadmin_role = result.scalar_one_or_none()

        if not superadmin_role:
            pytest.skip("Superadmin role not found")

        superadmin_user = UserModel(
            id=uuid.uuid4(),
            email="testsuperadmin@test.com",
            full_name="Test Superadmin",
            hashed_password=get_password_hash("SuperPass123!"),
            hospital_id=test_hospital.id,
            is_active=True
        )
        db.add(superadmin_user)
        await db.flush()
        superadmin_user.roles.append(superadmin_role)
        await db.flush()

        # Create order via checkout
        cart = await cart_service.get_user_cart(
            hospital_id=test_hospital.id,
            user_id=superadmin_user.id,
            session_token=None,
            db=db
        )
        await cart_service.add_item(
            hospital_id=test_hospital.id,
            product_id=product.id,
            plan_id=plan.id,
            db=db,
            user_id=superadmin_user.id,
            session_token=None,
            billing_cycle="monthly",
            quantity=1
        )
        order = await order_service.checkout(
            hospital_id=test_hospital.id,
            user_id=superadmin_user.id,
            db=db
        )

        # Approve order
        order = await order_service.approve_order(
            order_id=order.id,
            approver_id=superadmin_user.id,
            notes="Test approval",
            db=db
        )
        await db.commit()
        await db.refresh(order)

        # Generate invoice as superadmin with orders:invoice permission
        token = create_access_token(
            subject=str(superadmin_user.id),
            hospital_id=str(superadmin_user.hospital_id),
            roles=["superadmin"],
            permissions=["orders:invoice", "invoices:read"]
        )

        response = await async_client.post(
            f"/api/v1/invoices/invoices/{order.id}/generate",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Verify invoice number format YYYYMMDD-NNNN
        parts = data["invoice_number"].split("-")
        assert len(parts) == 2
        assert len(parts[0]) == 8  # YYYYMMDD
        assert len(parts[1]) == 4  # NNNN
        assert data["pdf_size"] > 0
        assert data["order_id"] == str(order.id)
        assert data["hospital_id"] == str(test_hospital.id)
