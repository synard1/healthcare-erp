import uuid
from typing import List, Dict, Tuple, Optional, Any
from sqlalchemy import select, or_, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException, ConflictException
from app.domain.rooms.models import Room

def _build_path(parent_id: Optional[uuid.UUID], existing_path: Optional[str] = None) -> str:
    """Build hierarchical path for location."""
    if existing_path:
        return existing_path
    if parent_id:
        return f"{parent_id}"
    return ""

async def _check_circular_reference(db: AsyncSession, parent_id: uuid.UUID, room_id: uuid.UUID) -> bool:
    """Check if setting this parent would create a circular reference."""
    current = parent_id
    visited = set()
    while current:
        if current == room_id:
            return True
        if current in visited:
            break
        visited.add(current)
        room = await get_room(db, current)
        current = room.parent_id
    return False

async def create_room(db: AsyncSession, room_in: Dict[str, Any], hospital_id: uuid.UUID, user_id: Optional[uuid.UUID] = None) -> Dict[str, Any]:
    """Create a new location/room with hierarchical parent support."""
    create_data = dict(room_in)
    create_data['hospital_id'] = hospital_id
    create_data['version'] = 1

    # Handle parent relationship and path
    parent_id = create_data.get('parent_id')
    if parent_id:
        # Verify parent exists and belongs to same hospital
        parent = await get_room(db, uuid.UUID(str(parent_id)), hospital_id)
        # Check for circular reference (can't be own descendant)
        create_data['path'] = f"{parent.path}/{parent_id}" if parent.path else f"{parent_id}"

    db_room = Room(**create_data)
    db.add(db_room)
    try:
        await db.commit()
        await db.refresh(db_room)
        return db_room
    except IntegrityError as e:
        await db.rollback()
        if 'code' in str(e.orig).lower():
            raise EntityAlreadyExistsException(entity_name="Room", conflict_field="code")
        raise

async def get_room(db: AsyncSession, room_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None) -> Room:
    """Get a room by ID, optionally filtering by hospital_id."""
    query = select(Room).filter(Room.id == room_id)
    if hospital_id:
        query = query.filter(Room.hospital_id == hospital_id)
    result = await db.execute(query)
    room = result.scalar_one_or_none()
    if not room:
        raise EntityNotFoundException(entity_name="Room", entity_id=room_id)
    return room

async def list_rooms(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    department_id: Optional[uuid.UUID] = None,
    room_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    parent_id: Optional[uuid.UUID] = None,
    page: int = 1
) -> List[Room]:
    """
    List rooms with pagination and filters.
    Returns: List[Room] - raw array for frontend compatibility.
    Pagination metadata is available via query parameters but not returned.
    """
    query = select(Room)
    filters = []

    if hospital_id:
        filters.append(Room.hospital_id == hospital_id)
    if department_id:
        filters.append(Room.department_id == department_id)
    if room_type:
        filters.append(Room.room_type == room_type)
    if is_active is not None:
        filters.append(Room.is_active == is_active)
    if parent_id is not None:
        filters.append(Room.parent_id == parent_id)
    if search:
        search_term = f"%{search}%"
        filters.append(
            or_(
                Room.name.ilike(search_term),
                Room.code.ilike(search_term),
                Room.location.ilike(search_term)
            )
        )

    if filters:
        query = query.where(*filters)

    calculated_skip = skip if skip > 0 else (page - 1) * limit
    query = query.order_by(Room.created_at.desc()).offset(calculated_skip).limit(limit)
    result = await db.execute(query)
    rooms = list(result.scalars().all())

    return rooms

async def update_room(db: AsyncSession, room_id: uuid.UUID, update_data: Dict[str, Any], hospital_id: Optional[uuid.UUID] = None) -> Room:
    """Update a room with optimistic locking."""
    room = await get_room(db, room_id, hospital_id)

    if 'version' in update_data:
        if update_data['version'] != room.version:
            raise ConflictException(detail="Stale data: version mismatch.")
        update_data = dict(update_data)
        update_data['version'] = room.version + 1

    # If parent_id is being updated, check for circular reference
    if 'parent_id' in update_data and update_data['parent_id']:
        parent_id = uuid.UUID(str(update_data['parent_id'])) if isinstance(update_data['parent_id'], str) else update_data['parent_id']
        if parent_id == room_id:
            raise ValueError("Cannot set parent to self")
        is_circular = await _check_circular_reference(db, parent_id, room_id)
        if is_circular:
            raise ValueError("Circular reference detected")

        # Update path based on new parent
        parent = await get_room(db, parent_id, hospital_id)
        update_data['path'] = f"{parent.path}/{parent_id}" if parent.path else f"{parent_id}"

    for field, value in update_data.items():
        setattr(room, field, value)

    try:
        await db.commit()
        await db.refresh(room)
        return room
    except IntegrityError as e:
        await db.rollback()
        if 'code' in str(e.orig).lower():
            raise EntityAlreadyExistsException(entity_name="Room", conflict_field="code")
        raise

async def soft_delete_room(db: AsyncSession, room_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None) -> Room:
    """Soft delete a room (set is_active=False)."""
    room = await get_room(db, room_id, hospital_id)
    room.is_active = False
    room.version = room.version + 1 if room.version else room.version
    await db.commit()
    await db.refresh(room)
    return room

async def get_room_tree(db: AsyncSession, hospital_id: uuid.UUID, room_type: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Build hierarchical tree structure for locations.
    Returns list of root nodes with nested children.
    """
    # Get all rooms for this hospital
    query = select(Room).filter(Room.hospital_id == hospital_id)
    if room_type:
        query = query.filter(Room.room_type == room_type)
    result = await db.execute(query)
    all_rooms = result.scalars().all()

    # Build lookup
    room_map = {room.id: room for room in all_rooms}
    children_map = {}

    # Organize by parent_id
    for room in all_rooms:
        parent_id = room.parent_id
        if parent_id not in children_map:
            children_map[parent_id] = []
        children_map[parent_id].append(room)

    def build_node(room: Room) -> Dict[str, Any]:
        node = {
            "id": room.id,
            "name": room.name,
            "code": room.code,
            "room_type": room.room_type,
            "capacity": room.capacity,
            "location": room.location,
            "parent_id": str(room.parent_id) if room.parent_id else None,
            "is_active": room.is_active,
            "hospital_id": str(room.hospital_id),
            "children": []
        }
        if room.id in children_map:
            for child in children_map[room.id]:
                if child.is_active:  # Only include active children by default
                    node["children"].append(build_node(child))
        return node

    # Build tree from roots (parent_id is None)
    tree = []
    for room in all_rooms:
        if room.parent_id is None and room.is_active:
            tree.append(build_node(room))

    return tree

async def search_rooms(
    db: AsyncSession,
    filters: Dict[str, Any],
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = None,
    page: int = 1
) -> Dict[str, Any]:
    """
    Search rooms with complex filter criteria via POST body.
    """
    query = select(Room)
    where_clauses = []

    if hospital_id:
        where_clauses.append(Room.hospital_id == hospital_id)

    for field, value in filters.items():
        if hasattr(Room, field) and value is not None:
            if isinstance(value, dict):
                if field.endswith('_range'):
                    min_val = value.get('min')
                    max_val = value.get('max')
                    if min_val is not None:
                        where_clauses.append(getattr(Room, field.replace('_range', '')) >= min_val)
                    if max_val is not None:
                        where_clauses.append(getattr(Room, field.replace('_range', '')) <= max_val)
            else:
                where_clauses.append(getattr(Room, field) == value)

    if where_clauses:
        query = query.where(*where_clauses)

    count_query = select(Room.id)
    if where_clauses:
        count_query = count_query.where(*where_clauses)
    count_result = await db.execute(count_query)
    total = len(count_result.all())

    calculated_skip = skip if skip > 0 else (page - 1) * limit
    query = query.order_by(Room.created_at.desc()).offset(calculated_skip).limit(limit)
    result = await db.execute(query)
    rooms = list(result.scalars().all())

    return {
        "items": rooms,
        "total": total,
        "page": page,
        "page_size": limit,
        "total_pages": (total + limit - 1) // limit
    }
