import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Date, Text, JSON, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base, JSONB
from sqlalchemy.orm import relationship

class Patient(Base):
    __tablename__ = "patients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name = Column(String(255), nullable=False, index=True)
    nik = Column(String(20), nullable=True, unique=True, index=True)  # Indonesian national ID
    birth_date = Column(Date, nullable=True)
    gender = Column(String(20), nullable=True)  # male, female, other
    phone = Column(String(50), nullable=True, index=True)
    email = Column(String(255), nullable=True, index=True)
    address = Column(Text, nullable=True)
    insurance_type = Column(String(100), nullable=True)  # bpjs, private, self-pay, etc.
    insurance_number = Column(String(100), nullable=True, index=True)
    blood_type = Column(String(10), nullable=True)  # A+, A-, B+, B-, AB+, AB-, O+, O-
    allergies = Column(JSONB, nullable=True)  # list of allergies
    emergency_contact = Column(Text, nullable=True)  # JSON: {name, relation, phone}
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, default=1, nullable=False, index=True)  # Optimistic locking

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="patients")
