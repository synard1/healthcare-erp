import uuid
from datetime import datetime, date
from typing import Optional, List, Any
from pydantic import BaseModel, Field, ConfigDict, EmailStr

class PatientBase(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=255)
    nik: Optional[str] = Field(None, min_length=16, max_length=20)
    birth_date: Optional[date] = None
    gender: Optional[str] = Field(None, description="male, female, other")
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=1000)
    insurance_type: Optional[str] = Field(None, max_length=100)
    insurance_number: Optional[str] = Field(None, max_length=100)
    blood_type: Optional[str] = Field(None, max_length=10)
    allergies: Optional[List[Any]] = Field(None, description="List of allergies")
    emergency_contact: Optional[dict] = Field(None, description="JSON: {name, relation, phone}")
    notes: Optional[str] = Field(None, max_length=2000)
    is_active: bool = True
    hospital_id: uuid.UUID

class PatientCreate(PatientBase):
    pass

class PatientUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    nik: Optional[str] = Field(None, min_length=16, max_length=20)
    birth_date: Optional[date] = None
    gender: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=1000)
    insurance_type: Optional[str] = Field(None, max_length=100)
    insurance_number: Optional[str] = Field(None, max_length=100)
    blood_type: Optional[str] = Field(None, max_length=10)
    allergies: Optional[List[Any]] = None
    emergency_contact: Optional[dict] = None
    notes: Optional[str] = Field(None, max_length=2000)
    is_active: Optional[bool] = None
    hospital_id: Optional[uuid.UUID] = None

class PatientResponse(PatientBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

# Gender options
GENDER_OPTIONS = [
    {"value": "male", "label": "Laki-laki"},
    {"value": "female", "label": "Perempuan"},
    {"value": "other", "label": "Lainnya"},
]

# Blood type options
BLOOD_TYPES = [
    {"value": "A+", "label": "A+"},
    {"value": "A-", "label": "A-"},
    {"value": "B+", "label": "B+"},
    {"value": "B-", "label": "B-"},
    {"value": "AB+", "label": "AB+"},
    {"value": "AB-", "label": "AB-"},
    {"value": "O+", "label": "O+"},
    {"value": "O-", "label": "O-"},
]
