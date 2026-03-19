import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base


class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)

    # Vendor identification
    code = Column(String(50), nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)

    # Contact information
    contact_name = Column(String(100), nullable=True)
    contact_email = Column(String(200), nullable=True)
    phone = Column(String(50), nullable=True)

    # Business details
    tax_id = Column(String(100), nullable=True)
    payment_terms = Column(Text, nullable=True)
    lead_time_days = Column(Integer, default=0, nullable=True)
    address = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    # Status
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="vendors")
    item_vendors = relationship("ItemVendor", back_populates="vendor", cascade="all, delete-orphan")
