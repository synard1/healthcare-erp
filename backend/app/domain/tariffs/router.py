import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.tariffs import schemas, services

router = APIRouter()

@router.post("/", response_model=schemas.TariffResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["tariffs:tariffs:create"]))])
async def create_tariff(
    tariff_in: schemas.TariffCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create a new tariff."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = tariff_in.hospital_id
    else:
        if tariff_in.hospital_id and tariff_in.hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot create tariff for another hospital")
        effective_hospital_id = current_user.hospital_id

    create_data = tariff_in.model_dump()
    create_data['hospital_id'] = effective_hospital_id

    return await services.create_tariff(db=db, tariff_in=create_data)

@router.get("/", response_model=list[schemas.TariffResponse], dependencies=[Depends(RequirePermissions(["tariffs:tariffs:read"]))])
async def list_tariffs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    hospital_id: Optional[uuid.UUID] = Query(None),
    category: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """List all tariffs with optional filters."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = str(hospital_id) if hospital_id else None
    else:
        # Non-superadmin cannot query other hospitals
        if hospital_id and uuid.UUID(hospital_id) != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot access data for another hospital")
        effective_hospital_id = current_user.hospital_id

    tariffs, total = await services.list_tariffs(
        db=db,
        skip=skip,
        limit=limit,
        hospital_id=effective_hospital_id,
        category=category,
        is_active=is_active,
        search=search,
    )
    return tariffs

@router.get("/{tariff_id}", response_model=schemas.TariffResponse, dependencies=[Depends(RequirePermissions(["tariffs:tariffs:read"]))])
async def get_tariff(
    tariff_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific tariff by ID."""
    return await services.get_tariff(db=db, tariff_id=tariff_id)

@router.patch("/{tariff_id}", response_model=schemas.TariffResponse, dependencies=[Depends(RequirePermissions(["tariffs:tariffs:update"]))])
async def update_tariff(
    tariff_id: uuid.UUID,
    tariff_in: schemas.TariffUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a tariff."""
    update_data = tariff_in.model_dump(exclude_unset=True)
    return await services.update_tariff(db=db, tariff_id=tariff_id, update_data=update_data)

@router.delete("/{tariff_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["tariffs:tariffs:delete"]))])
async def delete_tariff(
    tariff_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a tariff."""
    await services.delete_tariff(db=db, tariff_id=tariff_id)
    return None

@router.post("/{tariff_id}/toggle-status", response_model=schemas.TariffResponse, dependencies=[Depends(RequirePermissions(["tariffs:tariffs:update"]))])
async def toggle_tariff_status(
    tariff_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Toggle tariff active status."""
    return await services.toggle_tariff_status(db=db, tariff_id=tariff_id)

@router.get("/options/categories", dependencies=[Depends(RequirePermissions(["tariffs:tariffs:read"]))])
async def get_tariff_categories():
    """Get available tariff category options."""
    return schemas.TARIFF_CATEGORIES
