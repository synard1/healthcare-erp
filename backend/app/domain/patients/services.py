import uuid
from typing import List, Dict, Tuple, Optional, Any
from sqlalchemy import select, or_, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException, ConflictException
from app.domain.patients.models import Patient

async def create_patient(db: AsyncSession, patient_in: Dict[str, Any], hospital_id: uuid.UUID) -> Dict[str, Any]:
    """Create a new patient with hospital_id enforced."""
    create_data = dict(patient_in)
    create_data['hospital_id'] = hospital_id
    create_data['version'] = 1  # Initial version

    db_patient = Patient(**create_data)
    db.add(db_patient)
    try:
        await db.commit()
        await db.refresh(db_patient)
        return db_patient
    except IntegrityError as e:
        await db.rollback()
        if 'nik' in str(e.orig).lower():
            raise EntityAlreadyExistsException(entity_name="Patient", conflict_field="nik")
        raise

async def get_patient(db: AsyncSession, patient_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None) -> Patient:
    """Get a patient by ID, optionally filtering by hospital_id for tenant isolation."""
    query = select(Patient).filter(Patient.id == patient_id)
    if hospital_id:
        query = query.filter(Patient.hospital_id == hospital_id)
    result = await db.execute(query)
    patient = result.scalar_one_or_none()
    if not patient:
        raise EntityNotFoundException(entity_name="Patient", entity_id=patient_id)
    return patient

async def list_patients(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    insurance_type: Optional[str] = None,
    page: int = 1
) -> Dict[str, Any]:
    """
    List patients with pagination and filters.
    Returns envelope: {items: [], total: N, page: M, page_size: S, total_pages: X}
    """
    query = select(Patient)
    filters = []

    if hospital_id:
        filters.append(Patient.hospital_id == hospital_id)
    if is_active is not None:
        filters.append(Patient.is_active == is_active)
    if insurance_type:
        filters.append(Patient.insurance_type == insurance_type)
    if search:
        search_term = f"%{search}%"
        filters.append(
            or_(
                Patient.full_name.ilike(search_term),
                Patient.nik.ilike(search_term),
                Patient.phone.ilike(search_term),
                Patient.email.ilike(search_term)
            )
        )

    if filters:
        query = query.where(*filters)

    # Count total
    count_query = select(Patient.id)
    if filters:
        count_query = count_query.where(*filters)
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    # Apply pagination
    calculated_skip = skip if skip > 0 else (page - 1) * limit
    query = query.order_by(Patient.created_at.desc()).offset(calculated_skip).limit(limit)
    result = await db.execute(query)
    patients = list(result.scalars().all())

    return {
        "items": patients,
        "total": total,
        "page": page,
        "page_size": limit,
        "total_pages": (total + limit - 1) // limit
    }

async def update_patient(db: AsyncSession, patient_id: uuid.UUID, update_data: Dict[str, Any], hospital_id: Optional[uuid.UUID] = None) -> Patient:
    """
    Update a patient with optimistic locking.
    If version is provided in update_data, check it matches current version.
    Increment version on successful update.
    """
    # Get current patient (with hospital_id check if provided)
    patient = await get_patient(db, patient_id, hospital_id)

    # Check version if provided (optimistic locking)
    if 'version' in update_data:
        if update_data['version'] != patient.version:
            raise ConflictException(detail="Stale data: version mismatch. The record has been modified by another process.")
        update_data = dict(update_data)
        update_data['version'] = patient.version + 1

    # Apply updates
    for field, value in update_data.items():
        setattr(patient, field, value)

    try:
        await db.commit()
        await db.refresh(patient)
        return patient
    except IntegrityError as e:
        await db.rollback()
        if 'nik' in str(e.orig).lower():
            raise EntityAlreadyExistsException(entity_name="Patient", conflict_field="nik")
        raise

async def soft_delete_patient(db: AsyncSession, patient_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None) -> Patient:
    """Soft delete a patient by setting is_active=False."""
    patient = await get_patient(db, patient_id, hospital_id)
    patient.is_active = False
    patient.version = patient.version + 1 if patient.version else patient.version
    await db.commit()
    await db.refresh(patient)
    return patient

async def search_patients(
    db: AsyncSession,
    filters: Dict[str, Any],
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    page: int = 1
) -> Dict[str, Any]:
    """
    Search patients with complex filter criteria via POST body.
    Supports nested AND/OR logic per CONTEXT.md.
    """
    # Build query from filter dict
    query = select(Patient)
    where_clauses = []

    # Always enforce hospital_id if provided
    if hospital_id:
        where_clauses.append(Patient.hospital_id == hospital_id)

    # Process filters
    for field, value in filters.items():
        if hasattr(Patient, field) and value is not None:
            if isinstance(value, dict):
                # Handle range queries: {"age_range": {"min": 18, "max": 65}}
                if field.endswith('_range'):
                    min_val = value.get('min')
                    max_val = value.get('max')
                    if min_val is not None:
                        where_clauses.append(getattr(Patient, field.replace('_range', '')) >= min_val)
                    if max_val is not None:
                        where_clauses.append(getattr(Patient, field.replace('_range', '')) <= max_val)
            else:
                where_clauses.append(getattr(Patient, field) == value)

    if where_clauses:
        query = query.where(*where_clauses)

    # Count total
    count_query = select(Patient.id)
    if where_clauses:
        count_query = count_query.where(*where_clauses)
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    # Pagination
    calculated_skip = skip if skip > 0 else (page - 1) * limit
    query = query.order_by(Patient.created_at.desc()).offset(calculated_skip).limit(limit)
    result = await db.execute(query)
    patients = list(result.scalars().all())

    return {
        "items": patients,
        "total": total,
        "page": page,
        "page_size": limit,
        "total_pages": (total + limit - 1) // limit
    }
