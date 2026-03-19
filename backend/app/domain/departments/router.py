import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.departments import schemas, services

router = APIRouter()

@router.post("/", response_model=schemas.DepartmentResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["departments:departments:create"]))])
async def create_department(
    department_in: schemas.DepartmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create a new department."""
    # Enforce hospital scoping: non-superadmins can only create for their own hospital
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = department_in.hospital_id
    else:
        if department_in.hospital_id and department_in.hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot create department for another hospital")
        effective_hospital_id = current_user.hospital_id

    create_data = department_in.model_dump()
    create_data['hospital_id'] = effective_hospital_id

    return await services.create_department(db=db, department_in=create_data)

@router.get("/", response_model=list[schemas.DepartmentResponse], dependencies=[Depends(RequirePermissions(["departments:departments:read"]))])
async def list_departments(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    hospital_id: Optional[uuid.UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """List all departments with optional filters."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = str(hospital_id) if hospital_id else None
    else:
        # Non-superadmin cannot query other hospitals
        if hospital_id and hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot access data for another hospital")
        effective_hospital_id = current_user.hospital_id

    departments, total = await services.list_departments(
        db=db,
        skip=skip,
        limit=limit,
        hospital_id=effective_hospital_id,
        is_active=is_active,
        search=search,
    )
    return departments

@router.get("/{department_id}", response_model=schemas.DepartmentResponse, dependencies=[Depends(RequirePermissions(["departments:departments:read"]))])
async def get_department(
    department_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific department by ID."""
    return await services.get_department(db=db, department_id=department_id)

@router.patch("/{department_id}", response_model=schemas.DepartmentResponse, dependencies=[Depends(RequirePermissions(["departments:departments:update"]))])
async def update_department(
    department_id: uuid.UUID,
    department_in: schemas.DepartmentUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a department."""
    update_data = department_in.model_dump(exclude_unset=True)
    return await services.update_department(db=db, department_id=department_id, update_data=update_data)

@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["departments:departments:delete"]))])
async def delete_department(
    department_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a department."""
    await services.delete_department(db=db, department_id=department_id)
    return None

@router.post("/{department_id}/toggle-status", response_model=schemas.DepartmentResponse, dependencies=[Depends(RequirePermissions(["departments:departments:update"]))])
async def toggle_department_status(
    department_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Toggle department active status."""
    return await services.toggle_department_status(db=db, department_id=department_id)
