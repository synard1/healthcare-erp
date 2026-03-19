"""
Order Management Domain Models
SQLAlchemy models for order persistence and lifecycle management.
Matches the schema from supabase/migrations/20260309000002_add_carts_orders_invoices.sql
"""
import uuid
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Numeric, Text, JSON, Index, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base, JSONB
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.domain.tenants.models import Tenant
    from app.domain.users.models import User
    from app.domain.carts.models import CartItem
    from app.domain.rbac.models import Product, ProductPlan
    from app.domain.licenses.models import License


class Order(Base):
    """Order model storing snapshot of purchase transactions."""
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_number = Column(String(50), unique=True, nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    ordered_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    # Order status: pending_approval, approved, invoice_sent, payment_received, completed, rejected, cancelled
    status = Column(String(20), nullable=False, default='pending_approval', index=True)

    # Financial totals
    total_amount = Column(Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    currency = Column(String(3), nullable=False, default='IDR')
    billing_cycle = Column(String(20), nullable=True)  # Default billing cycle for the order

    # Approval workflow
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    approval_notes = Column(Text, nullable=True)

    # Invoice tracking
    invoice_sent_at = Column(DateTime(timezone=True), nullable=True)
    invoice_sent_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Payment tracking
    payment_received_at = Column(DateTime(timezone=True), nullable=True)

    # Completion
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Cancellation
    cancelled_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    cancellation_reason = Column(Text, nullable=True)

    # General metadata
    order_metadata = Column(JSONB, nullable=True)

    # Audit timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="orders")
    ordered_by_user = relationship("User", foreign_keys=[ordered_by], back_populates="orders_created")
    approved_by_user = relationship("User", foreign_keys=[approved_by])
    invoice_sent_by_user = relationship("User", foreign_keys=[invoice_sent_by])
    cancelled_by_user = relationship("User", foreign_keys=[cancelled_by])
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    invoice = relationship("Invoice", back_populates="order", uselist=False)

    __table_args__ = (
        Index('idx_orders_tenant_status', 'tenant_id', 'status'),
        Index('idx_orders_created', 'created_at'),
        CheckConstraint("status IN ('pending_approval', 'approved', 'invoice_sent', 'payment_received', 'completed', 'rejected', 'cancelled')", name='chk_order_status'),
    )

    def __repr__(self) -> str:
        return f"<Order(id={self.id}, order_number={self.order_number}, status={self.status})>"

    @property
    def is_escalated(self) -> bool:
        """Check if order is escalated (pending_approval > 48 hours)."""
        if self.status != 'pending_approval':
            return False
        return (datetime.now(timezone.utc) - self.created_at) > timedelta(hours=48)


class OrderItem(Base):
    """Order item representing a product/plan selection as it was at order time."""
    __tablename__ = "order_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="RESTRICT"), nullable=False)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("product_plans.id", ondelete="RESTRICT"), nullable=False)
    cart_item_id = Column(UUID(as_uuid=True), ForeignKey("cart_items.id", ondelete="SET NULL"), nullable=True)

    # Snapshot of product/plan details at order time (denormalized for historical accuracy)
    product_name = Column(String(255), nullable=False)
    plan_name = Column(String(255), nullable=True)
    sku = Column(String(50), nullable=True)

    # Pricing snapshot
    unit_price = Column(Numeric(12, 2), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    billing_cycle = Column(String(20), nullable=False)  # monthly, yearly, one-time

    # Totals
    total_price = Column(Numeric(12, 2), nullable=False)

    # Optional link to license created (if applicable)
    license_id = Column(UUID(as_uuid=True), ForeignKey("licenses.id", ondelete="SET NULL"), nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")
    plan = relationship("ProductPlan", back_populates="order_items")
    cart_item = relationship("CartItem")
    license = relationship("License", back_populates="order_items")

    __table_args__ = (
        Index('idx_order_items_order', 'order_id'),
        Index('idx_order_items_product', 'product_id'),
        Index('idx_order_items_plan', 'plan_id'),
        CheckConstraint('quantity > 0', name='chk_order_item_quantity_positive'),
        CheckConstraint('unit_price >= 0', name='chk_order_item_unit_price_non_negative'),
        CheckConstraint('total_price >= 0', name='chk_order_item_total_price_non_negative'),
        UniqueConstraint('order_id', 'product_id', 'plan_id', 'billing_cycle', name='uq_order_item_unique'),
    )

    def __repr__(self) -> str:
        return f"<OrderItem(id={self.id}, order_id={self.order_id}, product={self.product_name}, qty={self.quantity})>"
