import uuid
from typing import List, Tuple, Optional
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException
from app.domain.departments.models import Department

async def create_department(db: AsyncSession, department_in: dict) -> Department:
    db_department = Department(**department_in)
    try:
        db.add(db_department)
        await db.commit()
        await db.refresh(db_department)
        return db_department
    except IntegrityError as e:
        await db.rollback()
        if 'code' in str(e.orig):
            raise EntityAlreadyExistsException(entity_name="Department", conflict_field="code")
        raise EntityAlreadyExistsException(entity_name="Department", conflict_field="name")

async def get_department(db: AsyncSession, department_id: uuid.UUID) -> Department:
    result = await db.execute(select(Department).filter(Department.id == department_id))
    department = result.scalar_one_or_none()
    if not department:
        raise EntityNotFoundException(entity_name="Department", entity_id=department_id)
    return department

async def list_departments(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
) -> Tuple[List[Department], int]:
    query = select(Department)
    filters = []

    if hospital_id:
        filters.append(Department.hospital_id == hospital_id)
    if is_active is not None:
        filters.append(Department.is_active == is_active)
    if search:
        search_term = f"%{search}%"
        filters.append(
            or_(
                Department.name.ilike(search_term),
                Department.code.ilike(search_term)
            )
        )

    if filters:
        query = query.where(*filters)

    # Count total
    count_query = select(Department.id)
    if filters:
        count_query = count_query.where(*filters)
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    # Paginate
    query = query.order_by(Department.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    departments = list(result.scalars().all())

    return departments, total

async def update_department(db: AsyncSession, department_id: uuid.UUID, update_data: dict) -> Department:
    department = await get_department(db, department_id)
    for field, value in update_data.items():
        setattr(department, field, value)
    try:
        await db.commit()
        await db.refresh(department)
    except IntegrityError as e:
        await db.rollback()
        if 'code' in str(e.orig):
            raise EntityAlreadyExistsException(entity_name="Department", conflict_field="code")
        raise

    return department

async def delete_department(db: AsyncSession, department_id: uuid.UUID) -> None:
    department = await get_department(db, department_id)
    await db.delete(department)
    await db.commit()

async def toggle_department_status(db: AsyncSession, department_id: uuid.UUID) -> Department:
    department = await get_department(db, department_id)
    department.is_active = not department.is_active
    await db.commit()
    await db.refresh(department)
    return department
