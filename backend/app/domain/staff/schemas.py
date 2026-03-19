import uuid
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict, EmailStr

class StaffBase(BaseModel):
    user_id: Optional[uuid.UUID] = None
    full_name: str = Field(..., min_length=1, max_length=255)
    nip: Optional[str] = Field(None, min_length=1, max_length=50)
    department_id: Optional[uuid.UUID] = None
    position: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=1000)
    hire_date: Optional[date] = None
    is_active: bool = True
    hospital_id: uuid.UUID

class StaffCreate(StaffBase):
    pass

class StaffUpdate(BaseModel):
    user_id: Optional[uuid.UUID] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    nip: Optional[str] = Field(None, min_length=1, max_length=50)
    department_id: Optional[uuid.UUID] = None
    position: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=1000)
    hire_date: Optional[date] = None
    is_active: Optional[bool] = None
    hospital_id: Optional[uuid.UUID] = None

class StaffResponse(StaffBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
