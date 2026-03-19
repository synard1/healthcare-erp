import uuid
from datetime import date, time, datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field, ConfigDict

class AttendanceBase(BaseModel):
    staff_id: uuid.UUID
    date: date
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    status: str = Field(..., description="present, absent, late, leave, sick")
    notes: Optional[str] = Field(None, max_length=1000)

class AttendanceCreate(AttendanceBase):
    pass

class AttendanceUpdate(BaseModel):
    staff_id: Optional[uuid.UUID] = None
    date: Optional[date] = None
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    status: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=1000)

class AttendanceResponse(AttendanceBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

# Attendance status options
ATTENDANCE_STATUSES = [
    {"value": "present", "label": "Hadir"},
    {"value": "absent", "label": "Absen"},
    {"value": "late", "label": "Terlambat"},
    {"value": "leave", "label": "Cuti"},
    {"value": "sick", "label": "Sakit"},
]
