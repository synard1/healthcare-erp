import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

class ShiftBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    start_time: datetime.time = Field(..., description="Start time in HH:MM format")
    end_time: datetime.time = Field(..., description="End time in HH:MM format")
    is_night_shift: bool = False
    is_active: bool = True

class ShiftCreate(ShiftBase):
    pass

class ShiftUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    start_time: Optional[datetime.time] = None
    end_time: Optional[datetime.time] = None
    is_night_shift: Optional[bool] = None
    is_active: Optional[bool] = None

class ShiftResponse(ShiftBase):
    id: str  # UUID as string

    model_config = ConfigDict(from_attributes=True)
