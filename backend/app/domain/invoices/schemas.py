"""
Invoices Domain Pydantic Schemas
Request/response validation and data transfer objects for invoice and payment management.
"""
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


# ========== Invoice Schemas ==========

class InvoiceBase(BaseModel):
    """Base schema for invoice data."""
    order_id: UUID = Field(..., description="Order UUID")
    billing_name: Optional[str] = Field(None, max_length=255)
    billing_email: Optional[str] = Field(None, max_length=255)
    billing_address: Optional[str] = Field(None)
    tax_id: Optional[str] = Field(None, max_length=50)


class InvoiceCreate(BaseModel):
    """Schema for creating an invoice from an order."""
    order_id: UUID = Field(..., description="Order UUID to create invoice for")
    due_days: int = Field(30, ge=1, le=365, description="Days until due date (default 30)")
    send_immediately: bool = Field(False, description="Send invoice to customer email upon creation")

    model_config = ConfigDict(from_attributes=True)


class InvoiceUpdate(BaseModel):
    """Schema for updating invoice metadata."""
    billing_name: Optional[str] = Field(None, max_length=255)
    billing_email: Optional[str] = Field(None, max_length=255)
    billing_address: Optional[str] = Field(None)
    tax_id: Optional[str] = Field(None, max_length=50)
    due_date: Optional[datetime] = Field(None, description="Override due date")

    model_config = ConfigDict(from_attributes=True)


class InvoiceResponse(BaseModel):
    """Schema for full invoice response."""
    id: UUID = Field(..., description="Invoice UUID")
    invoice_number: str = Field(..., description="Unique invoice number")
    order_id: UUID = Field(..., description="Order UUID")
    hospital_id: UUID = Field(..., description="Hospital/tenant UUID")
    status: str = Field(..., description="Invoice status: drafted, sent, paid, overdue, void")
    subtotal: Decimal = Field(..., description="Invoice subtotal")
    tax_amount: Decimal = Field(..., description="Tax amount")
    discount_amount: Decimal = Field(..., description="Discount amount")
    total_amount: Decimal = Field(..., description="Total invoice amount")
    currency: str = Field(..., description="Currency code (IDR)")
    billing_name: Optional[str] = Field(None)
    billing_email: Optional[str] = Field(None)
    billing_address: Optional[str] = Field(None)
    tax_id: Optional[str] = Field(None)
    issue_date: datetime = Field(..., description="Invoice issue date")
    due_date: datetime = Field(..., description="Payment due date")
    paid_date: Optional[datetime] = Field(None)
    payment_method: Optional[str] = Field(None)
    payment_reference: Optional[str] = Field(None)
    qr_code_data: Optional[str] = Field(None, description="QR code for payment verification")
    pdf_url: Optional[str] = Field(None, description="URL to downloadable PDF")
    is_overdue: bool = Field(..., description="Whether invoice is overdue")
    balance_due: Decimal = Field(..., description="Remaining balance after payments")
    created_by: Optional[UUID] = Field(None)
    sent_by: Optional[UUID] = Field(None)
    sent_at: Optional[datetime] = Field(None)
    voided_by: Optional[UUID] = Field(None)
    voided_at: Optional[datetime] = Field(None)
    void_reason: Optional[str] = Field(None)
    created_at: datetime = Field(..., description="Invoice creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class InvoiceListResponse(BaseModel):
    """Paginated invoice list response."""
    data: List[InvoiceResponse] = Field(..., description="List of invoices")
    total: int = Field(..., ge=0, description="Total count")
    page: int = Field(..., ge=1, description="Current page")
    size: int = Field(..., ge=1, description="Page size")
    total_pages: int = Field(..., ge=0, description="Total pages")

    model_config = ConfigDict(from_attributes=True)


class InvoiceSend(BaseModel):
    """Schema for sending an invoice."""
    recipient_email: Optional[str] = Field(None, description="Override billing email")
    message: Optional[str] = Field(None, max_length=1000, description="Custom message to recipient")

    model_config = ConfigDict(from_attributes=True)


class InvoiceVoid(BaseModel):
    """Schema for voiding an invoice."""
    reason: str = Field(..., max_length=500, description="Reason for voiding")

    model_config = ConfigDict(from_attributes=True)


# ========== Payment Schemas ==========

class PaymentBase(BaseModel):
    """Base schema for payment data."""
    invoice_id: UUID = Field(..., description="Invoice UUID")
    amount: Decimal = Field(..., ge=0, description="Payment amount")
    payment_method: str = Field(..., description="Payment method")
    payment_reference: Optional[str] = Field(None, max_length=100, description="Payment reference/transaction ID")


class PaymentCreate(PaymentBase):
    """Schema for creating a payment record."""
    evidence: Optional[Dict[str, Any]] = Field(None, description="Payment evidence (receipt, bank transfer proof, etc.)")

    model_config = ConfigDict(from_attributes=True)


class PaymentUpdate(BaseModel):
    """Schema for updating payment verification status."""
    status: str = Field(..., description="Payment status: pending, verified, failed, disputed")
    evidence: Optional[Dict[str, Any]] = Field(None, description="Updated evidence")
    notes: Optional[str] = Field(None, max_length=1000, description="Verification notes")

    model_config = ConfigDict(from_attributes=True)


class PaymentResponse(BaseModel):
    """Schema for payment response."""
    id: UUID = Field(..., description="Payment UUID")
    invoice_id: UUID = Field(..., description="Invoice UUID")
    hospital_id: UUID = Field(..., description="Hospital/tenant UUID")
    amount: Decimal = Field(..., description="Payment amount")
    currency: str = Field(..., description="Currency code")
    payment_method: str = Field(..., description="Payment method")
    payment_reference: Optional[str] = Field(None, description="Payment reference")
    status: str = Field(..., description="Payment verification status")
    evidence: Optional[Dict[str, Any]] = Field(None, description="Payment evidence")
    recorded_at: datetime = Field(..., description="When payment was recorded")
    verified_at: Optional[datetime] = Field(None)
    verified_by: Optional[UUID] = Field(None)
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class PaymentListResponse(BaseModel):
    """Paginated payment list response."""
    data: List[PaymentResponse] = Field(..., description="List of payments")
    total: int = Field(..., ge=0, description="Total count")
    page: int = Field(..., ge=1, description="Current page")
    size: int = Field(..., ge=1, description="Page size")
    total_pages: int = Field(..., ge=0, description="Total pages")

    model_config = ConfigDict(from_attributes=True)


class PaymentVerify(BaseModel):
    """Schema for verifying a payment."""
    status: str = Field(..., pattern="^(verified|failed|disputed)$", description="Verification outcome")
    notes: Optional[str] = Field(None, max_length=1000, description="Verification notes")
    evidence: Optional[Dict[str, Any]] = Field(None, description="Updated evidence data")

    model_config = ConfigDict(from_attributes=True)


# ========== Utility Schemas ==========

class InvoiceStats(BaseModel):
    """Invoice statistics for dashboard."""
    total_invoices: int = Field(..., ge=0)
    total_amount: Decimal = Field(..., description="Total invoice value")
    paid_amount: Decimal = Field(..., description="Total paid amount")
    overdue_amount: Decimal = Field(..., description="Overdue amount")
    overdue_count: int = Field(..., ge=0)
    average_days_to_pay: Optional[float] = Field(None, description="Average days between issue and payment")

    model_config = ConfigDict(from_attributes=True)
