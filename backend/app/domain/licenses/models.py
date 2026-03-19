"""
Licenses Domain Models
SQLAlchemy models for license management and seat assignments.
"""

import uuid
from datetime import datetime, date, timezone
from sqlalchemy import Column, String, Boolean, Integer, Text, Date, DateTime, ForeignKey, Numeric, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base


class License(Base):
    """License model for product subscription and seat management."""
    __tablename__ = "licenses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("product_plans.id", ondelete="RESTRICT"), nullable=False)

    status = Column(String(20), nullable=False, default='active', index=True)
    start_date = Column(Date, nullable=False, default=date.today)
    expiration_date = Column(Date, nullable=True)
    seat_capacity = Column(Integer, nullable=True)  # NULL = unlimited
    seat_usage_count = Column(Integer, nullable=False, default=0)

    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    assigned_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    version = Column(Integer, nullable=False, default=1, index=True)

    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="licenses")
    product = relationship("Product", back_populates="licenses")
    plan = relationship("ProductPlan", back_populates="licenses")
    assigned_by_user = relationship("User", foreign_keys=[assigned_by])
    seat_assignments = relationship("SeatAssignment", back_populates="license", cascade="all, delete-orphan")
    order_items = relationship("OrderItem", back_populates="license")

    # Table constraints
    __table_args__ = (
        UniqueConstraint('tenant_id', 'product_id', name='uq_license_tenant_product'),
        CheckConstraint('seat_capacity IS NULL OR seat_usage_count <= seat_capacity', name='chk_seat_capacity'),
        # Indexes for common query patterns
        # (hospital_id, status) for listing active licenses per hospital
        # (product_id) for product-centric queries
    )

    def __repr__(self) -> str:
        return f"<License(id={self.id}, hospital_id={self.hospital_id}, product_id={self.product_id}, status={self.status})>"


class SeatAssignment(Base):
    """Seat assignment model tracking which users have access to a license."""
    __tablename__ = "seat_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    license_id = Column(UUID(as_uuid=True), ForeignKey("licenses.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    assigned_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True, index=True)
    version = Column(Integer, nullable=False, default=1)

    # Relationships
    license = relationship("License", back_populates="seat_assignments")
    user = relationship("User", foreign_keys=[user_id])
    assigner = relationship("User", foreign_keys=[assigned_by])

    __table_args__ = (
        UniqueConstraint('license_id', 'user_id', name='uq_seat_license_user'),
        # Partial unique index for (license_id, user_id) where revoked_at IS NULL
        # Created via migration to enforce only active assignments
    )

    def __repr__(self) -> str:
        return f"<SeatAssignment(id={self.id}, license_id={self.license_id}, user_id={self.user_id})>"

    @property
    def is_active(self) -> bool:
        """Check if seat assignment is currently active (not revoked)."""
        return self.revoked_at is None
