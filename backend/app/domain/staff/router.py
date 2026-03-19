import uuid
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, Body, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.staff import schemas, services

router = APIRouter()


class StaffSearchRequest(BaseModel):
    """Request body for POST /search endpoint with complex filtering."""

    filters: Dict[str, Any] = {}
    page: int = 1
    page_size: int = 20


@router.post(
    "/",
    response_model=schemas.StaffResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RequirePermissions(["staff:staff:create"]))],
)
async def create_staff(
    staff_in: schemas.StaffCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Create a new staff member."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        if not staff_in.hospital_id:
            from app.core.exceptions import BadRequestException

            raise BadRequestException(detail="Superadmin must specify hospital_id")
        effective_hospital_id = staff_in.hospital_id
    else:
        if staff_in.hospital_id and staff_in.hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException

            raise ForbiddenException(detail="Cannot create staff for another hospital")
        effective_hospital_id = current_user.hospital_id

    create_data = staff_in.model_dump()
    result = await services.create_staff(
        db=db, staff_in=create_data, hospital_id=effective_hospital_id
    )
    await db.commit()
    return result


@router.get("/", dependencies=[Depends(RequirePermissions(["staff:staff:read"]))])
async def list_staff(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
    hospital_id: Optional[uuid.UUID] = Query(None),
    department_id: Optional[uuid.UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """List all staff with optional filters and pagination."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = str(hospital_id) if hospital_id else None
    else:
        if hospital_id and hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException

            raise ForbiddenException(detail="Cannot access data for another hospital")
        effective_hospital_id = current_user.hospital_id

    # department_id is already uuid.UUID or None

    result = await services.list_staff(
        db=db,
        skip=skip,
        limit=limit,
        hospital_id=effective_hospital_id,
        department_id=department_id,
        is_active=is_active,
        search=search,
        page=page,
    )
    return result


@router.post(
    "/search", dependencies=[Depends(RequirePermissions(["staff:staff:read"]))]
)
async def search_staff_post(
    search_req: StaffSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Search staff with complex filters via POST body."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = search_req.filters.get("hospital_id")
    else:
        effective_hospital_id = current_user.hospital_id

    result = await services.search_staff(
        db=db,
        filters=search_req.filters,
        skip=0,
        limit=search_req.page_size,
        hospital_id=effective_hospital_id,
        page=search_req.page,
    )
    return result


@router.get(
    "/{staff_id}",
    response_model=schemas.StaffResponse,
    dependencies=[Depends(RequirePermissions(["staff:staff:read"]))],
)
async def get_staff(
    staff_id: uuid.UUID,
    hospital_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get a specific staff member by ID."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = uuid.UUID(hospital_id) if hospital_id else None
    else:
        effective_hospital_id = current_user.hospital_id

    return await services.get_staff(
        db=db, staff_id=staff_id, hospital_id=effective_hospital_id
    )


@router.patch(
    "/{staff_id}",
    response_model=schemas.StaffResponse,
    dependencies=[Depends(RequirePermissions(["staff:staff:update"]))],
)
async def update_staff(
    staff_id: uuid.UUID,
    staff_in: schemas.StaffUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Update a staff member with optimistic locking."""
    update_data = staff_in.model_dump(exclude_unset=True)
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    result = await services.update_staff(
        db=db,
        staff_id=staff_id,
        update_data=update_data,
        hospital_id=effective_hospital_id,
    )
    await db.commit()
    return result


@router.delete(
    "/{staff_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(RequirePermissions(["staff:staff:delete"]))],
)
async def delete_staff(
    staff_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Soft delete a staff member (set is_active=False)."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    await services.soft_delete_staff(
        db=db, staff_id=staff_id, hospital_id=effective_hospital_id
    )
    return None
