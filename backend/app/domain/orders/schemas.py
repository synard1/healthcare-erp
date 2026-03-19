"""
Order Domain Pydantic Schemas
Request/response validation and data transfer objects for order management.
"""
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class OrderItemBase(BaseModel):
    """Base schema for order item data."""
    product_id: UUID = Field(..., description="Product UUID")
    plan_id: UUID = Field(..., description="Product plan UUID")
    billing_cycle: str = Field(..., description="Billing cycle: monthly, yearly, one-time")
    quantity: int = Field(..., ge=1, description="Quantity (must be >= 1)")


class OrderItemCreate(OrderItemBase):
    """Schema for creating order items (used internally during checkout)."""
    pass


class OrderItemResponse(OrderItemBase):
    """Schema for order item in responses."""
    id: UUID = Field(..., description="Order item UUID")
    order_id: UUID = Field(..., description="Parent order UUID")
    product_name: str = Field(..., description="Product name (snapshot)")
    plan_name: Optional[str] = Field(None, description="Plan name (snapshot)")
    sku: Optional[str] = Field(None, description="Product SKU")
    unit_price: Decimal = Field(..., description="Unit price at time of order")
    total_price: Decimal = Field(..., description="Line total (unit_price * quantity)")
    created_at: datetime = Field(..., description="Item creation timestamp")

    model_config = ConfigDict(from_attributes=True)


class OrderCreate(BaseModel):
    """Schema for order creation (checkout derives everything from cart)."""
    billing_name: Optional[str] = Field(None, max_length=255, description="Billing contact name")
    billing_email: Optional[str] = Field(None, max_length=255, description="Billing email")
    billing_address: Optional[str] = Field(None, description="Billing address")
    tax_id: Optional[str] = Field(None, max_length=50, description="Tax ID (NPWP for Indonesia)")
    order_metadata: Optional[Dict[str, Any]] = Field(None, description="Order metadata")

    model_config = ConfigDict(from_attributes=True)


class OrderUpdate(BaseModel):
    """Schema for order updates (status changes via dedicated endpoints)."""
    status: Optional[str] = Field(None, description="Order status (use dedicated endpoints)")
    billing_name: Optional[str] = Field(None, max_length=255)
    billing_email: Optional[str] = Field(None, max_length=255)
    billing_address: Optional[str] = Field(None)
    tax_id: Optional[str] = Field(None, max_length=50)
    order_metadata: Optional[Dict[str, Any]] = Field(None)

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    """Schema for full order response."""
    id: UUID = Field(..., description="Order UUID")
    order_number: str = Field(..., description="Unique order number (YYYYMMDD-NNNN)")
    hospital_id: UUID = Field(..., description="Hospital/tenant UUID")
    ordered_by: Optional[UUID] = Field(None, description="User who created the order")
    status: str = Field(..., description="Order status: pending_approval, approved, invoice_sent, payment_received, completed, rejected, cancelled")
    total_amount: Decimal = Field(..., description="Total order amount")
    currency: str = Field(..., description="Currency code (IDR)")
    billing_cycle: Optional[str] = Field(None, description="Default billing cycle")
    billing_name: Optional[str] = Field(None)
    billing_email: Optional[str] = Field(None)
    billing_address: Optional[str] = Field(None)
    tax_id: Optional[str] = Field(None)
    approved_by: Optional[UUID] = Field(None)
    approved_at: Optional[datetime] = Field(None)
    approval_notes: Optional[str] = Field(None)
    invoice_sent_at: Optional[datetime] = Field(None)
    invoice_sent_by: Optional[UUID] = Field(None)
    payment_received_at: Optional[datetime] = Field(None)
    completed_at: Optional[datetime] = Field(None)
    cancelled_by: Optional[UUID] = Field(None)
    cancelled_at: Optional[datetime] = Field(None)
    cancellation_reason: Optional[str] = Field(None)
    order_metadata: Optional[Dict[str, Any]] = Field(None)
    items: List[OrderItemResponse] = Field(..., description="Order line items")
    created_at: datetime = Field(..., description="Order creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class OrderListResponse(BaseModel):
    """Paginated order list response."""
    data: List[OrderResponse] = Field(..., description="List of orders")
    total: int = Field(..., ge=0, description="Total count of orders")
    page: int = Field(..., ge=1, description="Current page number")
    size: int = Field(..., ge=1, description="Page size")
    total_pages: int = Field(..., ge=0, description="Total number of pages")

    model_config = ConfigDict(from_attributes=True)


class OrderApprove(BaseModel):
    """Schema for approving an order."""
    notes: Optional[str] = Field(None, max_length=1000, description="Approval notes")

    model_config = ConfigDict(from_attributes=True)


class OrderReject(BaseModel):
    """Schema for rejecting an order."""
    reason: str = Field(..., max_length=1000, description="Rejection reason (required)")

    model_config = ConfigDict(from_attributes=True)


class OrderCancel(BaseModel):
    """Schema for cancelling an order."""
    reason: Optional[str] = Field(None, max_length=500, description="Cancellation reason (optional)")

    model_config = ConfigDict(from_attributes=True)


class OrderMarkInvoiceSent(BaseModel):
    """Schema for marking an order as invoice_sent."""
    invoice_number: str = Field(..., max_length=100, description="Invoice number (must be unique)")

    model_config = ConfigDict(from_attributes=True)


class OrderMarkPaymentReceived(BaseModel):
    """Schema for marking payment as received."""
    payment_method: Optional[str] = Field(None, max_length=50, description="Payment method (bank transfer, credit card, etc.)")
    payment_reference: Optional[str] = Field(None, max_length=100, description="Payment reference or transaction ID")

    model_config = ConfigDict(from_attributes=True)
