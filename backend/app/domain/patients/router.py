import uuid
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, Body, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.patients import schemas, services

router = APIRouter()

class PatientSearchRequest(BaseModel):
    """Request body for POST /search endpoint with complex filtering."""
    filters: Dict[str, Any] = {}
    page: int = 1
    page_size: int = 20

@router.post("/", response_model=schemas.PatientResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["patients:patients:create"]))])
async def create_patient(
    patient_in: schemas.PatientCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create a new patient."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        if not patient_in.hospital_id:
            from app.core.exceptions import BadRequestException
            raise BadRequestException(detail="Superadmin must specify hospital_id")
        effective_hospital_id = patient_in.hospital_id
    else:
        if patient_in.hospital_id and patient_in.hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot create patient for another hospital")
        effective_hospital_id = current_user.hospital_id

    create_data = patient_in.model_dump()
    result = await services.create_patient(db=db, patient_in=create_data, hospital_id=effective_hospital_id)
    await db.commit()
    return result

@router.get("/", dependencies=[Depends(RequirePermissions(["patients:patients:read"]))])
async def list_patients(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
    hospital_id: Optional[uuid.UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    insurance_type: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """List all patients with optional filters and pagination."""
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

    result = await services.list_patients(
        db=db,
        skip=skip,
        limit=limit,
        hospital_id=effective_hospital_id,
        is_active=is_active,
        insurance_type=insurance_type,
        search=search,
        page=page
    )
    return result

@router.post("/search", dependencies=[Depends(RequirePermissions(["patients:patients:read"]))])
async def search_patients_post(
    search_req: PatientSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Search patients with complex filters via POST body."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = search_req.filters.get('hospital_id')
    else:
        effective_hospital_id = current_user.hospital_id

    result = await services.search_patients(
        db=db,
        filters=search_req.filters,
        skip=0,
        limit=search_req.page_size,
        hospital_id=effective_hospital_id,
        page=search_req.page
    )
    return result

@router.get("/{patient_id}", response_model=schemas.PatientResponse, dependencies=[Depends(RequirePermissions(["patients:patients:read"]))])
async def get_patient(
    patient_id: uuid.UUID,
    hospital_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get a specific patient by ID."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = uuid.UUID(hospital_id) if hospital_id else None
    else:
        effective_hospital_id = current_user.hospital_id

    return await services.get_patient(db=db, patient_id=patient_id, hospital_id=effective_hospital_id)

@router.patch("/{patient_id}", response_model=schemas.PatientResponse, dependencies=[Depends(RequirePermissions(["patients:patients:update"]))])
async def update_patient(
    patient_id: uuid.UUID,
    patient_in: schemas.PatientUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Update a patient with optimistic locking."""
    update_data = patient_in.model_dump(exclude_unset=True)
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    result = await services.update_patient(
        db=db,
        patient_id=patient_id,
        update_data=update_data,
        hospital_id=effective_hospital_id
    )
    await db.commit()
    return result

@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["patients:patients:delete"]))])
async def delete_patient(
    patient_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Soft delete a patient (set is_active=False)."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    await services.soft_delete_patient(
        db=db,
        patient_id=patient_id,
        hospital_id=effective_hospital_id
    )
    return None
