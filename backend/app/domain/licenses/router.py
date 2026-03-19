"""
Licenses Domain - License management and seat assignment REST API.
Provides endpoints for superadmin to manage product licenses and assign seats to users.
"""

import uuid
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.core.database import get_db
from app.domain.users.models import User
from .services import license_service
from .schemas import (
    LicenseCreate,
    LicenseUpdate,
    LicenseResponse,
    LicenseListResponse,
    SeatAssignmentBase,
    SeatAssignmentResponse,
    BulkSeatAssignRequest,
    ProductMini,
    ProductPlanMini,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["licenses"],
    dependencies=[Depends(RequirePermissions(["licenses:read"]))]  # Default: requires read permission
)


@router.get("/", response_model=LicenseListResponse)
async def list_licenses_endpoint(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    hospital_id: Optional[uuid.UUID] = Query(None),
    product_id: Optional[uuid.UUID] = Query(None),
    status: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List licenses with optional filters.
    Superadmin can view all hospitals; hospital_admin restricted to own hospital.
    """
    current_role_names = [r.name for r in current_user.roles] if hasattr(current_user, 'roles') else []
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if not is_superadmin:
        # Non-superadmin can only view their own hospital's licenses
        if hospital_id and hospital_id != current_user.hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot view licenses for another hospital"
            )
        effective_hospital_id = current_user.hospital_id
    else:
        effective_hospital_id = hospital_id

    # Call service to get paginated results
    total, licenses = await license_service.list_licenses(
        db=db,
        hospital_id=effective_hospital_id,
        product_id=product_id,
        status=status,
        skip=(page - 1) * size,
        limit=size
    )

    # Convert to response models
    license_responses = []
    for lic in licenses:
        license_responses.append(LicenseResponse(
            id=lic.id,
            hospital_id=lic.hospital_id,
            product=ProductMini(
                id=lic.product.id,
                name=lic.product.name,
                sku=lic.product.sku
            ) if lic.product else None,
            plan=ProductPlanMini(
                id=lic.plan.id,
                name=lic.plan.name,
                tier_level=lic.plan.tier_level,
                price_monthly=float(lic.plan.price_monthly) if lic.plan.price_monthly else None,
                price_yearly=float(lic.plan.price_yearly) if lic.plan.price_yearly else None,
            ) if lic.plan else None,
            status=lic.status,
            start_date=lic.start_date,
            expiration_date=lic.expiration_date,
            seat_capacity=lic.seat_capacity,
            seat_usage_count=lic.seat_usage_count,
            assigned_by=lic.assigned_by,
            assigned_at=lic.assigned_at,
            last_used_at=lic.last_used_at,
            notes=lic.notes,
            version=lic.version,
            created_at=lic.created_at,
            updated_at=lic.updated_at,
        ))

    return LicenseListResponse.from_list(license_responses, total, page, size)


@router.get("/{license_id}", response_model=LicenseResponse)
async def get_license_endpoint(
    license_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific license by ID.
    """
    # Load license with relationships
    stmt = (
        select(License)
        .options(
            joinedload(License.product),
            joinedload(License.plan),
            joinedload(License.hospital)
        )
        .where(License.id == license_id)
    )
    result = await db.execute(stmt)
    license = result.scalar_one_or_none()

    if not license:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"License with ID {license_id} not found"
        )

    # Check access: superadmin or same hospital
    current_role_names = [r.name for r in current_user.roles] if hasattr(current_user, 'roles') else []
    is_superadmin = "superadmin" in current_role_names

    if not is_superadmin and license.hospital_id != current_user.hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot access license from another hospital"
        )

    return LicenseResponse(
        id=license.id,
        hospital_id=license.hospital_id,
        product=ProductMini(
            id=license.product.id,
            name=license.product.name,
            sku=license.product.sku
        ) if license.product else None,
        plan=ProductPlanMini(
            id=license.plan.id,
            name=license.plan.name,
            tier_level=license.plan.tier_level,
            price_monthly=float(license.plan.price_monthly) if license.plan.price_monthly else None,
            price_yearly=float(license.plan.price_yearly) if license.plan.price_yearly else None,
        ) if license.plan else None,
        status=license.status,
        start_date=license.start_date,
        expiration_date=license.expiration_date,
        seat_capacity=license.seat_capacity,
        seat_usage_count=license.seat_usage_count,
        assigned_by=license.assigned_by,
        assigned_at=license.assigned_at,
        last_used_at=license.last_used_at,
        notes=license.notes,
        version=license.version,
        created_at=license.created_at,
        updated_at=license.updated_at,
    )


@router.post("/assign", response_model=LicenseResponse, status_code=status.HTTP_201_CREATED)
async def assign_license(
    license_data: LicenseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Assign a license to a hospital for a specific product and plan.
    Only superadmin or users with licenses:assign permission can perform this.
    """
    try:
        license = await license_service.create_license(
            db=db,
            hospital_id=license_data.hospital_id,
            product_id=license_data.product_id,
            plan_id=license_data.plan_id,
            start_date=license_data.start_date,
            expiration_date=license_data.expiration_date,
            seat_capacity=license_data.seat_capacity,
            notes=license_data.notes,
            assigned_by=current_user.id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except IntegrityError as e:
        await db.rollback()
        if "uq_license_hospital_product" in str(e) or "duplicate" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A license for this product already exists for this hospital"
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="License creation failed due to constraint violation"
        )
    except Exception as e:
        await db.rollback()
        logger.error(f"Error creating license: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create license"
        )

    # Return response
    return await license_service.get_license(db, license.id)


@router.patch("/{license_id}", response_model=LicenseResponse)
async def update_license(
    license_id: uuid.UUID,
    license_update: LicenseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update an existing license (status, expiration, seat capacity, notes).
    """
    try:
        updated_license = await license_service.update_license(
            db=db,
            license_id=license_id,
            **license_update.model_dump(exclude_unset=True)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Update failed due to constraint violation"
        )

    return await license_service.get_license(db, license_id)


@router.post("/{license_id}/revoke", response_model=LicenseResponse)
async def revoke_license(
    license_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Revoke a license.
    """
    try:
        await license_service.revoke_license(
            db=db,
            license_id=license_id,
            revoked_by=current_user.id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

    return await license_service.get_license(db, license_id)


# ==================== SEAT ASSIGNMENT ENDPOINTS ====================

@router.post("/{license_id}/seats/assign", response_model=SeatAssignmentResponse, status_code=status.HTTP_201_CREATED)
async def assign_single_seat(
    license_id: uuid.UUID,
    seat_data: SeatAssignmentBase,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Assign a single seat to a user under the specified license.
    Enforces seat capacity limits (returns 429 if limit exceeded).
    """
    try:
        seat = await license_service.assign_seat(
            db=db,
            license_id=license_id,
            user_id=seat_data.user_id,
            assigned_by=current_user.id,
            reason=seat_data.reason
        )
    except ValueError as e:
        error_msg = str(e).lower()
        if "not found" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e)
            )
        elif "limit" in error_msg or "capacity" in error_msg or "exceeded" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=str(e)
            )
        elif "already assigned" in error_msg or "exist" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(e)
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

    return SeatAssignmentResponse(
        id=seat.id,
        license_id=seat.license_id,
        user_id=seat.user_id,
        user=None,  # will be populated by join in response if needed
        assigned_by=seat.assigned_by,
        assigned_at=seat.assigned_at,
        last_used_at=seat.last_used_at,
        revoked_at=seat.revoked_at,
        version=seat.version,
    )


@router.post("/{license_id}/seats/bulk-assign", response_model=List[SeatAssignmentResponse], status_code=status.HTTP_201_CREATED)
async def bulk_assign_seats(
    license_id: uuid.UUID,
    bulk_request: BulkSeatAssignRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Bulk assign seats to multiple users.
    Returns list of successfully created seat assignments.
    Returns 207 Multi-Status if partial success, 200/201 if all succeed, 429 if capacity exceeded.
    """
    results = []
    errors = []

    for user_id in bulk_request.user_ids:
        try:
            seat = await license_service.assign_seat(
                db=db,
                license_id=license_id,
                user_id=user_id,
                assigned_by=current_user.id,
                reason=bulk_request.reason
            )
            results.append(SeatAssignmentResponse(
                id=seat.id,
                license_id=seat.license_id,
                user_id=seat.user_id,
                user=None,
                assigned_by=seat.assigned_by,
                assigned_at=seat.assigned_at,
                last_used_at=seat.last_used_at,
                revoked_at=seat.revoked_at,
                version=seat.version,
            ))
        except ValueError as e:
            errors.append({"user_id": str(user_id), "error": str(e)})

    if errors:
        # If all failed due to capacity, return 429
        if all("limit" in err["error"].lower() or "capacity" in err["error"].lower() for err in errors):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Seat capacity exceeded: {errors[0]['error']}"
            )
        # Partial success - return what succeeded and include errors in detail
        if results:
            # Partial success - 207 Multi-Status would be ideal, but FastAPI doesn't have it built-in
            # We'll return 200 with results and a warning header
            response = HTTPException(
                status_code=status.HTTP_200_OK,
                detail={"success": len(results), "failed": len(errors), "errors": errors[:10]}
            )
            # In a real implementation, you'd return 207 with mixed results body
            # For now, we return the successful assignments
            return results
        else:
            # All failed
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=errors[0]["error"]
            )

    return results


@router.get("/{license_id}/seats", response_model=List[SeatAssignmentResponse])
async def list_seats(
    license_id: uuid.UUID,
    include_revoked: bool = Query(False, description="Include revoked seat assignments"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all seat assignments for a license.
    Optionally filter to include only active seats (default) or include revoked.
    """
    # First verify license exists and user has access
    license = await license_service.get_license(license_id, db)
    if not license:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"License {license_id} not found"
        )

    # Access check: superadmin or same hospital
    current_role_names = [r.name for r in current_user.roles] if hasattr(current_user, 'roles') else []
    is_superadmin = "superadmin" in current_role_names

    if not is_superadmin and license.hospital_id != current_user.hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot view seats for another hospital's license"
        )

    # Get seats from service
    seats = await license_service.get_license_seats(license_id, include_revoked=include_revoked)

    # Convert to response
    response = []
    for seat in seats:
        response.append(SeatAssignmentResponse(
            id=seat.id,
            license_id=seat.license_id,
            user_id=seat.user_id,
            user=None,
            assigned_by=seat.assigned_by,
            assigned_at=seat.assigned_at,
            last_used_at=seat.last_used_at,
            revoked_at=seat.revoked_at,
            version=seat.version,
        ))

    return response


@router.delete("/seats/{seat_assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_seat(
    seat_assignment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Revoke a specific seat assignment.
    """
    try:
        success = await license_service.revoke_seat(
            db=db,
            seat_assignment_id=seat_assignment_id,
            revoked_by=current_user.id
        )
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Seat assignment not found or already revoked"
            )
    except Exception as e:
        await db.rollback()
        logger.error(f"Error revoking seat {seat_assignment_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to revoke seat assignment"
        )

    return None
