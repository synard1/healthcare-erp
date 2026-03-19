import uuid
from datetime import datetime
from typing import Optional, Dict, Any, Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, model_validator

class HospitalBase(BaseModel):
    # Basic Info
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None

    # Tenant Type - core discriminator
    tenant_type: Literal['hospital', 'clinic', 'private_practice', 'specialty_center'] = 'hospital'

    # Contact Info
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    province: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: str = 'Indonesia'

    # Contact Numbers
    phone: Optional[str] = Field(None, max_length=50)
    fax: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    website: Optional[HttpUrl] = None
    emergency_phone: Optional[str] = Field(None, max_length=50)

    # Medical Info (hospital-specific, nullable for other types)
    hospital_type: Optional[str] = None  # general, specialty, emergency (deprecated, use tenant_type)
    bed_capacity: Optional[int] = Field(None, ge=0)
    bed_occupied: Optional[int] = Field(None, ge=0)
    accreditation: Optional[str] = Field(None, max_length=50)
    accreditation_expiry: Optional[datetime] = None

    # Business Info
    tax_id: Optional[str] = Field(None, max_length=50)  # NPWP
    business_license: Optional[str] = Field(None, max_length=100)  # SIUP/NIB
    license_expiry: Optional[datetime] = None

    # Location Coordinates
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)

    # Operating Hours
    operating_hours: Optional[str] = Field(None, max_length=100)
    timezone: str = 'Asia/Jakarta'

    # Settings
    is_active: bool = True
    is_primary: bool = False

    # Features/Modules - JSONB for SaaS multi-tenant
    features: Optional[Dict[str, bool]] = None

    # Metadata
    logo_url: Optional[HttpUrl] = None
    notes: Optional[str] = None

    @model_validator(mode='after')
    def validate_tenant_type_specific_fields(self) -> 'HospitalBase':
        """Validate fields based on tenant_type."""
        if self.tenant_type == 'hospital':
            # Hospitals must have bed_capacity (can be 0 but must be provided)
            if self.bed_capacity is None:
                raise ValueError('Hospitals must specify bed_capacity')
            if self.bed_occupied is None:
                raise ValueError('Hospitals must specify bed_occupied')
        elif self.tenant_type in ('clinic', 'private_practice', 'specialty_center'):
            # Non-hospitals should not have bed info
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
    # Basic Info
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = None

    # Tenant Type - can be updated
    tenant_type: Optional[Literal['hospital', 'clinic', 'private_practice', 'specialty_center']] = None

    # Contact Info
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    province: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: Optional[str] = None

    # Contact Numbers
    phone: Optional[str] = Field(None, max_length=50)
    fax: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    website: Optional[str] = None
    emergency_phone: Optional[str] = Field(None, max_length=50)

    # Medical Info
    hospital_type: Optional[str] = None
    bed_capacity: Optional[int] = Field(None, ge=0)
    bed_occupied: Optional[int] = Field(None, ge=0)
    accreditation: Optional[str] = Field(None, max_length=50)
    accreditation_expiry: Optional[datetime] = None

    # Business Info
    tax_id: Optional[str] = Field(None, max_length=50)
    business_license: Optional[str] = Field(None, max_length=100)
    license_expiry: Optional[datetime] = None

    # Location Coordinates
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)

    # Operating Hours
    operating_hours: Optional[str] = Field(None, max_length=100)
    timezone: Optional[str] = None

    # Settings
    is_active: Optional[bool] = None
    is_primary: Optional[bool] = None

    # Features/Modules
    features: Optional[Dict[str, bool]] = None

    # Metadata
    logo_url: Optional[str] = None
    notes: Optional[str] = None

    @model_validator(mode='after')
    def validate_tenant_type_specific_fields(self) -> 'HospitalUpdate':
        """Validate fields based on tenant_type if provided."""
        if self.tenant_type == 'hospital':
            # Changing to hospital requires bed capacity if bed_capacity is being updated
            # We don't enforce here because it's an update, not create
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
    id: uuid.UUID
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)

# Tenant type options for frontend (replaces HOSPITAL_TYPES)
TENANT_TYPES = [
    {'value': 'hospital', 'label': 'Rumah Sakit'},
    {'value': 'clinic', 'label': 'Klinik'},
    {'value': 'private_practice', 'label': 'Praktek Pribadi'},
    {'value': 'specialty_center', 'label': 'Pusat Khusus'},
]

ACCREDITATION_OPTIONS = [
    {'value': 'A', 'label': 'Parahyan A (Kompeten)'},
    {'value': 'B', 'label': 'Parahyan B'},
    {'value': 'C', 'label': 'Parahyan C'},
    {'value': 'pending', 'label': 'Dalam Proses'},
    {'value': 'none', 'label': 'Belum Terakreditasi'},
]

# Indonesian provinces
INDONESIAN_PROVINCES = [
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

# Available features/modules for hospitals
HOSPITAL_FEATURES = {
    'dashboard': {'label': 'Dashboard & Analytics', 'description': 'Main dashboard and reporting'},
    'patients': {'label': 'Patient Records (EMR)', 'description': 'Electronic Medical Records'},
    'appointments': {'label': 'Appointments', 'description': 'Scheduling and appointments'},
    'billing': {'label': 'Billing & Invoicing', 'description': 'Invoices, payments, claims'},
    'pharmacy': {'label': 'Pharmacy', 'description': 'Pharmacy management'},
    'lab': {'label': 'Laboratory', 'description': 'Lab tests and results'},
    'radiology': {'label': 'Radiology', 'description': 'Medical imaging (RIS/PACS)'},
    'finance': {'label': 'Finance', 'description': 'Financial management'},
    'hr': {'label': 'Human Resources', 'description': 'HR and payroll'},
    'inventory': {'label': 'Inventory', 'description': 'Inventory and procurement'},
    'reports': {'label': 'Reports', 'description': 'Reports and analytics'},
    'settings': {'label': 'Settings', 'description': 'System settings'},
    'audit': {'label': 'Audit Logs', 'description': 'Activity logging'},
}

# Default features for new tenants by type
DEFAULT_TENANT_FEATURES = {
    'hospital': {
        'dashboard': True,
        'patients': True,
        'appointments': True,
        'billing': True,
        'pharmacy': True,
        'lab': True,
        'radiology': True,
        'finance': True,
        'hr': True,
        'inventory': True,
        'reports': True,
        'settings': True,
        'audit': True,
    },
    'clinic': {
        'dashboard': True,
        'patients': True,
        'appointments': True,
        'billing': True,
        'pharmacy': False,  # Clinics typically don't have full pharmacy
        'lab': False,
        'radiology': False,
        'finance': True,
        'hr': True,
        'inventory': True,
        'reports': True,
        'settings': True,
        'audit': True,
    },
    'private_practice': {
        'dashboard': True,
        'patients': True,
        'appointments': True,
        'billing': True,
        'pharmacy': False,
        'lab': False,
        'radiology': False,
        'finance': True,
        'hr': False,  # Small practice may not need full HR
        'inventory': False,
        'reports': True,
        'settings': True,
        'audit': True,
    },
    'specialty_center': {
        'dashboard': True,
        'patients': True,
        'appointments': True,
        'billing': True,
        'pharmacy': False,
        'lab': True,  # Specialty centers may have specific lab capabilities
        'radiology': True,  # Imaging centers
        'finance': True,
        'hr': True,
        'inventory': True,
        'reports': True,
        'settings': True,
        'audit': True,
    },
}
