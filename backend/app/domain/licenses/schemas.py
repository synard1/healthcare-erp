"""
Pydantic schemas for License and Seat Assignment management.
Provides request/response validation for license endpoints.
"""

import uuid
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field, validator


class LicenseBase(BaseModel):
    """Base schema for license creation/updates."""
    hospital_id: uuid.UUID = Field(..., description="Hospital ID that owns the license")
    product_id: uuid.UUID = Field(..., description="Product ID being licensed")
    plan_id: uuid.UUID = Field(..., description="Product plan ID")
    start_date: date = Field(default_factory=date.today, description="License start date")
    expiration_date: Optional[date] = Field(None, description="License expiration date (null for perpetual)")
    seat_capacity: Optional[int] = Field(None, ge=0, description="Maximum number of seats (null for unlimited)")
    notes: Optional[str] = Field(None, max_length=1000, description="Admin notes")


class LicenseCreate(LicenseBase):
    """Schema for creating a new license."""
    pass


class LicenseUpdate(BaseModel):
    """Schema for updating an existing license."""
    status: Optional[str] = Field(None, description="License status: active, suspended, revoked, expired")
    expiration_date: Optional[date] = Field(None, description="License expiration date")
    seat_capacity: Optional[int] = Field(None, ge=0, description="Maximum number of seats")
    notes: Optional[str] = Field(None, max_length=1000, description="Admin notes")

    @validator('status')
    def validate_status(cls, v):
        allowed = ['active', 'suspended', 'revoked', 'expired']
        if v and v not in allowed:
            raise ValueError(f"Status must be one of: {', '.join(allowed)}")
        return v


class ProductMini(BaseModel):
    """Minimal product representation for license response."""
    id: uuid.UUID
    name: str
    sku: Optional[str] = None

    class Config:
        from_attributes = True


class ProductPlanMini(BaseModel):
    """Minimal product plan representation for license response."""
    id: uuid.UUID
    name: str
    tier_level: int
    price_monthly: Optional[float] = None
    price_yearly: Optional[float] = None

    class Config:
        from_attributes = True


class UserMini(BaseModel):
    """Minimal user representation for seat assignment response."""
    id: uuid.UUID
    email: str
    full_name: Optional[str] = None

    class Config:
        from_attributes = True


class SeatAssignmentBase(BaseModel):
    """Base schema for seat assignment."""
    user_id: uuid.UUID = Field(..., description="User ID to assign seat to")
    reason: Optional[str] = Field(None, max_length=500, description="Reason for seat assignment")


class SeatAssignmentResponse(BaseModel):
    """Response schema for seat assignment."""
    id: uuid.UUID
    license_id: uuid.UUID
    user_id: uuid.UUID
    user: Optional[UserMini] = None
    assigned_by: Optional[uuid.UUID] = None
    assigned_at: datetime
    last_used_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    version: int

    class Config:
        from_attributes = True


class LicenseResponse(BaseModel):
    """Full license response with nested data."""
    id: uuid.UUID
    hospital_id: uuid.UUID
    product: ProductMini
    plan: ProductPlanMini
    status: str
    start_date: date
    expiration_date: Optional[date] = None
    seat_capacity: Optional[int] = None
    seat_usage_count: int
    assigned_by: Optional[uuid.UUID] = None
    assigned_at: datetime
    last_used_at: Optional[datetime] = None
    notes: Optional[str] = None
    version: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class BulkSeatAssignRequest(BaseModel):
    """Schema for bulk seat assignment."""
    user_ids: List[uuid.UUID] = Field(..., min_items=1, description="List of user IDs to assign seats to")
    reason: Optional[str] = Field(None, max_length=500, description="Reason for seat assignment")


class PaginatedResponse(BaseModel):
    """Generic paginated response envelope."""
    data: List[LicenseResponse]
    total: int
    page: int = Field(1, ge=1)
    size: int = Field(10, ge=1, le=100)
    total_pages: int

    @classmethod
    def from_list(cls, data: List, total: int, page: int, size: int):
        """Construct paginated response from list data."""
        total_pages = (total + size - 1) // size if size > 0 else 0
        return cls(
            data=data,
            total=total,
            page=page,
            size=size,
            total_pages=total_pages
        )


class LicenseListResponse(PaginatedResponse):
    """Paginated license list response."""
    data: List[LicenseResponse]
