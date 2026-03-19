import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Integer, Text, Numeric
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base, JSONB
from sqlalchemy.orm import relationship
from typing import TYPE_CHECKING

# Type hints for relationships (avoid circular imports)
if TYPE_CHECKING:
    from app.domain.invoices.models import Invoice, Payment
    from app.domain.orders.models import Order
    from app.core.webhooks.models import WebhookEvent
    from app.domain.integration.models import APIKey, WebhookConfig
    from app.domain.rbac.models import HospitalSubscription

class Tenant(Base):
    __tablename__ = "tenants"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Basic Info
    name = Column(String(255), nullable=False, unique=True)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(Text, nullable=True)

    # Tenant Type - discriminates between hospital, clinic, private_practice, specialty_center
    tenant_type = Column(String(50), nullable=False, default='hospital', index=True)
    
    # Contact Info
    address = Column(String(500), nullable=True)
    city = Column(String(100), nullable=True)
    province = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=True)
    country = Column(String(100), default='Indonesia', nullable=False)
    
    # Contact Numbers
    phone = Column(String(50), nullable=True)
    fax = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    website = Column(String(255), nullable=True)
    emergency_phone = Column(String(50), nullable=True)

    # Tenant-Specific Fields (conditional based on tenant_type)
    # For hospitals: bed_capacity, accreditation are relevant
    # For clinics/private_practice: these fields may be NULL
    bed_capacity = Column(Integer, nullable=True)  # Only for hospitals/tenant_type='hospital'
    bed_occupied = Column(Integer, nullable=True)  # Only for hospitals
    accreditation = Column(String(50), nullable=True)  # A, B, C, etc. (hospital-specific)
    accreditation_expiry = Column(DateTime(timezone=True), nullable=True)  # hospital-specific

    # Legacy field - deprecated in favor of tenant_type
    # Kept for backward compatibility, may contain: general, specialty, emergency
    hospital_type = Column(String(50), nullable=True)
    
    # Business Info
    tax_id = Column(String(50), nullable=True)  # NPWP
    business_license = Column(String(100), nullable=True)  # SIUP/NIB
    license_expiry = Column(DateTime(timezone=True), nullable=True)
    
    # Location Coordinates
    latitude = Column(Numeric(10, 8), nullable=True)
    longitude = Column(Numeric(11, 8), nullable=True)
    
    # Operating Hours
    operating_hours = Column(String(100), nullable=True)  # 24/7 or specific hours
    timezone = Column(String(50), default='Asia/Jakarta', nullable=False)
    
    # Settings
    is_active = Column(Boolean, default=True, nullable=False)
    is_primary = Column(Boolean, default=False, nullable=False)  # Main hospital in system
    
    # Features/Modules - JSONB for SaaS multi-tenant
    # Format: {"billing": true, "pharmacy": false, "lab": true, ...}
    # licensed_products: array of product codes that this hospital has licensed
    features = Column(JSONB, nullable=True)
    
    # Metadata
    logo_url = Column(String(500), nullable=True)
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    subscriptions = relationship("HospitalSubscription", foreign_keys="HospitalSubscription.tenant_id", cascade="all, delete-orphan")
    departments = relationship("Department", back_populates="tenant", cascade="all, delete-orphan")
    rooms = relationship("Room", back_populates="tenant", cascade="all, delete-orphan")
    tariffs = relationship("Tariff", back_populates="tenant", cascade="all, delete-orphan")
    patients = relationship("Patient", back_populates="tenant", cascade="all, delete-orphan")
    staff = relationship("Staff", back_populates="tenant", cascade="all, delete-orphan")
    categories = relationship("Category", back_populates="tenant", cascade="all, delete-orphan")
    items = relationship("Item", back_populates="tenant", cascade="all, delete-orphan")
    licenses = relationship("License", back_populates="tenant", cascade="all, delete-orphan")
    vendors = relationship("Vendor", back_populates="tenant", cascade="all, delete-orphan")
    carts = relationship("Cart", back_populates="tenant", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="tenant", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="tenant", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="tenant", cascade="all, delete-orphan")
    webhook_events = relationship("WebhookEvent", back_populates="tenant", cascade="all, delete-orphan")
    webhook_configs = relationship("WebhookConfig", back_populates="tenant", cascade="all, delete-orphan")
    api_keys = relationship("APIKey", back_populates="tenant", cascade="all, delete-orphan")

# Backward compatibility alias - Hospital is now Tenant
Hospital = Tenant
