"""
Invoices Domain Models
SQLAlchemy models for invoice generation, tracking, and PDF storage.
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Numeric, Text, Boolean, JSON, Index, UniqueConstraint, CheckConstraint, LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.domain.tenants.models import Tenant
    from app.domain.users.models import User
    from app.domain.orders.models import Order, OrderItem


class Invoice(Base):
    """Invoice model storing generated invoice data and PDF."""
    __tablename__ = "invoices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)

    # Invoice status: drafted, sent, paid, overdue, void
    status = Column(String(20), nullable=False, default='drafted', index=True)

    # Financials
    subtotal = Column(Numeric(12, 2), nullable=False)
    tax_amount = Column(Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    discount_amount = Column(Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    total_amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), nullable=False, default='IDR')

    # Billing details (snapshot from order)
    billing_name = Column(String(255), nullable=True)
    billing_email = Column(String(255), nullable=True)
    billing_address = Column(Text, nullable=True)
    tax_id = Column(String(50), nullable=True)

    # Invoice dates
    issue_date = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    due_date = Column(DateTime(timezone=True), nullable=False)
    paid_date = Column(DateTime(timezone=True), nullable=True)

    # Payment tracking
    payment_method = Column(String(50), nullable=True)
    payment_reference = Column(String(100), nullable=True)

    # PDF storage (optional - can be filesystem or S3)
    pdf_data = Column(LargeBinary, nullable=True)  # Raw PDF bytes
    pdf_url = Column(String(500), nullable=True)  # External URL if stored elsewhere
    pdf_hash = Column(String(64), nullable=True)  # SHA-256 for integrity verification

    # QR code for payment verification
    qr_code_data = Column(Text, nullable=True)  # QR code content (e.g., payment link, banking details)

    # Audit
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    sent_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    voided_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    voided_at = Column(DateTime(timezone=True), nullable=True)
    void_reason = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="invoices")
    order = relationship("Order", back_populates="invoice")
    created_by_user = relationship("User", foreign_keys=[created_by])
    sent_by_user = relationship("User", foreign_keys=[sent_by])
    voided_by_user = relationship("User", foreign_keys=[voided_by])
    payments = relationship("Payment", back_populates="invoice", cascade="all, delete-orphan")

    __table_args__ = (
        Index('idx_invoices_tenant_status', 'tenant_id', 'status'),
        Index('idx_invoices_issue_date', 'issue_date'),
        Index('idx_invoices_due_date', 'due_date'),
        Index('idx_invoices_status', 'status'),
        UniqueConstraint('invoice_number', name='uq_invoice_number'),
    )

    def __repr__(self) -> str:
        return f"<Invoice(id={self.id}, invoice_number={self.invoice_number}, status={self.status})>"

    @property
    def is_overdue(self) -> bool:
        """Check if invoice is overdue (due date passed and not paid/voided)."""
        if self.status in ('paid', 'void'):
            return False
        return datetime.now(timezone.utc) > self.due_date if self.due_date else False

    @property
    def balance_due(self) -> Decimal:
        """Calculate remaining balance after payments."""
        if not self.payments:
            return self.total_amount
        paid = sum(p.amount for p in self.payments if p.status == 'verified')
        return max(Decimal('0.00'), self.total_amount - paid)


class Payment(Base):
    """Payment model for tracking payment evidence and verification."""
    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)

    # Payment details
    amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), nullable=False, default='IDR')
    payment_method = Column(String(50), nullable=False)  # bank_transfer, credit_card, cash, etc.
    payment_reference = Column(String(100), nullable=True, index=True)

    # Verification status: pending, verified, failed, disputed
    status = Column(String(20), nullable=False, default='pending', index=True)

    # Evidence storage (JSONB for flexibility - receipts, bank statements, etc.)
    evidence = Column(JSON, nullable=True)  # { "type": "bank_transfer", "bank": "BCA", "proof_url": "...", "notes": "..." }

    # Timestamps
    recorded_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    verified_at = Column(DateTime(timezone=True), nullable=True)
    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tenant = relationship("Tenant", back_populates="payments")
    invoice = relationship("Invoice", back_populates="payments")
    verified_by_user = relationship("User", foreign_keys=[verified_by])

    __table_args__ = (
        Index('idx_payments_invoice', 'invoice_id'),
        Index('idx_payments_status', 'status'),
        Index('idx_payments_tenant', 'tenant_id'),
        CheckConstraint('amount > 0', name='chk_payment_amount_positive'),
    )

    def __repr__(self) -> str:
        return f"<Payment(id={self.id}, invoice_id={self.invoice_id}, amount={self.amount}, status={self.status})>"
