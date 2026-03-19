import uuid
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, Query, Body, status, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.rooms import schemas, services
from app.domain.rooms.models import Room
from app.core.config import settings
import hmac
import hashlib

router = APIRouter()

class LocationSearchRequest(BaseModel):
    """Request body for POST /search endpoint with complex filtering."""
    filters: Dict[str, Any] = {}
    page: int = 1
    page_size: int = 20


async def verify_api_key(request: Request) -> bool:
    """Verify API key for inter-service authentication."""
    api_key = request.headers.get("X-API-Key")
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")
    expected_key = settings.HOSPITAL_ERP_API_KEY or ""
    if not hmac.compare_digest(api_key, expected_key):
        raise HTTPException(status_code=403, detail="Invalid API key")
    return True

@router.post("/", response_model=schemas.RoomResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["rooms:rooms:create"]))])
async def create_room(
    room_in: schemas.RoomCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create a new location/room."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        if not room_in.hospital_id:
            from app.core.exceptions import BadRequestException
            raise BadRequestException(detail="Superadmin must specify hospital_id")
        effective_hospital_id = room_in.hospital_id
    else:
        if room_in.hospital_id and room_in.hospital_id != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot create room for another hospital")
        effective_hospital_id = current_user.hospital_id

    create_data = room_in.model_dump()
    result = await services.create_room(db=db, room_in=create_data, hospital_id=effective_hospital_id)
    await db.commit()
    return result

@router.get("/", dependencies=[Depends(RequirePermissions(["rooms:rooms:read"]))])
async def list_rooms(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
    hospital_id: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    room_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    parent_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """List all rooms/locations with optional filters and pagination."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = uuid.UUID(hospital_id) if hospital_id else None
    else:
        if hospital_id and uuid.UUID(hospital_id) != current_user.hospital_id:
            from app.core.exceptions import ForbiddenException
            raise ForbiddenException(detail="Cannot access data for another hospital")
        effective_hospital_id = current_user.hospital_id

    parent_uuid = uuid.UUID(parent_id) if parent_id else None
    dept_uuid = uuid.UUID(department_id) if department_id else None

    result = await services.list_rooms(
        db=db,
        skip=skip,
        limit=limit,
        hospital_id=effective_hospital_id,
        department_id=dept_uuid,
        room_type=room_type,
        is_active=is_active,
        search=search,
        parent_id=parent_uuid,
        page=page
    )
    return result

@router.post("/search", dependencies=[Depends(RequirePermissions(["rooms:rooms:read"]))])
async def search_rooms_post(
    search_req: LocationSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Search rooms with complex filters via POST body."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = search_req.filters.get('hospital_id')
    else:
        effective_hospital_id = current_user.hospital_id

    result = await services.search_rooms(
        db=db,
        filters=search_req.filters,
        skip=0,
        limit=search_req.page_size,
        hospital_id=effective_hospital_id,
        page=search_req.page
    )
    return result

@router.get("/tree", dependencies=[Depends(RequirePermissions(["rooms:rooms:read"]))])
async def get_room_tree(
    room_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get hierarchical tree of locations (building → floor → room)."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None
    if is_superadmin:
        # Superadmin can optionally filter by hospital_id query param (not implemented for brevity)
        pass

    tree = await services.get_room_tree(db=db, hospital_id=effective_hospital_id, room_type=room_type)
    return tree

@router.get("/{room_id}", response_model=schemas.RoomResponse, dependencies=[Depends(RequirePermissions(["rooms:rooms:read"]))])
async def get_room(
    room_id: uuid.UUID,
    hospital_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific room by ID."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = uuid.UUID(hospital_id) if hospital_id else None
    else:
        effective_hospital_id = current_user.hospital_id

    return await services.get_room(db=db, room_id=room_id, hospital_id=effective_hospital_id)

@router.patch("/{room_id}", response_model=schemas.RoomResponse, dependencies=[Depends(RequirePermissions(["rooms:rooms:update"]))])
async def update_room(
    room_id: uuid.UUID,
    room_in: schemas.RoomUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Update a room with optimistic locking and circular reference prevention."""
    update_data = room_in.model_dump(exclude_unset=True)
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    result = await services.update_room(
        db=db,
        room_id=room_id,
        update_data=update_data,
        hospital_id=effective_hospital_id
    )
    await db.commit()
    return result

@router.delete("/{room_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["rooms:rooms:delete"]))])
async def delete_room(
    room_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Soft delete a room (set is_active=False)."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = current_user.hospital_id if not is_superadmin else None

    await services.soft_delete_room(
        db=db,
        room_id=room_id,
        hospital_id=effective_hospital_id
    )
    return None

@router.post("/{room_id}/toggle-status", response_model=schemas.RoomResponse, dependencies=[Depends(RequirePermissions(["rooms:rooms:update"]))])
async def toggle_room_status(
    room_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Toggle room active status."""
    return await services.toggle_room_status(db=db, room_id=room_id)

@router.get("/options/room-types", dependencies=[Depends(RequirePermissions(["rooms:rooms:read"]))])
async def get_room_types():
    """Get available room type options."""
    return schemas.ROOM_TYPES


# --- Sync endpoints for Inventory integration ---

@router.post("/sync/inventory", response_model=dict, status_code=status.HTTP_202_ACCEPTED)
async def sync_location_from_inventory(
    location_in: schemas.InventoryLocationSync,
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_api_key)
):
    """
    Sync location data from inventory system.
    Maps inventory's locations to ERP's rooms structure.
    """
    try:
        # Check if room (location) already exists by code + hospital
        from sqlalchemy import select
        stmt = select(services.Room).where(
            services.Room.code == location_in.code,
            services.Room.hospital_id == location_in.hospital_id
        )
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        # Build parent_id mapping if provided
        parent_id = location_in.parent_location_id

        # Prepare room data
        room_data = {
            "name": location_in.name,
            "code": location_in.code,
            "room_type": location_in.location_type,  # Map location_type to room_type
            "is_active": location_in.is_active,
            "hospital_id": location_in.hospital_id,
            "parent_id": parent_id,
            "location": location_in.room or location_in.description,  # Map to location field
            "capacity": location_in.floor,  # Optionally map floor to capacity
            "version": 1,
        }

        if existing:
            # Update existing
            for field, value in room_data.items():
                if value is not None:
                    setattr(existing, field, value)
            await db.commit()
            await db.refresh(existing)
            return {
                "action": "updated",
                "room_id": str(existing.id),
                "message": "Location updated as Room"
            }
        else:
            # Create new
            new_room = services.Room(**room_data)
            db.add(new_room)
            await db.commit()
            await db.refresh(new_room)
            return {
                "action": "created",
                "room_id": str(new_room.id),
                "message": "Location created as Room"
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sync failed: {str(e)}")


@router.post("/sync/bulk", response_model=dict)
async def sync_multiple_locations_from_inventory(
    locations: List[schemas.InventoryLocationSync],
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_api_key)
):
    """Bulk sync multiple locations from inventory."""
    results = {"created": 0, "updated": 0, "errors": []}
    for loc in locations:
        try:
            sync_result = await sync_location_from_inventory(loc, db, _)
            if sync_result["action"] == "created":
                results["created"] += 1
            else:
                results["updated"] += 1
        except HTTPException as e:
            results["errors"].append({
                "code": loc.code,
                "error": e.detail
            })
        except Exception as e:
            results["errors"].append({
                "code": loc.code,
                "error": str(e)
            })
    return results

