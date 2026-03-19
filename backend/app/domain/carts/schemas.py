"""
Cart Domain Schemas
Pydantic schemas for cart operations (add, update, response).
"""

from typing import Optional, List
from uuid import UUID
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict


class CartItemBase(BaseModel):
    """Base schema for cart item operations."""
    product_id: UUID = Field(..., description="ID of the product to add")
    plan_id: UUID = Field(..., description="ID of the product plan")
    billing_cycle: str = Field(..., description="Billing cycle: monthly, yearly, or one-time",
                               pattern=r'^(monthly|yearly|one-time)$')
    quantity: int = Field(..., ge=1, description="Quantity (must be >= 1)")
    notes: Optional[str] = Field(None, max_length=500, description="Optional notes for this item")

    model_config = ConfigDict(from_attributes=True)


class CartItemCreate(CartItemBase):
    """Schema for creating a new cart item."""
    pass


class CartItemUpdate(BaseModel):
    """Schema for updating cart item quantity and notes."""
    quantity: Optional[int] = Field(None, ge=1, description="Quantity (must be >= 1)")
    notes: Optional[str] = Field(None, max_length=500, description="Optional notes for this item")

    model_config = ConfigDict(from_attributes=True)


class CartItemResponse(BaseModel):
    """Schema for cart item response with computed prices."""
    id: UUID = Field(..., description="Cart item ID")
    cart_id: UUID = Field(..., description="Cart ID")
    product_id: UUID = Field(..., description="Product ID")
    plan_id: UUID = Field(..., description="Plan ID")
    billing_cycle: str = Field(..., description="Billing cycle")
    quantity: int = Field(..., description="Quantity")
    notes: Optional[str] = Field(None, description="Optional notes")

    # Computed fields from product/plan
    product_name: str = Field(..., description="Product name")
    plan_name: str = Field(..., description="Plan name")
    unit_price: Decimal = Field(..., description="Unit price based on billing_cycle")
    total_price: Decimal = Field(..., description="Total price = unit_price * quantity")

    created_at: Optional[str] = Field(None, description="Creation timestamp")
    updated_at: Optional[str] = Field(None, description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class CartResponse(BaseModel):
    """Schema for cart response."""
    id: UUID = Field(..., description="Cart ID")
    hospital_id: UUID = Field(..., description="Hospital ID (tenant)")
    user_id: Optional[UUID] = Field(None, description="User ID (nullable for session carts)")
    session_token: Optional[str] = Field(None, description="Session token for anonymous carts")

    items: List[CartItemResponse] = Field(default_factory=list, description="Cart items")
    total_amount: Decimal = Field(..., description="Total cart amount (sum of all item totals)")
    created_at: Optional[str] = Field(None, description="Cart creation timestamp")
    updated_at: Optional[str] = Field(None, description="Cart last update timestamp")

    # Metadata (from cart_metadata)
    metadata: Optional[dict] = Field(None, description="Additional cart metadata")

    model_config = ConfigDict(from_attributes=True)


class CartItemDuplicateCheck(BaseModel):
    """Schema for duplicate cart item check result."""
    exists: bool = Field(..., description="Whether duplicate item exists")
    item_id: Optional[UUID] = Field(None, description="ID of existing duplicate item if exists")

    model_config = ConfigDict(from_attributes=True)
