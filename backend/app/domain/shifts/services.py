import uuid
from typing import List, Tuple, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException
from app.domain.shifts.models import Shift

async def create_shift(db: AsyncSession, shift_in: dict) -> Shift:
    db_shift = Shift(**shift_in)
    try:
        db.add(db_shift)
        await db.commit()
        await db.refresh(db_shift)
        return db_shift
    except IntegrityError as e:
        await db.rollback()
        raise EntityAlreadyExistsException(entity_name="Shift", conflict_field="name")

async def get_shift(db: AsyncSession, shift_id: uuid.UUID) -> Shift:
    result = await db.execute(select(Shift).filter(Shift.id == shift_id))
    shift = result.scalar_one_or_none()
    if not shift:
        raise EntityNotFoundException(entity_name="Shift", entity_id=shift_id)
    return shift

async def list_shifts(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
) -> Tuple[List[Shift], int]:
    query = select(Shift)
    filters = []

    if is_active is not None:
        filters.append(Shift.is_active == is_active)
    if search:
        search_term = f"%{search}%"
        filters.append(
            Shift.name.ilike(search_term)
        )

    if filters:
        query = query.where(*filters)

    count_query = select(Shift.id)
    if filters:
        count_query = count_query.where(*filters)
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    query = query.order_by(Shift.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    shifts = list(result.scalars().all())

    return shifts, total

async def update_shift(db: AsyncSession, shift_id: uuid.UUID, update_data: dict) -> Shift:
    shift = await get_shift(db, shift_id)
    for field, value in update_data.items():
        setattr(shift, field, value)
    try:
        await db.commit()
        await db.refresh(shift)
    except IntegrityError as e:
        await db.rollback()
        raise

    return shift

async def delete_shift(db: AsyncSession, shift_id: uuid.UUID) -> None:
    shift = await get_shift(db, shift_id)
    await db.delete(shift)
    await db.commit()

async def toggle_shift_status(db: AsyncSession, shift_id: uuid.UUID) -> Shift:
    shift = await get_shift(db, shift_id)
    shift.is_active = not shift.is_active
    await db.commit()
    await db.refresh(shift)
    return shift
