import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, AliasChoices


# ==================== PRODUCT SCHEMAS ====================

class ProductBase(BaseModel):
    name: str
    sku: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    is_active: bool = True
    is_core: bool = False
    sort_order: int = 0
    price_monthly: Optional[float] = None
    price_yearly: Optional[float] = None


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    sku: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    is_active: Optional[bool] = None
    is_core: Optional[bool] = None
    sort_order: Optional[int] = None
    price_monthly: Optional[float] = None
    price_yearly: Optional[float] = None


class ProductResponse(ProductBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    modules: List["ModuleResponse"] = []

    model_config = ConfigDict(from_attributes=True)


# ==================== MODULE SCHEMAS ====================

class ModuleBase(BaseModel):
    name: str
    label: str
    description: Optional[str] = None
    icon: Optional[str] = None
    path: Optional[str] = None
    feature_key: Optional[str] = None
    is_active: bool = True
    is_addon: bool = False
    addon_price_monthly: Optional[float] = None
    addon_price_yearly: Optional[float] = None
    category: Optional[str] = None
    sort_order: int = 0


class ModuleCreate(ModuleBase):
    product_id: Optional[uuid.UUID] = None


class ModuleUpdate(BaseModel):
    name: Optional[str] = None
    label: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    path: Optional[str] = None
    feature_key: Optional[str] = None
    is_active: Optional[bool] = None
    is_addon: Optional[bool] = None
    addon_price_monthly: Optional[float] = None
    addon_price_yearly: Optional[float] = None
    category: Optional[str] = None
    sort_order: Optional[int] = None
    product_id: Optional[uuid.UUID] = None


class ModuleResponse(ModuleBase):
    id: uuid.UUID
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    product_id: Optional[uuid.UUID] = None
    product: Optional["ProductResponse"] = None
    sub_modules: List["SubModuleResponse"] = []

    model_config = ConfigDict(from_attributes=True)


# ==================== SUB MODULE SCHEMAS ====================

class SubModuleBase(BaseModel):
    module_id: uuid.UUID
    name: str
    label: str
    description: Optional[str] = None
    icon: Optional[str] = None
    path: Optional[str] = None
    sort_order: int = 0
    is_active: bool = True


class SubModuleCreate(SubModuleBase):
    pass


class SubModuleUpdate(BaseModel):
    name: Optional[str] = None
    label: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    path: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class SubModuleResponse(SubModuleBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    module: Optional[ModuleResponse] = None
    features: List["FeatureResponse"] = []

    model_config = ConfigDict(from_attributes=True)


# ==================== FEATURE SCHEMAS ====================

class FeatureBase(BaseModel):
    sub_module_id: Optional[uuid.UUID] = None
    name: str
    label: str
    description: Optional[str] = None
    icon: Optional[str] = None
    path: Optional[str] = None
    is_premium: bool = False
    is_active: bool = True
    sort_order: int = 0
    tier_level: int = 1  # 1=basic, 2=standard, 3=professional, 4=enterprise, 5=ultimate


class FeatureCreate(FeatureBase):
    pass


class FeatureUpdate(BaseModel):
    sub_module_id: Optional[uuid.UUID] = None
    name: Optional[str] = None
    label: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    path: Optional[str] = None
    is_premium: Optional[bool] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None
    tier_level: Optional[int] = None


class FeatureResponse(FeatureBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    sub_module: Optional[SubModuleResponse] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== PERMISSION SCHEMAS ====================

class PermissionBase(BaseModel):
    name: str
    description: Optional[str] = None
    module: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices('module', 'module_name'),
        serialization_alias='module',
    )
    category_name: Optional[str] = None
    permission_group: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices('permission_group', 'permission_group_name'),
        serialization_alias='permission_group',
    )
    module_id: Optional[uuid.UUID] = None
    feature_id: Optional[uuid.UUID] = None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class PermissionCreate(PermissionBase):
    pass


class PermissionUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    module: Optional[str] = None
    category_name: Optional[str] = None
    permission_group: Optional[str] = None
    module_id: Optional[uuid.UUID] = None
    feature_id: Optional[uuid.UUID] = None


class PermissionResponse(PermissionBase):
    id: uuid.UUID
    module_ref: Optional[ModuleResponse] = None
    feature_ref: Optional[FeatureResponse] = None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


# ==================== HOSPITAL SUBSCRIPTION SCHEMAS ====================

# Simple Hospital Response (for subscription context)
class HospitalSimpleResponse(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    
    model_config = ConfigDict(from_attributes=True)


class HospitalSubscriptionBase(BaseModel):
    hospital_id: uuid.UUID
    product_id: uuid.UUID
    status: str = "active"
    plan_type: str = "monthly"
    base_price: Optional[float] = None
    discount_percent: Optional[float] = 0
    trial_ends_at: Optional[datetime] = None
    auto_renew: bool = True
    notes: Optional[str] = None
    valid_until: Optional[datetime] = None


class HospitalSubscriptionCreate(HospitalSubscriptionBase):
    pass


class HospitalSubscriptionUpdate(BaseModel):
    status: Optional[str] = None
    plan_type: Optional[str] = None
    base_price: Optional[float] = None
    discount_percent: Optional[float] = None
    trial_ends_at: Optional[datetime] = None
    auto_renew: Optional[bool] = None
    notes: Optional[str] = None
    valid_until: Optional[datetime] = None


class HospitalSubscriptionResponse(HospitalSubscriptionBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    valid_from: datetime
    hospital: Optional[HospitalSimpleResponse] = None
    product: Optional[ProductResponse] = None
    addons: List["HospitalAddonResponse"] = []

    model_config = ConfigDict(from_attributes=True)


# ==================== PRODUCT MODULE SCHEMAS ====================

class ProductModuleBase(BaseModel):
    product_id: uuid.UUID
    module_id: uuid.UUID
    is_included: bool = True
    is_optional: bool = False
    sort_order: int = 0


class ProductModuleCreate(ProductModuleBase):
    pass


class ProductModuleResponse(ProductModuleBase):
    id: uuid.UUID
    created_at: Optional[datetime] = None
    module: Optional[ModuleResponse] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== HOSPITAL ADDON SCHEMAS ====================

class HospitalAddonBase(BaseModel):
    hospital_id: uuid.UUID
    module_id: uuid.UUID
    subscription_id: Optional[uuid.UUID] = None
    status: str = "active"
    price_monthly: Optional[float] = None
    price_yearly: Optional[float] = None
    notes: Optional[str] = None
    expires_at: Optional[datetime] = None


class HospitalAddonCreate(HospitalAddonBase):
    pass


class HospitalAddonUpdate(BaseModel):
    status: Optional[str] = None
    price_monthly: Optional[float] = None
    price_yearly: Optional[float] = None
    notes: Optional[str] = None
    expires_at: Optional[datetime] = None


class HospitalAddonResponse(HospitalAddonBase):
    id: uuid.UUID
    activated_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    module: Optional[ModuleResponse] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== HOSPITAL FEATURE OVERRIDE SCHEMAS ====================

class HospitalFeatureOverrideBase(BaseModel):
    hospital_id: uuid.UUID
    feature_id: uuid.UUID
    is_enabled: bool = True
    is_premium_unlocked: bool = False
    custom_config: Optional[dict] = None


class HospitalFeatureOverrideCreate(HospitalFeatureOverrideBase):
    pass


class HospitalFeatureOverrideUpdate(BaseModel):
    is_enabled: Optional[bool] = None
    is_premium_unlocked: Optional[bool] = None
    custom_config: Optional[dict] = None


class HospitalFeatureOverrideResponse(HospitalFeatureOverrideBase):
    id: uuid.UUID
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    feature: Optional[FeatureResponse] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== ROLE SCHEMAS ====================

class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None
    is_system: bool = False
    hospital_id: Optional[uuid.UUID] = None
    metadata_json: Optional[dict] = None


class RoleCreate(RoleBase):
    permission_ids: List[uuid.UUID] = []


class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    permission_ids: Optional[List[uuid.UUID]] = None


class RoleResponse(RoleBase):
    id: uuid.UUID
    permissions: List[PermissionResponse] = []

    model_config = ConfigDict(from_attributes=True)


# ==================== PRODUCT PLAN SCHEMAS ====================

class ProductPlanModuleResponse(BaseModel):
    id: uuid.UUID
    plan_id: uuid.UUID
    module_id: uuid.UUID
    is_included: bool = True
    is_limited: bool = False
    limit_config: Optional[dict] = None
    max_feature_tier: int = 5  # max tier accessible (1-5)
    created_at: datetime
    module: Optional[ModuleResponse] = None

    model_config = ConfigDict(from_attributes=True)


class ProductPlanBase(BaseModel):
    name: str
    sku: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    tier_level: int = 1
    price_monthly: Optional[float] = None
    price_yearly: Optional[float] = None
    currency: str = 'IDR'  # ISO currency code: IDR, USD, etc.
    max_users: int = -1
    max_storage_gb: int = -1
    is_active: bool = True
    is_recommended: bool = False
    sort_order: int = 0
    highlights: Optional[list] = None


class ProductPlanCreate(ProductPlanBase):
    product_id: uuid.UUID
    module_ids: Optional[List[uuid.UUID]] = None  # modules to include


class ProductPlanUpdate(BaseModel):
    name: Optional[str] = None
    sku: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    tier_level: Optional[int] = None
    price_monthly: Optional[float] = None
    price_yearly: Optional[float] = None
    max_users: Optional[int] = None
    max_storage_gb: Optional[int] = None
    is_active: Optional[bool] = None
    is_recommended: Optional[bool] = None
    sort_order: Optional[int] = None
    highlights: Optional[list] = None
    module_ids: Optional[List[uuid.UUID]] = None  # replace all module links


class ProductPlanResponse(ProductPlanBase):
    id: uuid.UUID
    product_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    plan_modules: List[ProductPlanModuleResponse] = []

    model_config = ConfigDict(from_attributes=True)


# ==================== SUBSCRIPTION MODULE OVERRIDE SCHEMAS ====================

class SubscriptionModuleOverrideBase(BaseModel):
    subscription_id: uuid.UUID
    module_id: uuid.UUID
    override_type: str = "promo"  # promo, trial_upgrade, courtesy, custom_deal
    reason: Optional[str] = None
    promo_code: Optional[str] = None
    is_active: bool = True
    valid_until: Optional[datetime] = None


class SubscriptionModuleOverrideCreate(SubscriptionModuleOverrideBase):
    granted_by: Optional[uuid.UUID] = None


class SubscriptionModuleOverrideUpdate(BaseModel):
    override_type: Optional[str] = None
    reason: Optional[str] = None
    promo_code: Optional[str] = None
    is_active: Optional[bool] = None
    valid_until: Optional[datetime] = None


class SubscriptionModuleOverrideResponse(SubscriptionModuleOverrideBase):
    id: uuid.UUID
    granted_by: Optional[uuid.UUID] = None
    valid_from: datetime
    created_at: datetime
    updated_at: datetime
    module: Optional[ModuleResponse] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== PRODUCT BUNDLE SCHEMAS ====================

class ProductBundleItemResponse(BaseModel):
    id: uuid.UUID
    bundle_id: uuid.UUID
    product_id: uuid.UUID
    included_plan_id: Optional[uuid.UUID] = None
    sort_order: int = 0
    created_at: datetime
    product: Optional[ProductResponse] = None
    included_plan: Optional[ProductPlanResponse] = None

    model_config = ConfigDict(from_attributes=True)


class ProductBundleBase(BaseModel):
    name: str
    label: str
    description: Optional[str] = None
    icon: Optional[str] = None
    is_active: bool = True
    discount_percent: float = 0.0
    sort_order: int = 0


class ProductBundleCreate(ProductBundleBase):
    product_ids: Optional[List[uuid.UUID]] = None  # products to include


class ProductBundleUpdate(BaseModel):
    name: Optional[str] = None
    label: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    is_active: Optional[bool] = None
    discount_percent: Optional[float] = None
    sort_order: Optional[int] = None


class ProductBundleResponse(ProductBundleBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    items: List[ProductBundleItemResponse] = []

    model_config = ConfigDict(from_attributes=True)


# ==================== EFFECTIVE FEATURES SCHEMA ====================

class EffectiveFeaturesResponse(BaseModel):
    """Features accessible to a subscription, filtered by tier."""
    plan: Optional[dict] = None
    module_id: uuid.UUID
    module_name: str
    module_label: str
    max_feature_tier: int
    features: List[FeatureResponse] = []  # features with tier_level <= max_feature_tier
    locked_features: List[FeatureResponse] = []  # features with tier_level > max_feature_tier
    total_available: int = 0
    total_locked: int = 0


# ==================== HELPER SCHEMAS ====================

class UserRoleAssignment(BaseModel):
    role_ids: List[uuid.UUID]


class UserRolesResponse(BaseModel):
    user_id: uuid.UUID
    roles: List[RoleResponse]


# Forward reference resolution
ProductResponse.model_rebuild()
ModuleResponse.model_rebuild()
SubModuleResponse.model_rebuild()
FeatureResponse.model_rebuild()
PermissionResponse.model_rebuild()
HospitalSubscriptionResponse.model_rebuild()
ProductModuleResponse.model_rebuild()
HospitalAddonResponse.model_rebuild()
HospitalFeatureOverrideResponse.model_rebuild()
ProductPlanResponse.model_rebuild()
ProductPlanModuleResponse.model_rebuild()
SubscriptionModuleOverrideResponse.model_rebuild()
ProductBundleResponse.model_rebuild()
ProductBundleItemResponse.model_rebuild()
