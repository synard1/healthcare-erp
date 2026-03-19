import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.shifts import schemas, services

router = APIRouter()

@router.post("/", response_model=schemas.ShiftResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["shifts:shifts:create"]))])
async def create_shift(
    shift_in: schemas.ShiftCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new shift definition."""
    return await services.create_shift(db=db, shift_in=shift_in.model_dump())

@router.get("/", response_model=list[schemas.ShiftResponse], dependencies=[Depends(RequirePermissions(["shifts:shifts:read"]))])
async def list_shifts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """List all shifts with optional filters."""
    shifts, total = await services.list_shifts(
        db=db,
        skip=skip,
        limit=limit,
        is_active=is_active,
        search=search,
    )
    return shifts

@router.get("/{shift_id}", response_model=schemas.ShiftResponse, dependencies=[Depends(RequirePermissions(["shifts:shifts:read"]))])
async def get_shift(
    shift_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific shift by ID."""
    return await services.get_shift(db=db, shift_id=shift_id)

@router.patch("/{shift_id}", response_model=schemas.ShiftResponse, dependencies=[Depends(RequirePermissions(["shifts:shifts:update"]))])
async def update_shift(
    shift_id: uuid.UUID,
    shift_in: schemas.ShiftUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a shift."""
    update_data = shift_in.model_dump(exclude_unset=True)
    return await services.update_shift(db=db, shift_id=shift_id, update_data=update_data)

@router.delete("/{shift_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["shifts:shifts:delete"]))])
async def delete_shift(
    shift_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a shift."""
    await services.delete_shift(db=db, shift_id=shift_id)
    return None

@router.post("/{shift_id}/toggle-status", response_model=schemas.ShiftResponse, dependencies=[Depends(RequirePermissions(["shifts:shifts:update"]))])
async def toggle_shift_status(
    shift_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Toggle shift active status."""
    return await services.toggle_shift_status(db=db, shift_id=shift_id)
