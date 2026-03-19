"""
Shopping Cart Domain Models
SQLAlchemy models for cart persistence and item management.
"""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Numeric, Text, Boolean, Index, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base, JSONB
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.domain.rbac.models import Product, ProductPlan
    from app.domain.tenants.models import Tenant
    from app.domain.users.models import User


class Cart(Base):
    """Shopping cart model for storing product selections before checkout."""
    __tablename__ = "carts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    session_token = Column(String(255), nullable=True, index=True)
    cart_metadata = Column("metadata", JSONB, nullable=True)  # Renamed to avoid SQLAlchemy reserved word  # metadata field will use JSONB type

    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="carts")
    user = relationship("User", back_populates="carts")
    items = relationship("CartItem", back_populates="cart", cascade="all, delete-orphan")

    __table_args__ = (
        # Ensure each active user/session has at most one active cart per hospital
        # Enforced at application level; here we index common query patterns
        Index('idx_carts_tenant_created', 'tenant_id', 'created_at'),
        Index('idx_carts_user', 'user_id'),
        Index('idx_carts_session', 'session_token'),
    )

    def __repr__(self) -> str:
        return f"<Cart(id={self.id}, hospital_id={self.hospital_id}, user_id={self.user_id})>"


class CartItem(Base):
    """Cart item representing a product + plan selection with quantity."""
    __tablename__ = "cart_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cart_id = Column(UUID(as_uuid=True), ForeignKey("carts.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("product_plans.id", ondelete="RESTRICT"), nullable=False)
    billing_cycle = Column(String(20), nullable=False)  # monthly, yearly, one-time
    quantity = Column(Integer, nullable=False, default=1)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    cart = relationship("Cart", back_populates="items")
    product = relationship("Product", back_populates="cart_items")
    plan = relationship("ProductPlan", back_populates="cart_items")

    __table_args__ = (
        # Each product+plan+billing_cycle combination unique within a cart
        UniqueConstraint('cart_id', 'product_id', 'plan_id', 'billing_cycle', name='uq_cart_item_unique'),
        CheckConstraint('quantity > 0', name='chk_cart_item_quantity_positive'),
        Index('idx_cart_item_product', 'product_id'),
        Index('idx_cart_item_plan', 'plan_id'),
    )

    def __repr__(self) -> str:
        return f"<CartItem(id={self.id}, cart_id={self.cart_id}, product_id={self.product_id}, quantity={self.quantity})>"

    @property
    def unit_price(self) -> Decimal:
        """Get the price per unit based on the selected plan and billing cycle."""
        if self.plan:
            # Determine which price field to use based on billing_cycle
            if self.billing_cycle == 'monthly':
                return self.plan.price_monthly or Decimal('0.00')
            elif self.billing_cycle == 'yearly':
                return self.plan.price_yearly or Decimal('0.00')
            elif self.billing_cycle == 'one-time':
                return self.plan.price_one_time or Decimal('0.00')
            else:
                # Default to monthly if unknown
                return self.plan.price_monthly or Decimal('0.00')
        return Decimal('0.00')

    @property
    def total_price(self) -> Decimal:
        """Calculate total price for this cart item."""
        return self.unit_price * self.quantity
