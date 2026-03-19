import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Time, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base

class Shift(Base):
    __tablename__ = "shifts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False, index=True)  # e.g., "Pagi", "Sore", "Malam"
    start_time = Column(Time, nullable=False)  # e.g., 08:00
    end_time = Column(Time, nullable=False)  # e.g., 16:00
    is_night_shift = Column(Boolean, default=False, nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    # Note: Global shift definitions, not per-hospital (no hospital_id)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    staff_assignments = relationship("StaffShift", back_populates="shift", cascade="all, delete-orphan")
