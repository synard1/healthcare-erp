import uuid
from datetime import date
from typing import List, Tuple, Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import EntityNotFoundException
from app.domain.attendance.models import Attendance

async def create_attendance(db: AsyncSession, attendance_in: dict) -> Attendance:
    db_attendance = Attendance(**attendance_in)
    db.add(db_attendance)
    await db.commit()
    await db.refresh(db_attendance)
    return db_attendance

async def get_attendance(db: AsyncSession, attendance_id: uuid.UUID) -> Attendance:
    result = await db.execute(select(Attendance).filter(Attendance.id == attendance_id))
    attendance = result.scalar_one_or_none()
    if not attendance:
        raise EntityNotFoundException(entity_name="Attendance", entity_id=attendance_id)
    return attendance

async def list_attendance(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    staff_id: Optional[uuid.UUID] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    status: Optional[str] = None,
) -> Tuple[List[Attendance], int]:
    query = select(Attendance).join(Attendance.staff)
    filters = []

    if hospital_id:
        filters.append(Attendance.staff.has(hospital_id=hospital_id))
    if staff_id:
        filters.append(Attendance.staff_id == staff_id)
    if date_from:
        filters.append(Attendance.date >= date_from)
    if date_to:
        filters.append(Attendance.date <= date_to)
    if status:
        filters.append(Attendance.status == status)

    if filters:
        query = query.where(and_(*filters))

    count_query = select(Attendance.id).join(Attendance.staff)
    if filters:
        count_query = count_query.where(and_(*filters))
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    query = query.order_by(Attendance.date.desc(), Attendance.staff_id).offset(skip).limit(limit)
    result = await db.execute(query)
    attendances = list(result.scalars().all())

    return attendances, total

async def update_attendance(db: AsyncSession, attendance_id: uuid.UUID, update_data: dict) -> Attendance:
    attendance = await get_attendance(db, attendance_id)
    for field, value in update_data.items():
        setattr(attendance, field, value)
    await db.commit()
    await db.refresh(attendance)
    return attendance

async def delete_attendance(db: AsyncSession, attendance_id: uuid.UUID) -> None:
    attendance = await get_attendance(db, attendance_id)
    await db.delete(attendance)
    await db.commit()
