import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

class RoomBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    room_type: str = Field(..., description="building, floor, consultation, examination, treatment, ward, etc.")
    capacity: Optional[int] = Field(None, ge=1)
    location: Optional[str] = Field(None, max_length=255)
    parent_id: Optional[uuid.UUID] = None
    department_id: Optional[uuid.UUID] = None
    is_active: bool = True
    hospital_id: uuid.UUID

class RoomCreate(RoomBase):
    pass

class RoomUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    room_type: Optional[str] = None
    capacity: Optional[int] = Field(None, ge=1)
    location: Optional[str] = Field(None, max_length=255)
    parent_id: Optional[uuid.UUID] = None
    department_id: Optional[uuid.UUID] = None
    is_active: Optional[bool] = None
    hospital_id: Optional[uuid.UUID] = None
    version: Optional[int] = None  # For optimistic locking

class RoomResponse(RoomBase):
    id: uuid.UUID
    version: int
    path: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

# Room type options for frontend
ROOM_TYPES = [
    {"value": "consultation", "label": "Konsultasi"},
    {"value": "examination", "label": "Pemeriksaan"},
    {"value": "treatment", "label": "Perawatan"},
    {"value": "inpatient", "label": "Inap"},
    {"value": "surgery", "label": "Operasi"},
    {"value": "emergency", "label": "UGD/IGD"},
    {"value": "laboratory", "label": "Laboratorium"},
    {"value": "radiology", "label": "Radiologi"},
    # Legacy mapping from inventory location_types
    {"value": "warehouse", "label": "Gudang"},
    {"value": "ward", "label": "Ruang/Rawat"},
    {"value": "storage", "label": "Storage"},
    {"value": "department", "label": "Departemen"},
]


# Schema for syncing locations from inventory system
class InventoryLocationSync(BaseModel):
    """Schema for receiving location data from inventory system."""
    location_id: uuid.UUID
    hospital_id: uuid.UUID
    parent_location_id: Optional[uuid.UUID] = None
    location_type: str  # warehouse, ward, department, storage
    code: str
    name: str
    description: Optional[str] = None
    room: Optional[str] = None  # Maps to 'location' field in Room
    floor: Optional[int] = None  # Maps to 'capacity' or stored in metadata
    is_active: bool = True

