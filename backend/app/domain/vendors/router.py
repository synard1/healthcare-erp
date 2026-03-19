import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.vendors import schemas, services
from app.core.exceptions import ForbiddenException, EntityAlreadyExistsException
from app.core.config import settings
import hmac
import hashlib

router = APIRouter()


@router.post("/", response_model=schemas.VendorResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["vendors:vendors:create"]))])
async def create_vendor(
    vendor_in: schemas.VendorCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create a new vendor."""
    # Enforce hospital scoping: non-superadmins can only create for their own hospital
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = vendor_in.hospital_id
    else:
        if vendor_in.hospital_id and vendor_in.hospital_id != current_user.hospital_id:
            raise ForbiddenException(detail="Cannot create vendor for another hospital")
        effective_hospital_id = current_user.hospital_id

    create_data = vendor_in.model_dump()
    create_data['hospital_id'] = effective_hospital_id

    return await services.create_vendor(db=db, vendor_in=create_data)


@router.get("/", response_model=List[schemas.VendorResponse], dependencies=[Depends(RequirePermissions(["vendors:vendors:read"]))])
async def list_vendors(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    hospital_id: Optional[uuid.UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """List all vendors with optional filters."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superuser" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = str(hospital_id) if hospital_id else None
    else:
        # Non-superadmin cannot query other hospitals
        if hospital_id and hospital_id != current_user.hospital_id:
            raise ForbiddenException(detail="Cannot access data for another hospital")
        effective_hospital_id = current_user.hospital_id

    vendors, total = await services.list_vendors(
        db=db,
        skip=skip,
        limit=limit,
        hospital_id=effective_hospital_id,
        is_active=is_active,
        search=search,
    )
    return vendors


@router.get("/{vendor_id}", response_model=schemas.VendorResponse, dependencies=[Depends(RequirePermissions(["vendors:vendors:read"]))])
async def get_vendor(
    vendor_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific vendor by ID."""
    return await services.get_vendor(db=db, vendor_id=vendor_id)


@router.patch("/{vendor_id}", response_model=schemas.VendorResponse, dependencies=[Depends(RequirePermissions(["vendors:vendors:update"]))])
async def update_vendor(
    vendor_id: uuid.UUID,
    vendor_in: schemas.VendorUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Update a vendor."""
    # Enforce hospital scoping
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    # Get existing vendor to check hospital ownership
    vendor = await services.get_vendor(db=db, vendor_id=vendor_id)
    if not is_superadmin and vendor.hospital_id != current_user.hospital_id:
        raise ForbiddenException(detail="Cannot update vendor from another hospital")

    update_data = vendor_in.model_dump(exclude_unset=True)
    return await services.update_vendor(db=db, vendor_id=vendor_id, update_data=update_data)


@router.delete("/{vendor_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["vendors:vendors:delete"]))])
async def delete_vendor(
    vendor_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Delete a vendor."""
    # Enforce hospital scoping
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    # Get existing vendor to check hospital ownership
    vendor = await services.get_vendor(db=db, vendor_id=vendor_id)
    if not is_superadmin and vendor.hospital_id != current_user.hospital_id:
        raise ForbiddenException(detail="Cannot delete vendor from another hospital")

    await services.delete_vendor(db=db, vendor_id=vendor_id)
    return None


# --- Sync endpoints for Inventory integration ---

async def verify_api_key(request: Request) -> bool:
    """Verify API key for inter-service authentication."""
    api_key = request.headers.get("X-API-Key")
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")
    # Use constant-time comparison to prevent timing attacks
    expected_key = settings.HOSPITAL_ERP_API_KEY or ""
    if not hmac.compare_digest(api_key, expected_key):
        raise HTTPException(status_code=403, detail="Invalid API key")
    return True


@router.post("/sync/inventory", response_model=dict, status_code=status.HTTP_202_ACCEPTED)
async def sync_vendor_from_inventory(
    vendor_in: schemas.VendorCreate,
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_api_key)
):
    """
    Sync vendor data from inventory system.
    This endpoint is called by the inventory backend to keep vendor data in sync.
    It will create or update the vendor based on the provided hospital_id and code.
    """
    try:
        # Check if vendor already exists for this hospital + code
        existing_vendors, _ = await services.list_vendors(
            db=db,
            hospital_id=vendor_in.hospital_id,
            search=vendor_in.code,
            limit=1
        )

        if existing_vendors:
            # Update existing vendor
            existing_vendor = existing_vendors[0]
            update_data = vendor_in.model_dump(exclude_unset=True)
            updated = await services.update_vendor(
                db=db,
                vendor_id=existing_vendor.id,
                update_data=update_data
            )
            return {
                "action": "updated",
                "vendor_id": str(updated.id),
                "message": "Vendor updated successfully"
            }
        else:
            # Create new vendor
            new_vendor = await services.create_vendor(db=db, vendor_in=vendor_in.model_dump())
            return {
                "action": "created",
                "vendor_id": str(new_vendor.id),
                "message": "Vendor created successfully"
            }
    except EntityAlreadyExistsException as e:
        raise HTTPException(status_code=409, detail=str(e.detail))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sync failed: {str(e)}")


@router.post("/sync/bulk", response_model=dict)
async def sync_multiple_vendors_from_inventory(
    vendors: list[schemas.VendorCreate],
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_api_key)
):
    """Bulk sync multiple vendors from inventory."""
    results = {"created": 0, "updated": 0, "errors": []}
    for vendor_in in vendors:
        try:
            sync_result = await sync_vendor_from_inventory(vendor_in, db, _)
            if sync_result["action"] == "created":
                results["created"] += 1
            else:
                results["updated"] += 1
        except HTTPException as e:
            results["errors"].append({
                "code": vendor_in.code,
                "error": e.detail
            })
        except Exception as e:
            results["errors"].append({
                "code": vendor_in.code,
                "error": str(e)
            })
    return results

