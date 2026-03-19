import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Date, Text, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base

class Staff(Base):
    __tablename__ = "staff"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)  # optional link to User account
    full_name = Column(String(255), nullable=False, index=True)
    nip = Column(String(50), nullable=True, unique=True, index=True)  # employee ID/number
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    position = Column(String(100), nullable=True)
    phone = Column(String(50), nullable=True, index=True)
    email = Column(String(255), nullable=True, index=True)
    address = Column(Text, nullable=True)
    hire_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, default=1, nullable=False, index=True)  # Optimistic locking

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="staff")
    department = relationship("Department", back_populates="staff")
    user = relationship("User", back_populates="staff")
    attendances = relationship("Attendance", back_populates="staff", cascade="all, delete-orphan")
    shifts = relationship("StaffShift", back_populates="staff", cascade="all, delete-orphan")

class StaffShift(Base):
    __tablename__ = "staff_shifts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    staff_id = Column(UUID(as_uuid=True), ForeignKey("staff.id", ondelete="CASCADE"), nullable=False, index=True)
    shift_id = Column(UUID(as_uuid=True), ForeignKey("shifts.id", ondelete="CASCADE"), nullable=False, index=True)
    # Optional: effective_date range for shift assignment history
    effective_from = Column(Date, nullable=True)
    effective_until = Column(Date, nullable=True)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    staff = relationship("Staff", back_populates="shifts")
    shift = relationship("Shift", back_populates="staff_assignments")

    # Unique constraint: one staff can have one shift assignment at a time (if effective dates overlap, enforce app logic)
    __table_args__ = (
        # We'll add unique constraint via migration or keep as application logic
    )
