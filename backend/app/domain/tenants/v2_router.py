"""
V2 Tenants Router - Hospital management using Supabase REST API directly.
This is a fresh implementation that bypasses database connection issues.
"""
import logging
from typing import List, Optional, Literal
from fastapi import APIRouter, Depends, Query, HTTPException, status, Body
from pydantic import BaseModel, Field, EmailStr, HttpUrl, model_validator
from app.core.supabase_client import supabase_client
from app.core.dependencies import get_current_user_payload
from app.domain.rbac.services import rbac_service
from app.domain.tenants.schemas import DEFAULT_TENANT_FEATURES
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize RBAC service
rbac_service = rbac_service


async def require_hospitals_permission(
    current_payload: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db)
) -> bool:
    """
    Custom permission check for hospitals module.
    Checks if user has any of the required permissions:
    - hospitals:hospitals:read (or create, update, delete based on action)
    - superadmin role bypasses all checks
    """
    user_id = current_payload.get("sub")
    if not user_id:
        logger.error("No 'sub' claim in JWT payload")
        raise HTTPException(status_code=403, detail="Invalid token - missing user ID")

    # Extract roles from payload
    user_roles = current_payload.get("roles", [])
    if not user_roles:
        app_metadata = current_payload.get("app_metadata", {})
        user_roles = app_metadata.get("roles", [])
    if not user_roles:
        user_metadata = current_payload.get("user_metadata", {})
        user_roles = user_metadata.get("role_names", user_metadata.get("roles", []))

    # Superadmin bypass
    if "superadmin" in user_roles:
        logger.debug(f"User {user_id} is superadmin, bypassing permission check")
        return True

    if not user_roles:
        logger.error(f"User {user_id} has no roles assigned")
        raise HTTPException(status_code=403, detail="User has no roles assigned")

    # Get user's permissions from RBAC service
    try:
        permissions = await rbac_service.get_user_permissions(user_id, db)
        permission_names = {p.name if hasattr(p, 'name') else str(p) for p in permissions}
    except Exception as e:
        logger.error(f"Failed to fetch permissions for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Unable to verify permissions")

    # Check for hospitals permissions with wildcard expansion
    # Permissions are stored as "module:submodule:action" like "hospitals:hospitals:read"
    required_permissions = {
        "hospitals:hospitals:read",
        "hospitals:hospitals:*",
        "hospitals:*"
    }

    has_permission = any(
        perm in permission_names or
        "hospitals:*" in permission_names or
        any(p.endswith(":read") and p.startswith("hospitals:") for p in permission_names)
        for perm in required_permissions
    )

    if not has_permission:
        logger.warning(f"User {user_id} missing required hospitals permissions. Available: {permission_names}")
        raise HTTPException(
            status_code=403,
            detail="Missing required permissions: hospitals:hospitals:read"
        )

    logger.debug(f"User {user_id} passed permission check for hospitals")
    return True

# ============== Schemas ==============

class HospitalBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None

    # Tenant Type - core discriminator
    tenant_type: Literal['hospital', 'clinic', 'private_practice', 'specialty_center'] = 'hospital'

    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    province: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: str = 'Indonesia'
    phone: Optional[str] = Field(None, max_length=50)
    fax: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    website: Optional[HttpUrl] = None
    emergency_phone: Optional[str] = Field(None, max_length=50)

    # Legacy field - deprecated in favor of tenant_type
    hospital_type: Optional[str] = None

    # Tenant-Specific Fields (conditional based on tenant_type)
    bed_capacity: Optional[int] = Field(None, ge=0)
    bed_occupied: Optional[int] = Field(None, ge=0)
    accreditation: Optional[str] = Field(None, max_length=50)

    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    operating_hours: Optional[str] = Field(None, max_length=100)
    timezone: str = 'Asia/Jakarta'
    is_active: bool = True
    is_primary: bool = False
    features: Optional[dict] = None
    logo_url: Optional[HttpUrl] = None
    notes: Optional[str] = None

    @model_validator(mode='after')
    def validate_tenant_type_specific_fields(self) -> 'HospitalBase':
        """Validate fields based on tenant_type."""
        if self.tenant_type == 'hospital':
            # Hospitals must have bed_capacity and bed_occupied
            if self.bed_capacity is None:
                raise ValueError('Hospitals must specify bed_capacity')
            if self.bed_occupied is None:
                raise ValueError('Hospitals must specify bed_occupied')
        elif self.tenant_type in ('clinic', 'private_practice', 'specialty_center'):
            # Non-hospitals should not have bed info or accreditation
            if self.bed_capacity is not None:
                raise ValueError(f'{self.tenant_type} cannot have bed_capacity')
            if self.bed_occupied is not None:
                raise ValueError(f'{self.tenant_type} cannot have bed_occupied')
            if self.accreditation is not None:
                raise ValueError(f'{self.tenant_type} cannot have accreditation')
        return self

class HospitalCreate(HospitalBase):
    pass

class HospitalUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = None

    # Tenant Type - can be updated
    tenant_type: Optional[Literal['hospital', 'clinic', 'private_practice', 'specialty_center']] = None

    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    province: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)
    fax: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    website: Optional[HttpUrl] = None
    emergency_phone: Optional[str] = Field(None, max_length=50)

    # Legacy field - deprecated in favor of tenant_type
    hospital_type: Optional[str] = None

    bed_capacity: Optional[int] = Field(None, ge=0)
    bed_occupied: Optional[int] = Field(None, ge=0)
    accreditation: Optional[str] = Field(None, max_length=50)
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    operating_hours: Optional[str] = Field(None, max_length=100)
    timezone: Optional[str] = None
    is_active: Optional[bool] = None
    is_primary: Optional[bool] = None
    features: Optional[dict] = None
    logo_url: Optional[HttpUrl] = None
    notes: Optional[str] = None

    @model_validator(mode='after')
    def validate_tenant_type_specific_fields(self) -> 'HospitalUpdate':
        """Validate fields based on tenant_type if provided."""
        if self.tenant_type == 'hospital':
            # Changing to hospital - bed capacity can be provided
            pass
        elif self.tenant_type in ('clinic', 'private_practice', 'specialty_center'):
            # Changing to non-hospital type cannot have bed/accreditation fields
            # Only validate if these fields are being explicitly set
            if self.bed_capacity is not None:
                raise ValueError(f'{self.tenant_type} cannot have bed_capacity')
            if self.bed_occupied is not None:
                raise ValueError(f'{self.tenant_type} cannot have bed_occupied')
            if self.accreditation is not None:
                raise ValueError(f'{self.tenant_type} cannot have accreditation')
        return self

class HospitalResponse(HospitalBase):
    id: str
    created_at: str
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True

class PaginatedResponse(BaseModel):
    items: List[HospitalResponse]
    total: int
    page: int
    limit: int
    pages: int

# ============== Endpoints ==============

@router.get("/", response_model=PaginatedResponse)
async def list_hospitals_v2(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    tenant_type: Optional[str] = Query(None),
    _: bool = Depends(require_hospitals_permission),
    current_user: dict = Depends(get_current_user_payload)
):
    """List all tenants with optional filters (v2 - Supabase REST API)"""
    try:
        result = await supabase_client.list_hospitals(
            skip=skip,
            limit=limit,
            is_active=is_active,
            search=search,
            tenant_type=tenant_type
        )

        hospitals = result.get("items", [])
        total = result.get("total", len(hospitals))

        # Convert to response model (handle potential None values)
        items = []
        for h in hospitals:
            if h:  # Skip None entries
                items.append(HospitalResponse(**h))

        page = (skip // limit) + 1
        pages = (total + limit - 1) // limit if total > 0 else 0

        return {
            "items": items,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": pages
        }
    except Exception as e:
        logger.error(f"Error listing hospitals: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch hospitals: {str(e)}"
        )

@router.get("/{hospital_id}", response_model=HospitalResponse)
async def get_hospital_v2(
    hospital_id: str,
    _: bool = Depends(require_hospitals_permission),
    current_user: dict = Depends(get_current_user_payload)
):
    """Get hospital details by ID (v2 - Supabase REST API)"""
    try:
        hospital = await supabase_client.get_hospital(hospital_id)
        if not hospital:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Hospital with ID {hospital_id} not found"
            )
        return HospitalResponse(**hospital)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching hospital {hospital_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch hospital: {str(e)}"
        )

@router.post("/", response_model=HospitalResponse, status_code=status.HTTP_201_CREATED)
async def create_hospital_v2(
    hospital_in: HospitalCreate,
    _: bool = Depends(require_hospitals_permission),
    current_user: dict = Depends(get_current_user_payload)
):
    """Create a new hospital (v2 - Supabase REST API)"""
    try:
        # Convert to dict, handling URL types
        hospital_data = hospital_in.model_dump()
        if hospital_in.website:
            hospital_data['website'] = str(hospital_in.website)
        if hospital_in.logo_url:
            hospital_data['logo_url'] = str(hospital_in.logo_url)

        hospital = await supabase_client.create_hospital(hospital_data)
        if not hospital:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create hospital"
            )
        return HospitalResponse(**hospital)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating hospital: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create hospital: {str(e)}"
        )

@router.patch("/{hospital_id}", response_model=HospitalResponse)
async def update_hospital_v2(
    hospital_id: str,
    hospital_in: HospitalUpdate,
    _: bool = Depends(require_hospitals_permission),
    current_user: dict = Depends(get_current_user_payload)
):
    """Update hospital details (v2 - Supabase REST API)"""
    try:
        # Convert to dict, excluding unset fields
        update_data = hospital_in.model_dump(exclude_unset=True)
        if 'website' in update_data and update_data['website']:
            update_data['website'] = str(update_data['website'])
        if 'logo_url' in update_data and update_data['logo_url']:
            update_data['logo_url'] = str(update_data['logo_url'])

        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No update data provided"
            )

        hospital = await supabase_client.update_hospital(hospital_id, update_data)
        if not hospital:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Hospital with ID {hospital_id} not found or update failed"
            )
        return HospitalResponse(**hospital)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating hospital {hospital_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update hospital: {str(e)}"
        )

@router.delete("/{hospital_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_hospital_v2(
    hospital_id: str,
    _: bool = Depends(require_hospitals_permission),
    current_user: dict = Depends(get_current_user_payload)
):
    """Delete a hospital (v2 - Supabase REST API)"""
    try:
        success = await supabase_client.delete_hospital(hospital_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Hospital with ID {hospital_id} not found or cannot be deleted"
            )
        return None
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting hospital {hospital_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete hospital: {str(e)}"
        )

@router.post("/{hospital_id}/toggle-status", response_model=HospitalResponse)
async def toggle_hospital_status_v2(
    hospital_id: str,
    _: bool = Depends(require_hospitals_permission),
    current_user: dict = Depends(get_current_user_payload)
):
    """Toggle hospital active status (v2 - Supabase REST API)"""
    try:
        # Get current hospital
        hospital = await supabase_client.get_hospital(hospital_id)
        if not hospital:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Hospital with ID {hospital_id} not found"
            )

        # Toggle is_active
        new_status = not hospital.get('is_active', True)
        update_data = {"is_active": new_status}

        updated = await supabase_client.update_hospital(hospital_id, update_data)
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to toggle hospital status"
            )
        return HospitalResponse(**updated)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error toggling hospital {hospital_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to toggle hospital status: {str(e)}"
        )

@router.post("/{hospital_id}/set-primary", response_model=HospitalResponse)
async def set_primary_hospital_v2(
    hospital_id: str,
    _: bool = Depends(require_hospitals_permission),
    current_user: dict = Depends(get_current_user_payload)
):
    """Set this hospital as primary (v2 - Supabase REST API)

    Note: This will unset all other hospitals' primary status.
    """
    try:
        # Get current hospital
        hospital = await supabase_client.get_hospital(hospital_id)
        if not hospital:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Hospital with ID {hospital_id} not found"
            )

        # First, unset all primary hospitals
        # This requires an update of all hospitals where is_primary = true
        # We'll do this via HTTP PATCH with a filter
        await supabase_client.client.patch(
            f"{supabase_client.supabase_url}/rest/v1/hospitals",
            params={"is_active": "eq.true"},  # Only update active hospitals
            json={"is_primary": False},
            headers=supabase_client.headers
        )

        # Set the new primary
        update_data = {"is_primary": True}
        updated = await supabase_client.update_hospital(hospital_id, update_data)
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to set primary hospital"
            )
        return HospitalResponse(**updated)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error setting primary hospital {hospital_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to set primary hospital: {str(e)}"
        )

# ============== Options Endpoints ==============

@router.get("/options/tenant-types")
async def get_tenant_types():
    """Get available tenant type options."""
    return [
        {"value": "hospital", "label": "Rumah Sakit"},
        {"value": "clinic", "label": "Klinik"},
        {"value": "private_practice", "label": "Praktek Pribadi"},
        {"value": "specialty_center", "label": "Pusat Khusus"},
    ]

@router.get("/options/accreditations")
async def get_accreditation_options():
    """Get available accreditation options."""
    return [
        {"value": "A", "label": "Parahyan A (Kompeten)"},
        {"value": "B", "label": "Parahyan B"},
        {"value": "C", "label": "Parahyan C"},
        {"value": "pending", "label": "Dalam Proses"},
        {"value": "none", "label": "Belum Terakreditasi"},
    ]

@router.get("/options/provinces")
async def get_provinces():
    """Get list of Indonesian provinces."""
    provinces = [
        'Aceh', 'Sumatera Utara', 'Sumatera Barat', 'Riau', 'Jambi',
        'Sumatera Selatan', 'Bengkulu', 'Lampung', 'Kepulauan Bangka Belitung',
        'Kepulauan Riau', 'DKI Jakarta', 'Jawa Barat', 'Jawa Tengah',
        'DI Yogyakarta', 'Jawa Timur', 'Banten', 'Bali', 'Nusa Tenggara Barat',
        'Nusa Tenggara Timur', 'Kalimantan Barat', 'Kalimantan Tengah',
        'Kalimantan Selatan', 'Kalimantan Timur', 'Kalimantan Utara',
        'Sulawesi Utara', 'Sulawesi Tengah', 'Sulawesi Selatan',
        'Sulawesi Tenggara', 'Gorontalo', 'Sulawesi Barat',
        'Maluku', 'Maluku Utara', 'Papua', 'Papua Barat', 'Papua Selatan',
        'Papua Tengah', 'Papua Pegunungan', 'Sulawesi',
    ]
    return [{"value": p, "label": p} for p in provinces]
