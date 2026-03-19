"""
InvoiceService - Business logic for invoice generation and management.
Handles PDF creation with ReportLab, sequential numbering, and payment tracking.
"""
import uuid
from uuid import UUID
import logging
import hashlib
from io import BytesIO
from typing import Optional, List, Tuple, Dict, Any
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, and_
from sqlalchemy.exc import IntegrityError
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF

from app.core.exceptions import (
    EntityNotFoundException,
    ConflictException,
    ForbiddenException,
    InvalidStateTransitionException
)
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.domain.tenants.models import Hospital
from app.domain.users.models import User
from app.domain.orders.models import Order, OrderItem
from app.domain.invoices.models import Invoice
from app.domain.orders.services import order_service
from .cache import invoice_cache_service

logger = logging.getLogger(__name__)

# Cache TTLs
INVOICE_TTL = 300  # 5 minutes
INVOICES_LIST_TTL = 60  # 1 minute for list views


def _cache_key_invoice(invoice_id: str) -> str:
    """Generate cache key for a single invoice."""
    return f"invoice:{invoice_id}"


def _cache_key_invoices_list(hospital_id: str, status: Optional[str] = None) -> str:
    """Generate cache key for invoices list."""
    if status:
        return f"invoices:hospital:{hospital_id}:status:{status}"
    return f"invoices:hospital:{hospital_id}:all"


async def _invalidate_invoice_caches(invoice: "Invoice") -> None:
    """Invalidate cache entries for an invoice."""
    cache_keys = [
        _cache_key_invoice(str(invoice.id)),
        _cache_key_invoices_list(str(invoice.hospital_id)),
    ]
    if invoice.status:
        cache_keys.append(_cache_key_invoices_list(str(invoice.hospital_id), invoice.status))

    for key in cache_keys:
        try:
            await hybrid_cache_service.delete(key)
        except Exception as e:
            logger.warning(f"Failed to invalidate invoice cache key {key}: {e}")


async def _invalidate_invoices_list_caches(hospital_id: UUID) -> None:
    """Invalidate all invoices list caches for a hospital."""
    cache_keys = [
        _cache_key_invoices_list(str(hospital_id)),
        _cache_key_invoices_list(str(hospital_id), "drafted"),
        _cache_key_invoices_list(str(hospital_id), "sent"),
        _cache_key_invoices_list(str(hospital_id), "paid"),
        _cache_key_invoices_list(str(hospital_id), "overdue"),
        _cache_key_invoices_list(str(hospital_id), "void"),
    ]
    for key in cache_keys:
        try:
            await hybrid_cache_service.delete(key)
        except Exception as e:
            logger.warning(f"Failed to invalidate invoices list cache: {e}")


class InvoiceService:
    """Service for invoice generation and management."""

    def __init__(self):
        self.cache_service = hybrid_cache_service

    # ==================== INVOICE NUMBER GENERATION ====================

    def _generate_invoice_number_from_id(self, invoice_id: UUID, created_at: datetime) -> str:
        """
        Generate invoice number in format INV-YYYYMMDD-NNNN.
        Uses last 4 digits of UUID as sequence, plus date prefix.

        Args:
            invoice_id: Invoice UUID (used for deterministic sequence)
            created_at: Invoice creation timestamp

        Returns:
            Invoice number string like "INV-20260314-0042"
        """
        date_part = created_at.strftime('%Y%m%d')
        seq_part = str(invoice_id.int % 10000).zfill(4)
        return f"INV-{date_part}-{seq_part}"

    # ==================== PDF GENERATION ====================

    def _generate_qr_code(self, invoice: "Invoice", hospital: "Hospital", order: "Order") -> str:
        """
        Generate QR code payload for payment verification.

        Includes: invoice number, amount, payment instructions, verification URL.
        """
        # Build QR payload with TLV-like structure for easy parsing
        # Build payment URL using website domain if available, otherwise use a generic URL
        payment_url = None
        if hospital.website:
            # Extract domain from website (strip protocol and path)
            domain = hospital.website.replace('https://', '').replace('http://', '').split('/')[0]
            payment_url = f"https://{domain}/pay/{invoice.invoice_number}"
        else:
            # Fallback to a placeholder or constructed URL based on hospital code
            payment_url = f"https://erp.hospital/{hospital.code}/pay/{invoice.invoice_number}"

        payload = {
            "invoice_number": invoice.invoice_number,
            "order_number": order.order_number,
            "hospital_id": str(hospital.id),
            "hospital_name": hospital.name,
            "amount": str(invoice.total_amount),
            "currency": invoice.currency,
            "due_date": invoice.due_date.isoformat(),
            "payment_url": payment_url
        }
        return str(payload)

    def _create_pdf(self, invoice: "Invoice", hospital: "Hospital", order: "Order", order_items: List["OrderItem"]) -> bytes:
        """
        Generate PDF invoice using ReportLab.

        Args:
            invoice: Invoice model instance
            hospital: Hospital/tenant details
            order: Order model instance
            order_items: List of order items

        Returns:
            Raw PDF bytes
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=20*mm,
            leftMargin=20*mm,
            topMargin=20*mm,
            bottomMargin=20*mm
        )

        styles = getSampleStyleSheet()
        story = []

        # Custom styles
        header_style = ParagraphStyle(
            'Header',
            parent=styles['Heading1'],
            fontSize=14,
            spaceAfter=6,
            alignment=TA_LEFT
        )
        subheader_style = ParagraphStyle(
            'SubHeader',
            parent=styles['Normal'],
            fontSize=10,
            leading=12,
            alignment=TA_LEFT
        )
        right_style = ParagraphStyle(
            'Right',
            parent=styles['Normal'],
            alignment=TA_RIGHT
        )

        # ===== Header: Hospital Info + Invoice Title =====
        header_data = [
            [
                Paragraph(f"<b>{hospital.name}</b>", header_style),
                Paragraph("<b>INVOICE</b>", ParagraphStyle('Title', parent=styles['Heading1'], alignment=TA_RIGHT, fontSize=18))
            ],
            [
                Paragraph(hospital.address or '', subheader_style),
                Paragraph(f"<b>Invoice #:</b> {invoice.invoice_number}", right_style)
            ],
            [
                Paragraph(f"Phone: {hospital.phone or 'N/A'}", subheader_style),
                Paragraph(f"<b>Date:</b> {invoice.issue_date.strftime('%Y-%m-%d')}", right_style)
            ],
            [
                Paragraph(f"Tax ID: {hospital.tax_id or 'N/A'}", subheader_style),
                Paragraph(f"<b>Due Date:</b> {invoice.due_date.strftime('%Y-%m-%d')}", right_style)
            ],
        ]

        header_table = Table(header_data, colWidths=[doc.width/2, doc.width/2])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 15*mm))

        # ===== Bill To =====
        story.append(Paragraph("<b>Bill To:</b>", subheader_style))
        story.append(Paragraph(invoice.billing_name or 'N/A', styles['Normal']))
        if invoice.billing_address:
            for line in invoice.billing_address.split('\n'):
                story.append(Paragraph(line, styles['Normal']))
        if invoice.billing_email:
            story.append(Paragraph(invoice.billing_email, subheader_style))
        if invoice.tax_id:
            story.append(Paragraph(f"Tax ID: {invoice.tax_id}", subheader_style))
        story.append(Spacer(1, 10*mm))

        # ===== Order Info =====
        story.append(Paragraph("<b>Order Information:</b>", subheader_style))
        story.append(Paragraph(f"Order #: {order.order_number}", styles['Normal']))
        story.append(Paragraph(f"Order Date: {order.created_at.strftime('%Y-%m-%d')}", styles['Normal']))
        story.append(Spacer(1, 5*mm))

        # ===== Items Table =====
        story.append(Paragraph("<b>Items:</b>", subheader_style))
        item_data = [
            ['Product', 'Plan', 'Qty', 'Unit Price', 'Total']
        ]

        for item in order_items:
            item_data.append([
                item.product_name,
                item.plan_name or '-',
                str(item.quantity),
                f"IDR {item.unit_price:,.2f}",
                f"IDR {item.total_price:,.2f}"
            ])

        items_table = Table(item_data, colWidths=[doc.width*0.35, doc.width*0.20, doc.width*0.10, doc.width*0.15, doc.width*0.20])
        items_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4F46E5')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (0, 1), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(items_table)
        story.append(Spacer(1, 10*mm))

        # ===== Totals =====
        totals_data = [
            ['Subtotal:', f"IDR {invoice.subtotal:,.2f}"],
            ['Tax:', f"IDR {invoice.tax_amount:,.2f}"],
            ['Discount:', f"IDR {invoice.discount_amount:,.2f}"],
            ['<b>TOTAL:</b>', f"<b>IDR {invoice.total_amount:,.2f}</b>"]
        ]

        totals_table = Table(totals_data, colWidths=[doc.width*0.70, doc.width*0.30])
        totals_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 12),
            ('TOPPADDING', (0, -1), (-1, -1), 6),
        ]))
        story.append(totals_table)
        story.append(Spacer(1, 15*mm))

        # ===== Footer & QR =====
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.grey
        )

        story.append(Paragraph(f"Payment terms: Net {30} days", footer_style))
        story.append(Paragraph(f"Invoice generated on: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC", footer_style))

        # QR Code if available
        if invoice.qr_code_data:
            try:
                qr_code = qr.QrCodeWidget(invoice.qr_code_data)
                qr_drawing = Drawing(40*mm, 40*mm)
                qr_drawing.add(qr_code)
                story.append(Spacer(1, 10*mm))
                story.append(qr_drawing)
            except Exception as e:
                logger.warning(f"Failed to generate QR code: {e}")

        doc.build(story)
        buffer.seek(0)
        return buffer.read()

    # ==================== CORE OPERATIONS ====================

    async def create_invoice_from_order(
        self,
        order_id: UUID,
        hospital_id: UUID,
        user_id: UUID,
        db: AsyncSession,
        due_days: int = 30,
        send_immediately: bool = False
    ) -> "Invoice":
        """
        Create an invoice from an approved order.

        Args:
            order_id: Order UUID
            hospital_id: Hospital/tenant UUID
            user_id: User creating the invoice
            db: Database session
            due_days: Days until payment due (default 30)
            send_immediately: Whether to send invoice email upon creation

        Returns:
            Created Invoice object

        Raises:
            EntityNotFoundException: If order not found
            ConflictException: If order not approved, invoice already exists, or validation fails
        """
        # Fetch order with items (ensure it's approved)
        from sqlalchemy.orm import selectinload
        stmt = select(Order).options(selectinload(Order.items)).where(
            and_(Order.id == order_id, Order.hospital_id == hospital_id)
        )
        result = await db.execute(stmt)
        order = result.scalar_one_or_none()

        if not order:
            raise EntityNotFoundException(entity_name="Order", entity_id=order_id)

        if order.status != 'approved':
            raise ConflictException(f"Cannot create invoice for order in '{order.status}' status. Order must be approved.")

        # Check if invoice already exists
        existing = await db.get(Invoice, order_id)
        if existing:
            raise ConflictException(f"Invoice already exists for order {order.order_number}")

        # Fetch hospital
        hospital = await db.get(Hospital, hospital_id)
        if not hospital:
            raise EntityNotFoundException(entity_name="Hospital", entity_id=hospital_id)

        # Calculate totals from order items
        subtotal = Decimal('0.00')
        for item in order.items:
            subtotal += item.total_price

        # Tax and discount logic (simplified - can be extended)
        tax_amount = Decimal('0.00')
        discount_amount = Decimal('0.00')
        total_amount = subtotal + tax_amount - discount_amount

        # Create invoice record with pre-generated UUID for invoice number generation
        from uuid import uuid4
        invoice_id = uuid4()
        issue_date = datetime.now(timezone.utc)

        invoice = Invoice(
            id=invoice_id,
            order_id=order_id,
            hospital_id=hospital_id,
            status='drafted',
            subtotal=subtotal,
            tax_amount=tax_amount,
            discount_amount=discount_amount,
            total_amount=total_amount,
            currency=order.currency,
            billing_name=order.order_metadata.get('billing_name') if order.order_metadata else None,
            billing_email=order.order_metadata.get('billing_email') if order.order_metadata else None,
            billing_address=order.order_metadata.get('billing_address') if order.order_metadata else None,
            tax_id=hospital.tax_id,
            issue_date=issue_date,
            due_date=issue_date + timedelta(days=due_days),
            created_by=user_id
        )
        # Generate invoice number before flush to satisfy NOT NULL constraint
        invoice.invoice_number = self._generate_invoice_number_from_id(invoice_id, issue_date)

        db.add(invoice)
        await db.flush()
        await db.refresh(invoice)

        # Generate QR code
        invoice.qr_code_data = self._generate_qr_code(invoice, hospital, order)
        await db.flush()

        # Generate PDF
        try:
            pdf_bytes = self._create_pdf(invoice, hospital, order, order.items)
            invoice.pdf_data = pdf_bytes
            invoice.pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()
        except Exception as e:
            logger.error(f"Failed to generate PDF for invoice {invoice.id}: {e}")
            # Don't fail the transaction - PDF can be regenerated later

        await db.flush()
        await db.refresh(invoice)

        # Cache the invoice
        await invoice_cache_service.set_invoice(invoice, ttl=INVOICE_TTL)

        logger.info(
            "Invoice created from order",
            invoice_id=str(invoice.id),
            invoice_number=invoice.invoice_number,
            order_id=str(order_id),
            total=float(total_amount)
        )

        # Send email if requested (TODO: implement email service)
        if send_immediately and invoice.billing_email:
            # await email_service.send_invoice(invoice, pdf_bytes)
            pass

        return invoice

    async def send_invoice(
        self,
        invoice_id: UUID,
        hospital_id: UUID,
        user_id: UUID,
        db: AsyncSession,
        recipient_email: Optional[str] = None,
        message: Optional[str] = None
    ) -> "Invoice":
        """
        Send invoice to customer via email.

        Args:
            invoice_id: Invoice UUID
            hospital_id: Hospital/tenant UUID
            user_id: User sending the invoice
            db: Database session
            recipient_email: Override billing email
            message: Custom message

        Returns:
            Updated Invoice object

        Raises:
            EntityNotFoundException: If invoice not found
            InvalidStateTransitionException: If invoice not in drafted status
        """
        invoice = await db.get(Invoice, invoice_id)
        if not invoice or invoice.hospital_id != hospital_id:
            raise EntityNotFoundException(entity_name="Invoice", entity_id=invoice_id)

        if invoice.status != 'drafted':
            raise InvalidStateTransitionException(
                f"Cannot send invoice in '{invoice.status}' status. Must be drafted."
            )

        # Update status to sent
        invoice.status = 'sent'
        invoice.sent_by = user_id
        invoice.sent_at = datetime.now(timezone.utc)

        await db.flush()
        await db.refresh(invoice)

        # Send email (TODO: implement)
        email = recipient_email or invoice.billing_email
        if email and invoice.pdf_data:
            # await email_service.send_invoice_email(email, invoice, invoice.pdf_data, message)
            logger.info(f"Invoice {invoice.invoice_number} would be sent to {email}")
        else:
            logger.warning(f"Invoice {invoice.invoice_number} cannot be sent: missing email or PDF")

        await _invalidate_invoice_caches(invoice)
        await _invalidate_invoices_list_caches(hospital_id)

        logger.info(
            "Invoice sent",
            invoice_id=str(invoice_id),
            sent_by=str(user_id),
            recipient=email
        )

        return invoice

    async def mark_as_paid(
        self,
        invoice_id: UUID,
        hospital_id: UUID,
        payment_method: Optional[str] = None,
        payment_reference: Optional[str] = None,
        db: AsyncSession = None
    ) -> "Invoice":
        """
        Mark invoice as paid (manual reconciliation).

        This is a convenience method - preferred flow is via Payment.verify_payment().

        Args:
            invoice_id: Invoice UUID
            hospital_id: Hospital/tenant UUID
            payment_method: Payment method used
            payment_reference: Payment reference ID
            db: Database session

        Returns:
            Updated Invoice object
        """
        invoice = await db.get(Invoice, invoice_id)
        if not invoice or invoice.hospital_id != hospital_id:
            raise EntityNotFoundException(entity_name="Invoice", entity_id=invoice_id)

        invoice.status = 'paid'
        invoice.paid_date = datetime.now(timezone.utc)
        if payment_method:
            invoice.payment_method = payment_method
        if payment_reference:
            invoice.payment_reference = payment_reference

        await db.flush()
        await db.refresh(invoice)

        await _invalidate_invoice_caches(invoice)
        await _invalidate_invoices_list_caches(hospital_id)

        logger.info("Invoice marked as paid", invoice_id=str(invoice_id))

        return invoice

    async def void_invoice(
        self,
        invoice_id: UUID,
        hospital_id: UUID,
        user_id: UUID,
        reason: str,
        db: AsyncSession
    ) -> "Invoice":
        """
        Void an invoice (cancels it).

        Args:
            invoice_id: Invoice UUID
            hospital_id: Hospital/tenant UUID
            user_id: User voiding the invoice
            reason: Reason for voiding
            db: Database session

        Returns:
            Updated Invoice object

        Raises:
            EntityNotFoundException: If invoice not found
            InvalidStateTransitionException: If invoice already paid/void
        """
        invoice = await db.get(Invoice, invoice_id)
        if not invoice or invoice.hospital_id != hospital_id:
            raise EntityNotFoundException(entity_name="Invoice", entity_id=invoice_id)

        if invoice.status in ('paid', 'void'):
            raise InvalidStateTransitionException(f"Cannot void invoice in '{invoice.status}' status")

        invoice.status = 'void'
        invoice.voided_by = user_id
        invoice.voided_at = datetime.now(timezone.utc)
        invoice.void_reason = reason

        await db.flush()
        await db.refresh(invoice)

        await _invalidate_invoice_caches(invoice)
        await _invalidate_invoices_list_caches(hospital_id)

        logger.info("Invoice voided", invoice_id=str(invoice_id), reason=reason[:100])

        return invoice

    async def list_invoices(
        self,
        hospital_id: Optional[UUID],
        user_id: UUID,
        is_superadmin: bool = False,
        status_filter: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
        db: AsyncSession = None
    ) -> Tuple[List["Invoice"], int, int, int]:
        """
        List invoices with filtering, pagination, and hospital isolation.

        Args:
            hospital_id: Hospital ID filter (None for superadmin = all)
            user_id: Current user ID
            is_superadmin: Whether user is superadmin
            status_filter: Optional status filter
            page: Page number (1-based)
            limit: Items per page (max 100)
            db: Database session

        Returns:
            Tuple of (invoices_list, total, page, total_pages)
        """
        limit = min(limit, 100)
        offset = (page - 1) * limit

        stmt = select(Invoice)

        # Hospital isolation
        if not is_superadmin:
            if not hospital_id:
                raise ForbiddenException("User must be associated with a hospital")
            stmt = stmt.where(Invoice.hospital_id == hospital_id)

        # Status filter
        if status_filter:
            stmt = stmt.where(Invoice.status == status_filter)

        stmt = stmt.order_by(Invoice.issue_date.desc())

        # Count total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        result = await db.execute(count_stmt)
        total = result.scalar_one()

        # Pagination
        stmt = stmt.offset(offset).limit(limit)
        result = await db.execute(stmt)
        invoices = result.scalars().all()

        total_pages = (total + limit - 1) // limit

        return list(invoices), total, page, total_pages

    async def get_invoice(
        self,
        invoice_id: UUID,
        user_id: UUID,
        is_superadmin: bool = False,
        hospital_id: Optional[UUID] = None,
        db: AsyncSession = None
    ) -> Optional["Invoice"]:
        """
        Get a single invoice by ID with hospital isolation check.

        Args:
            invoice_id: Invoice UUID
            user_id: Current user ID
            is_superadmin: Whether user is superadmin
            hospital_id: User's hospital ID (for non-superadmin)
            db: Database session

        Returns:
            Invoice object if found and accessible, None if not found

        Raises:
            ForbiddenException: If invoice belongs to different hospital
        """
        # Try cache first
        cache_key = _cache_key_invoice(str(invoice_id))
        cached = await self.cache_service.get(cache_key)
        if cached:
            if not is_superadmin and cached.hospital_id != hospital_id:
                raise ForbiddenException("Invoice does not belong to your hospital")
            return cached

        # Fetch invoice
        from sqlalchemy.orm import selectinload
        stmt = select(Invoice).options(selectinload(Invoice.payments)).where(Invoice.id == invoice_id)
        result = await db.execute(stmt)
        invoice = result.scalar_one_or_none()

        if not invoice:
            return None

        # Check hospital access
        if not is_superadmin:
            if invoice.hospital_id != hospital_id:
                raise ForbiddenException("Invoice does not belong to your hospital")

        # Cache the invoice
        await self.cache_service.set(cache_key, invoice, ttl=INVOICE_TTL)

        return invoice

    async def get_invoice_pdf(self, invoice_id: UUID, hospital_id: UUID, db: AsyncSession) -> bytes:
        """
        Retrieve or regenerate PDF for an invoice.

        Args:
            invoice_id: Invoice UUID
            hospital_id: Hospital/tenant UUID
            db: Database session

        Returns:
            PDF bytes

        Raises:
            EntityNotFoundException: If invoice not found or access denied
        """
        # Use hospital_id param for isolation check (hospital_id can be None for superadmin)
        stmt = select(Invoice).where(
            and_(Invoice.id == invoice_id, Invoice.hospital_id == hospital_id)
        )
        result = await db.execute(stmt)
        invoice = result.scalar_one_or_none()

        if not invoice:
            raise EntityNotFoundException(entity_name="Invoice", entity_id=invoice_id)

        # If PDF exists and is valid, return it
        if invoice.pdf_data and invoice.pdf_hash:
            # Verify integrity
            if hashlib.sha256(invoice.pdf_data).hexdigest() == invoice.pdf_hash:
                return invoice.pdf_data
            else:
                logger.warning(f"PDF integrity check failed for invoice {invoice_id}, regenerating...")

        # Regenerate PDF
        from sqlalchemy.orm import selectinload
        stmt = select(Order).options(selectinload(Order.items)).where(Order.id == invoice.order_id)
        result = await db.execute(stmt)
        order = result.scalar_one_or_none()

        if not order:
            raise EntityNotFoundException(entity_name="Order", entity_id=invoice.order_id)

        hospital = await db.get(Hospital, invoice.hospital_id)
        if not hospital:
            raise EntityNotFoundException(entity_name="Hospital", entity_id=invoice.hospital_id)

        try:
            pdf_bytes = self._create_pdf(invoice, hospital, order, order.items)
            invoice.pdf_data = pdf_bytes
            invoice.pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()
            await db.flush()
            return pdf_bytes
        except Exception as e:
            logger.error(f"Failed to regenerate PDF for invoice {invoice_id}: {e}")
            raise

    async def check_overdue_invoices(self, db: AsyncSession) -> List["Invoice"]:
        """
        Find all overdue invoices (due date passed, not paid/void).

        Returns:
            List of overdue Invoice objects
        """
        now = datetime.now(timezone.utc)
        stmt = select(Invoice).where(
            and_(
                Invoice.status.in_(['drafted', 'sent']),
                Invoice.due_date < now
            )
        ).order_by(Invoice.due_date.asc())

        result = await db.execute(stmt)
        return list(result.scalars().all())


# Global service instance
invoice_service = InvoiceService()
