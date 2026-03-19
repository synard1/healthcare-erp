import uuid
from datetime import datetime, date
from typing import Optional, Any, List
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal
from typing import Dict, Any as TypingAny

class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=500)
    is_active: bool = True
    hospital_id: uuid.UUID

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None
    hospital_id: Optional[uuid.UUID] = None

class CategoryResponse(CategoryBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    sku: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=1000)
    icon: Optional[str] = Field(None, max_length=50)
    is_active: bool = True
    is_core: bool = False
    sort_order: int = Field(0, ge=0)
    price_monthly: Optional[Decimal] = Field(None, ge=0)
    price_yearly: Optional[Decimal] = Field(None, ge=0)

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    sku: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=1000)
    icon: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None
    is_core: Optional[bool] = None
    sort_order: Optional[int] = Field(None, ge=0)
    price_monthly: Optional[Decimal] = Field(None, ge=0)
    price_yearly: Optional[Decimal] = Field(None, ge=0)

class ProductResponse(BaseModel):
    id: uuid.UUID
    name: str
    sku: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    is_active: bool
    is_core: bool
    sort_order: int
    price_monthly: Optional[Decimal] = None
    price_yearly: Optional[Decimal] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    modules: List[Any] = []  # Could be ModuleResponse if defined

    model_config = ConfigDict(from_attributes=True)


# ==================== PRODUCT PLAN MODULE ====================
class ProductPlanModuleResponse(BaseModel):
    id: uuid.UUID
    plan_id: uuid.UUID
    module_id: uuid.UUID
    is_included: bool
    is_limited: bool
    limit_config: Optional[Dict[str, TypingAny]] = None
    max_feature_tier: int
    created_at: datetime
    # Nested relations (optional)
    module: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class ProductPlanBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    sku: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=1000)
    icon: Optional[str] = Field(None, max_length=50)
    tier_level: int = Field(1, ge=1, le=5)
    price_monthly: Optional[Decimal] = Field(None, ge=0)
    price_yearly: Optional[Decimal] = Field(None, ge=0)
    currency: str = Field('IDR', min_length=3, max_length=3)
    max_users: int = Field(-1, ge=-1)
    max_storage_gb: int = Field(-1, ge=-1)
    is_active: bool = True
    is_recommended: bool = False
    sort_order: int = Field(0, ge=0)
    highlights: Optional[List[str]] = None


class ProductPlanCreate(ProductPlanBase):
    product_id: uuid.UUID
    plan_modules: Optional[List[Dict[str, Any]]] = []


class ProductPlanUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    sku: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=1000)
    icon: Optional[str] = Field(None, max_length=50)
    tier_level: Optional[int] = Field(None, ge=1, le=5)
    price_monthly: Optional[Decimal] = Field(None, ge=0)
    price_yearly: Optional[Decimal] = Field(None, ge=0)
    currency: Optional[str] = Field(None, min_length=3, max_length=3)
    max_users: Optional[int] = Field(None, ge=-1)
    max_storage_gb: Optional[int] = Field(None, ge=-1)
    is_active: Optional[bool] = None
    is_recommended: Optional[bool] = None
    sort_order: Optional[int] = Field(None, ge=0)
    highlights: Optional[List[str]] = None


class ProductPlanResponse(ProductPlanBase):
    id: uuid.UUID
    product_id: uuid.UUID
    created_at: datetime
    updated_at: Optional[datetime] = None
    plan_modules: List[ProductPlanModuleResponse] = []

    model_config = ConfigDict(from_attributes=True)
