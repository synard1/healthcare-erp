"""
Invoices API Router
Endpoints for invoice generation, sending, and management.
"""
from uuid import UUID
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.users.models import User
from app.domain.rbac.dependencies import RequirePermissions
from .services import invoice_service, InvoiceService
from .schemas import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse,
    InvoiceListResponse,
    InvoiceSend,
    InvoiceVoid
)

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.post("/", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    invoice_data: InvoiceCreate,
    current_user: User = Depends(RequirePermissions(["invoices:create"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Create an invoice from an approved order.

    Requires: invoices:create permission (typically hospital_admin or superadmin)
    """
    try:
        invoice = await invoice_service.create_invoice_from_order(
            order_id=invoice_data.order_id,
            hospital_id=current_user.hospital_id,
            user_id=current_user.id,
            db=db,
            due_days=invoice_data.due_days,
            send_immediately=invoice_data.send_immediately
        )

        return InvoiceResponse.model_validate(invoice)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create invoice: {str(e)}"
        )


@router.get("/", response_model=InvoiceListResponse)
async def list_invoices(
    status_filter: Optional[str] = Query(None, description="Filter by invoice status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(RequirePermissions(["invoices:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    List invoices with optional status filter and pagination.

    - Hospital admin: sees only their hospital's invoices
    - Superadmin: sees all invoices across all hospitals
    """
    try:
        invoices, total, page, total_pages = await invoice_service.list_invoices(
            hospital_id=current_user.hospital_id,
            user_id=current_user.id,
            is_superadmin=current_user.is_superadmin,
            status_filter=status_filter,
            page=page,
            limit=limit,
            db=db
        )

        invoice_responses = [InvoiceResponse.model_validate(inv) for inv in invoices]

        return InvoiceListResponse(
            data=invoice_responses,
            total=total,
            page=page,
            size=limit,
            total_pages=total_pages
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list invoices: {str(e)}"
        )


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: UUID,
    current_user: User = Depends(RequirePermissions(["invoices:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a single invoice by ID.

    Ensures hospital isolation: users can only access invoices from their hospital
    unless they are superadmin.
    """
    try:
        invoice = await invoice_service.get_invoice(
            invoice_id=invoice_id,
            user_id=current_user.id,
            is_superadmin=current_user.is_superadmin,
            hospital_id=current_user.hospital_id,
            db=db
        )

        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice {invoice_id} not found"
            )

        return InvoiceResponse.model_validate(invoice)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get invoice: {str(e)}"
        )


@router.post("/{invoice_id}/send", response_model=InvoiceResponse)
async def send_invoice(
    invoice_id: UUID,
    send_data: InvoiceSend,
    current_user: User = Depends(RequirePermissions(["invoices:send"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Send an invoice to the customer's email.

    Requires: invoices:send permission.
    """
    try:
        invoice = await invoice_service.send_invoice(
            invoice_id=invoice_id,
            hospital_id=current_user.hospital_id,
            user_id=current_user.id,
            db=db,
            recipient_email=send_data.recipient_email,
            message=send_data.message
        )

        return InvoiceResponse.model_validate(invoice)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send invoice: {str(e)}"
        )


@router.get("/{invoice_id}/pdf")
async def get_invoice_pdf(
    invoice_id: UUID,
    current_user: User = Depends(RequirePermissions(["invoices:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Download the PDF version of an invoice.

    Returns PDF file with appropriate Content-Type and Content-Disposition headers.
    """
    try:
        # Determine hospital_id for access check (superadmin can pass None)
        hospital_id = current_user.hospital_id if not current_user.is_superadmin else None

        pdf_bytes = await invoice_service.get_invoice_pdf(
            invoice_id=invoice_id,
            hospital_id=current_user.hospital_id if not current_user.is_superadmin else None,
            db=db
        )

        # Fetch invoice to get invoice number for filename
        invoice = await invoice_service.get_invoice(
            invoice_id=invoice_id,
            user_id=current_user.id,
            is_superadmin=current_user.is_superadmin,
            hospital_id=current_user.hospital_id,
            db=db
        )

        filename = f"invoice_{invoice.invoice_number if invoice else invoice_id}.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Length": str(len(pdf_bytes))
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF: {str(e)}"
        )


@router.post("/{invoice_id}/void", response_model=InvoiceResponse)
async def void_invoice(
    invoice_id: UUID,
    void_data: InvoiceVoid,
    current_user: User = Depends(RequirePermissions(["invoices:void"])),
    db: AsyncSession = Depends(get_db)
):
    """
    Void an invoice (cancels the invoice).

    Requires: invoices:void permission.
    Only invoices in drafted or sent status can be voided.
    """
    try:
        invoice = await invoice_service.void_invoice(
            invoice_id=invoice_id,
            hospital_id=current_user.hospital_id,
            user_id=current_user.id,
            reason=void_data.reason,
            db=db
        )

        return InvoiceResponse.model_validate(invoice)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to void invoice: {str(e)}"
        )


@router.get("/overdue", response_model=InvoiceListResponse)
async def list_overdue_invoices(
    current_user: User = Depends(RequirePermissions(["invoices:read"])),
    db: AsyncSession = Depends(get_db)
):
    """
    List all overdue invoices (due date passed, not yet paid).

    Typically used by finance team to track collections.
    Superadmin sees all; hospital admin sees only their hospital's.
    """
    try:
        overdue = await invoice_service.check_overdue_invoices(db)

        # Apply hospital filter if not superadmin
        if not current_user.is_superadmin:
            overdue = [inv for inv in overdue if inv.hospital_id == current_user.hospital_id]

        responses = [InvoiceResponse.model_validate(inv) for inv in overdue]

        return InvoiceListResponse(
            data=responses,
            total=len(responses),
            page=1,
            size=len(responses),
            total_pages=1
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch overdue invoices: {str(e)}"
        )
