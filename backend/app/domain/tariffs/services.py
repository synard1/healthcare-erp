import uuid
from typing import List, Tuple, Optional
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException
from app.domain.tariffs.models import Tariff

async def create_tariff(db: AsyncSession, tariff_in: dict) -> Tariff:
    db_tariff = Tariff(**tariff_in)
    try:
        db.add(db_tariff)
        await db.commit()
        await db.refresh(db_tariff)
        return db_tariff
    except IntegrityError as e:
        await db.rollback()
        if 'code' in str(e.orig):
            raise EntityAlreadyExistsException(entity_name="Tariff", conflict_field="code")
        raise

async def get_tariff(db: AsyncSession, tariff_id: uuid.UUID) -> Tariff:
    result = await db.execute(select(Tariff).filter(Tariff.id == tariff_id))
    tariff = result.scalar_one_or_none()
    if not tariff:
        raise EntityNotFoundException(entity_name="Tariff", entity_id=tariff_id)
    return tariff

async def list_tariffs(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    category: Optional[str] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
) -> Tuple[List[Tariff], int]:
    query = select(Tariff)
    filters = []

    if hospital_id:
        filters.append(Tariff.hospital_id == hospital_id)
    if category:
        filters.append(Tariff.category == category)
    if is_active is not None:
        filters.append(Tariff.is_active == is_active)
    if search:
        search_term = f"%{search}%"
        filters.append(
            or_(
                Tariff.name.ilike(search_term),
                Tariff.code.ilike(search_term),
                Tariff.description.ilike(search_term)
            )
        )

    if filters:
        query = query.where(*filters)

    count_query = select(Tariff.id)
    if filters:
        count_query = count_query.where(*filters)
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    query = query.order_by(Tariff.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    tariffs = list(result.scalars().all())

    return tariffs, total

async def update_tariff(db: AsyncSession, tariff_id: uuid.UUID, update_data: dict) -> Tariff:
    tariff = await get_tariff(db, tariff_id)
    for field, value in update_data.items():
        setattr(tariff, field, value)
    try:
        await db.commit()
        await db.refresh(tariff)
    except IntegrityError as e:
        await db.rollback()
        if 'code' in str(e.orig):
            raise EntityAlreadyExistsException(entity_name="Tariff", conflict_field="code")
        raise

    return tariff

async def delete_tariff(db: AsyncSession, tariff_id: uuid.UUID) -> None:
    tariff = await get_tariff(db, tariff_id)
    await db.delete(tariff)
    await db.commit()

async def toggle_tariff_status(db: AsyncSession, tariff_id: uuid.UUID) -> Tariff:
    tariff = await get_tariff(db, tariff_id)
    tariff.is_active = not tariff.is_active
    await db.commit()
    await db.refresh(tariff)
    return tariff
