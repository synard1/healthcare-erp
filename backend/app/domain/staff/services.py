import uuid
from typing import List, Dict, Tuple, Optional, Any
from sqlalchemy import select, or_, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException, ConflictException
from app.domain.staff.models import Staff

async def create_staff(db: AsyncSession, staff_in: Dict[str, Any], hospital_id: uuid.UUID) -> Dict[str, Any]:
    """Create a new staff member with hospital_id enforced."""
    create_data = dict(staff_in)
    create_data['hospital_id'] = hospital_id
    create_data['version'] = 1  # Initial version

    db_staff = Staff(**create_data)
    db.add(db_staff)
    try:
        await db.commit()
        await db.refresh(db_staff)
        return db_staff
    except IntegrityError as e:
        await db.rollback()
        if 'nip' in str(e.orig).lower() or 'nip' in str(e.orig):
            raise EntityAlreadyExistsException(entity_name="Staff", conflict_field="nip")
        raise

async def get_staff(db: AsyncSession, staff_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None) -> Staff:
    """Get a staff member by ID, optionally filtering by hospital_id."""
    query = select(Staff).filter(Staff.id == staff_id)
    if hospital_id:
        query = query.filter(Staff.hospital_id == hospital_id)
    result = await db.execute(query)
    staff = result.scalar_one_or_none()
    if not staff:
        raise EntityNotFoundException(entity_name="Staff", entity_id=staff_id)
    return staff

async def list_staff(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    department_id: Optional[uuid.UUID] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    page: int = 1
) -> Dict[str, Any]:
    """
    List staff with pagination and filters.
    Returns envelope: {items: [], total: N, page: M, page_size: S, total_pages: X}
    """
    query = select(Staff)
    filters = []

    if hospital_id:
        filters.append(Staff.hospital_id == hospital_id)
    if department_id:
        filters.append(Staff.department_id == department_id)
    if is_active is not None:
        filters.append(Staff.is_active == is_active)
    if search:
        search_term = f"%{search}%"
        filters.append(
            or_(
                Staff.full_name.ilike(search_term),
                Staff.nip.ilike(search_term),
                Staff.phone.ilike(search_term),
                Staff.email.ilike(search_term)
            )
        )

    if filters:
        query = query.where(*filters)

    # Count total
    count_query = select(Staff.id)
    if filters:
        count_query = count_query.where(*filters)
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    # Apply pagination
    calculated_skip = skip if skip > 0 else (page - 1) * limit
    query = query.order_by(Staff.created_at.desc()).offset(calculated_skip).limit(limit)
    result = await db.execute(query)
    staff_list = list(result.scalars().all())

    return {
        "items": staff_list,
        "total": total,
        "page": page,
        "page_size": limit,
        "total_pages": (total + limit - 1) // limit
    }

async def update_staff(db: AsyncSession, staff_id: uuid.UUID, update_data: Dict[str, Any], hospital_id: Optional[uuid.UUID] = None) -> Staff:
    """
    Update a staff member with optimistic locking.
    Check version if provided; increment version on update.
    """
    staff = await get_staff(db, staff_id, hospital_id)

    if 'version' in update_data:
        if update_data['version'] != staff.version:
            raise ConflictException(detail="Stale data: version mismatch.")
        update_data = dict(update_data)
        update_data['version'] = staff.version + 1

    for field, value in update_data.items():
        setattr(staff, field, value)

    try:
        await db.commit()
        await db.refresh(staff)
        return staff
    except IntegrityError as e:
        await db.rollback()
        if 'nip' in str(e.orig).lower():
            raise EntityAlreadyExistsException(entity_name="Staff", conflict_field="nip")
        raise

async def soft_delete_staff(db: AsyncSession, staff_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None) -> Staff:
    """Soft delete a staff member by setting is_active=False."""
    staff = await get_staff(db, staff_id, hospital_id)
    staff.is_active = False
    staff.version = staff.version + 1 if staff.version else staff.version
    await db.commit()
    await db.refresh(staff)
    return staff

async def search_staff(
    db: AsyncSession,
    filters: Dict[str, Any],
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    page: int = 1
) -> Dict[str, Any]:
    """
    Search staff with complex filter criteria via POST body.
    """
    query = select(Staff)
    where_clauses = []

    if hospital_id:
        where_clauses.append(Staff.hospital_id == hospital_id)

    for field, value in filters.items():
        if hasattr(Staff, field) and value is not None:
            if isinstance(value, dict):
                if field.endswith('_range'):
                    min_val = value.get('min')
                    max_val = value.get('max')
                    if min_val is not None:
                        where_clauses.append(getattr(Staff, field.replace('_range', '')) >= min_val)
                    if max_val is not None:
                        where_clauses.append(getattr(Staff, field.replace('_range', '')) <= max_val)
            else:
                where_clauses.append(getattr(Staff, field) == value)

    if where_clauses:
        query = query.where(*where_clauses)

    count_query = select(Staff.id)
    if where_clauses:
        count_query = count_query.where(*where_clauses)
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    calculated_skip = skip if skip > 0 else (page - 1) * limit
    query = query.order_by(Staff.created_at.desc()).offset(calculated_skip).limit(limit)
    result = await db.execute(query)
    staff_list = list(result.scalars().all())

    return {
        "items": staff_list,
        "total": total,
        "page": page,
        "page_size": limit,
        "total_pages": (total + limit - 1) // limit
    }
