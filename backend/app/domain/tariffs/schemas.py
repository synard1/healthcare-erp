import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator
from decimal import Decimal

class TariffBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    category: str = Field(..., description="consultation, procedure, medication, room, lab, radiology, surgery")
    amount: Decimal = Field(..., ge=0)
    room_type: Optional[str] = Field(None, max_length=50)
    is_active: bool = True
    hospital_id: uuid.UUID

    @field_validator('amount')
    @classmethod
    def validate_amount_precision(cls, v: Decimal) -> Decimal:
        """Ensure amount has at most 2 decimal places."""
        if v.as_tuple().exponent < -2:
            raise ValueError('Amount must have at most 2 decimal places')
        return v

class TariffCreate(TariffBase):
    pass

class TariffUpdate(BaseModel):
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    category: Optional[str] = None
    amount: Optional[Decimal] = Field(None, ge=0)
    room_type: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None
    hospital_id: Optional[uuid.UUID] = None

    @field_validator('amount')
    @classmethod
    def validate_amount_precision(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        """Ensure amount has at most 2 decimal places."""
        if v is not None and v.as_tuple().exponent < -2:
            raise ValueError('Amount must have at most 2 decimal places')
        return v

class TariffResponse(TariffBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

# Tariff categories for frontend
TARIFF_CATEGORIES = [
    {"value": "consultation", "label": "Konsultasi"},
    {"value": "procedure", "label": "Tindakan"},
    {"value": "medication", "label": "Obat & Alkes"},
    {"value": "room", "label": "Kamar & Tindakan"},
    {"value": "lab", "label": "Laboratorium"},
    {"value": "radiology", "label": "Radiologi"},
    {"value": "surgery", "label": "Operasi"},
    {"value": "package", "label": "Paket"},
]
