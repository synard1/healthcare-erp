import uuid
from typing import Optional
from datetime import date
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.attendance import schemas, services

router = APIRouter()

@router.post("/", response_model=schemas.AttendanceResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["attendance:attendance:create"]))])
async def create_attendance(
    attendance_in: schemas.AttendanceCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create an attendance record."""
    # Verify staff belongs to user's hospital (unless superadmin)
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    if not is_superadmin:
        from app.domain.staff.services import get_staff
        staff = await get_staff(db, attendance_in.staff_id)
        if staff.hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot create attendance for staff from another hospital")

    return await services.create_attendance(db=db, attendance_in=attendance_in.model_dump())

@router.get("/", response_model=list[schemas.AttendanceResponse], dependencies=[Depends(RequirePermissions(["attendance:attendance:read"]))])
async def list_attendance(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    hospital_id: Optional[str] = Query(None),
    staff_id: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    status: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """List attendance records with optional filters."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = uuid.UUID(hospital_id) if hospital_id else None
    else:
        # Non-superadmin cannot query other hospitals
        if hospital_id and uuid.UUID(hospital_id) != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot access data for another hospital")
        effective_hospital_id = current_user.hospital_id

    attendances, total = await services.list_attendance(
        db=db,
        skip=skip,
        limit=limit,
        hospital_id=effective_hospital_id,
        staff_id=uuid.UUID(staff_id) if staff_id else None,
        date_from=date_from,
        date_to=date_to,
        status=status,
    )
    return attendances

@router.get("/{attendance_id}", response_model=schemas.AttendanceResponse, dependencies=[Depends(RequirePermissions(["attendance:attendance:read"]))])
async def get_attendance(
    attendance_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific attendance record by ID."""
    return await services.get_attendance(db=db, attendance_id=attendance_id)

@router.patch("/{attendance_id}", response_model=schemas.AttendanceResponse, dependencies=[Depends(RequirePermissions(["attendance:attendance:update"]))])
async def update_attendance(
    attendance_id: uuid.UUID,
    attendance_in: schemas.AttendanceUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an attendance record."""
    update_data = attendance_in.model_dump(exclude_unset=True)
    return await services.update_attendance(db=db, attendance_id=attendance_id, update_data=update_data)

@router.delete("/{attendance_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["attendance:attendance:delete"]))])
async def delete_attendance(
    attendance_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete an attendance record."""
    await services.delete_attendance(db=db, attendance_id=attendance_id)
    return None
