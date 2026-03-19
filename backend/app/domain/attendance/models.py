import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Date, Time, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base

class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    staff_id = Column(UUID(as_uuid=True), ForeignKey("staff.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)  # attendance date
    check_in = Column(Time, nullable=True)  # time only, or could be DateTime if needed
    check_out = Column(Time, nullable=True)  # time only
    status = Column(String(20), nullable=False, index=True)  # present, absent, late, leave, sick
    notes = Column(Text, nullable=True)  # reason for leave, sick, etc.
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    staff = relationship("Staff", back_populates="attendances")

    # Unique constraint: one attendance record per staff per date
    __table_args__ = (
        # Note: SQLAlchemy will handle this differently; for now we rely on application logic or add later
    )
