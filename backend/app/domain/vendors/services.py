import uuid
from typing import List, Tuple, Optional
from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException
from app.domain.vendors.models import Vendor


async def create_vendor(db: AsyncSession, vendor_in: dict) -> Vendor:
    """Create a new vendor."""
    db_vendor = Vendor(**vendor_in)
    try:
        db.add(db_vendor)
        await db.commit()
        await db.refresh(db_vendor)
        return db_vendor
    except IntegrityError as e:
        await db.rollback()
        if 'code' in str(e.orig):
            raise EntityAlreadyExistsException(entity_name="Vendor", conflict_field="code")
        raise EntityAlreadyExistsException(entity_name="Vendor", conflict_field="name")


async def get_vendor(db: AsyncSession, vendor_id: uuid.UUID) -> Vendor:
    """Get a specific vendor by ID."""
    result = await db.execute(select(Vendor).filter(Vendor.id == vendor_id))
    vendor = result.scalar_one_or_none()
    if not vendor:
        raise EntityNotFoundException(entity_name="Vendor", entity_id=vendor_id)
    return vendor


async def list_vendors(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
) -> Tuple[List[Vendor], int]:
    """List all vendors with optional filters."""
    query = select(Vendor)
    filters = []

    if hospital_id:
        filters.append(Vendor.hospital_id == hospital_id)
    if is_active is not None:
        filters.append(Vendor.is_active == is_active)
    if search:
        search_term = f"%{search}%"
        filters.append(
            or_(
                Vendor.name.ilike(search_term),
                Vendor.code.ilike(search_term),
                Vendor.contact_name.ilike(search_term)
            )
        )

    if filters:
        query = query.where(*filters)

    # Count total
    count_query = select(Vendor.id)
    if filters:
        count_query = count_query.where(*filters)
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    # Paginate
    query = query.order_by(Vendor.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    vendors = list(result.scalars().all())

    return vendors, total


async def update_vendor(db: AsyncSession, vendor_id: uuid.UUID, update_data: dict) -> Vendor:
    """Update a vendor."""
    vendor = await get_vendor(db, vendor_id)
    for field, value in update_data.items():
        setattr(vendor, field, value)
    try:
        await db.commit()
        await db.refresh(vendor)
    except IntegrityError as e:
        await db.rollback()
        if 'code' in str(e.orig):
            raise EntityAlreadyExistsException(entity_name="Vendor", conflict_field="code")
    return vendor


async def delete_vendor(db: AsyncSession, vendor_id: uuid.UUID) -> None:
    """Delete a vendor (hard delete)."""
    vendor = await get_vendor(db, vendor_id)
    await db.delete(vendor)
    await db.commit()
