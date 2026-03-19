import uuid
from sqlalchemy import Column, String, Boolean, ForeignKey, Table, Integer, DateTime, Numeric, Text, Index
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", UUID(as_uuid=True), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)

user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)


class Product(Base):
    __tablename__ = "products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    code = Column(String(50), unique=True, nullable=False, index=True)  # programmatic identifier (e.g., "radiology")
    sku = Column(String(50), unique=True, nullable=True)
    description = Column(String(500), nullable=True)
    icon = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_core = Column(Boolean, default=False, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)
    price_monthly = Column(Numeric(12, 2), nullable=True)
    price_yearly = Column(Numeric(12, 2), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    modules = relationship("Module", back_populates="product", cascade="all, delete-orphan")
    product_modules = relationship("ProductModule", back_populates="product", cascade="all, delete-orphan")
    subscriptions = relationship("HospitalSubscription", back_populates="product", cascade="all, delete-orphan")
    plans = relationship("ProductPlan", back_populates="product", cascade="all, delete-orphan", lazy="selectin")
    licenses = relationship("License", back_populates="product", cascade="all, delete-orphan")
    cart_items = relationship("CartItem", back_populates="product", cascade="all, delete-orphan")
    order_items = relationship("OrderItem", back_populates="product", cascade="all, delete-orphan")


class Module(Base):
    __tablename__ = "modules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, index=True, nullable=False)
    label = Column(String(255), nullable=False)
    description = Column(String(500), nullable=True)
    icon = Column(String(50), nullable=True)
    path = Column(String(255), nullable=True)
    feature_key = Column(String(50), unique=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    is_addon = Column(Boolean, default=False, nullable=False)
    addon_price_monthly = Column(Numeric(12, 2), nullable=True)
    addon_price_yearly = Column(Numeric(12, 2), nullable=True)
    category = Column(String(50), nullable=True)
    
    product = relationship("Product", back_populates="modules")
    product_modules = relationship("ProductModule", back_populates="module", cascade="all, delete-orphan")
    sub_modules = relationship("SubModule", back_populates="module", cascade="all, delete-orphan")
    permissions = relationship("Permission", back_populates="module_ref")
    hospital_addons = relationship("HospitalAddon", back_populates="module", cascade="all, delete-orphan")


class SubModule(Base):
    __tablename__ = "sub_modules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    module_id = Column(UUID(as_uuid=True), ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    label = Column(String(255), nullable=False)
    description = Column(String(500), nullable=True)
    icon = Column(String(50), nullable=True)
    path = Column(String(255), nullable=True)
    sort_order = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    module = relationship("Module", back_populates="sub_modules")
    features = relationship("Feature", back_populates="sub_module", cascade="all, delete-orphan")


class Feature(Base):
    __tablename__ = "features"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sub_module_id = Column(UUID(as_uuid=True), ForeignKey("sub_modules.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(100), nullable=False)
    label = Column(String(255), nullable=False)
    description = Column(String(500), nullable=True)
    icon = Column(String(50), nullable=True)
    path = Column(String(255), nullable=True)
    is_premium = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)
    tier_level = Column(Integer, default=1, nullable=False)  # 1=basic, 2=standard, 3=professional, 4=enterprise, 5=ultimate
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    sub_module = relationship("SubModule", back_populates="features")
    permissions = relationship("Permission", back_populates="feature_ref")


class Permission(Base):
    __tablename__ = "permissions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(String(500), nullable=True)
    module_name = Column("module", String(100), nullable=True)
    category_name = Column(String(100), nullable=True)
    permission_group_name = Column("permission_group", String(50), nullable=True)
    
    module_id = Column(UUID(as_uuid=True), ForeignKey("modules.id", ondelete="CASCADE"), nullable=True, index=True)
    feature_id = Column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="SET NULL"), nullable=True, index=True)
    
    module_ref = relationship("Module", back_populates="permissions")
    feature_ref = relationship("Feature", back_populates="permissions")
    roles = relationship("Role", secondary=role_permissions)


class HospitalSubscription(Base):
    __tablename__ = "hospital_subscriptions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("product_plans.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(String(20), default="active", nullable=False)
    plan_type = Column(String(20), default="monthly", nullable=False)
    base_price = Column(Numeric(12, 2), nullable=True)
    discount_percent = Column(Numeric(5, 2), default=0)
    trial_ends_at = Column(DateTime(timezone=True), nullable=True)
    auto_renew = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, nullable=True)
    valid_from = Column(DateTime(timezone=True), server_default=func.now())
    valid_until = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    product = relationship("Product", back_populates="subscriptions")
    plan = relationship("ProductPlan")
    addons = relationship("HospitalAddon", back_populates="subscription")
    module_overrides = relationship("SubscriptionModuleOverride", back_populates="subscription", cascade="all, delete-orphan", lazy="selectin")


class SubscriptionModuleOverride(Base):
    """Grants additional modules beyond the base plan tier.
    Use cases: promo, trial_upgrade, courtesy, custom_deal.
    """
    __tablename__ = "subscription_module_overrides"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("hospital_subscriptions.id", ondelete="CASCADE"), nullable=False, index=True)
    module_id = Column(UUID(as_uuid=True), ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    override_type = Column(String(30), default="promo", nullable=False)  # promo, trial_upgrade, courtesy, custom_deal
    reason = Column(Text, nullable=True)
    promo_code = Column(String(50), nullable=True)
    granted_by = Column(UUID(as_uuid=True), nullable=True)  # user_id who granted
    is_active = Column(Boolean, default=True, nullable=False)
    valid_from = Column(DateTime(timezone=True), server_default=func.now())
    valid_until = Column(DateTime(timezone=True), nullable=True)  # NULL = follows subscription lifecycle
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    subscription = relationship("HospitalSubscription", back_populates="module_overrides")
    module = relationship("Module")


class Role(Base):
    __tablename__ = "roles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    is_system = Column(Boolean, default=False, nullable=False)
    metadata_json = Column(JSONB, nullable=True)
    
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=True, index=True)

    permissions = relationship("Permission", secondary=role_permissions, lazy="selectin")
    # Don't define users relationship here - handled by User model to avoid circular imports


# Legacy table - kept for migration reference only
class LegacyPermissionGroup(Base):
    __tablename__ = "legacy_permission_groups"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    module_id = Column(UUID(as_uuid=True), ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    label = Column(String(255), nullable=False)
    description = Column(String(500), nullable=True)
    sort_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ==================== SaaS Multi-Tenant Models ====================

class ProductModule(Base):
    """Many-to-many join: A module can belong to multiple products."""
    __tablename__ = "product_modules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    module_id = Column(UUID(as_uuid=True), ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    is_included = Column(Boolean, default=True, nullable=False)   # Included in base price
    is_optional = Column(Boolean, default=False, nullable=False)  # Can be toggled by tenant
    sort_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    product = relationship("Product", back_populates="product_modules")
    module = relationship("Module", back_populates="product_modules")


class HospitalAddon(Base):
    """Per-tenant add-on modules beyond their base subscription."""
    __tablename__ = "hospital_addons"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    module_id = Column(UUID(as_uuid=True), ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("hospital_subscriptions.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(20), default="active", nullable=False)
    price_monthly = Column(Numeric(12, 2), nullable=True)
    price_yearly = Column(Numeric(12, 2), nullable=True)
    activated_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    module = relationship("Module", back_populates="hospital_addons")
    subscription = relationship("HospitalSubscription", back_populates="addons")


class HospitalFeatureOverride(Base):
    """Per-tenant granular feature toggles."""
    __tablename__ = "hospital_feature_overrides"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    feature_id = Column(UUID(as_uuid=True), ForeignKey("features.id", ondelete="CASCADE"), nullable=False, index=True)
    is_enabled = Column(Boolean, default=True, nullable=False)
    is_premium_unlocked = Column(Boolean, default=False, nullable=False)
    custom_config = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ==================== Product Plans / Tiers ====================

class ProductPlan(Base):
    """Product pricing tiers/plans (e.g., Lite, Standard, Professional, Enterprise)."""
    __tablename__ = "product_plans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    sku = Column(String(50), unique=True, nullable=True)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)
    tier_level = Column(Integer, default=1, nullable=False)
    price_monthly = Column(Numeric(12, 2), nullable=True)
    price_yearly = Column(Numeric(12, 2), nullable=True)
    price_one_time = Column(Numeric(12, 2), nullable=True)  # One-time fee (e.g., setup, installation)
    currency = Column(String(3), nullable=True, default='IDR')  # ISO currency code: IDR, USD, etc.
    max_users = Column(Integer, default=-1)
    max_storage_gb = Column(Integer, default=-1)
    max_customers = Column(Integer, nullable=True)  # For capacity-based licensing (e.g., max patients)
    max_seats = Column(Integer, nullable=True)  # For seat-based licensing (e.g., concurrent users)
    is_active = Column(Boolean, default=True, nullable=False)
    is_recommended = Column(Boolean, default=False, nullable=False)
    sort_on = Column(Integer, default=0, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)  # Duplicate of sort_on for compatibility
    highlights = Column(JSONB, nullable=True)
    plan_metadata = Column("metadata", JSONB, nullable=True)  # Additional configuration (feature flags, trial settings, etc.)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Table arguments: indexes for common query patterns
    __table_args__ = (
        Index('idx_product_plans_product_active_tier', 'product_id', 'is_active', 'tier_level'),
    )

    product = relationship("Product", back_populates="plans")
    plan_modules = relationship("ProductPlanModule", back_populates="plan", cascade="all, delete-orphan", lazy="selectin")
    licenses = relationship("License", back_populates="plan", cascade="all, delete-orphan")
    cart_items = relationship("CartItem", back_populates="plan", cascade="all, delete-orphan")
    order_items = relationship("OrderItem", back_populates="plan", cascade="all, delete-orphan")


class ProductPlanModule(Base):
    """Modules included in each product plan."""
    __tablename__ = "product_plan_modules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("product_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    module_id = Column(UUID(as_uuid=True), ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    is_included = Column(Boolean, default=True, nullable=False)
    is_limited = Column(Boolean, default=False, nullable=False)
    limit_config = Column(JSONB, nullable=True)
    max_feature_tier = Column(Integer, default=5, nullable=False)  # max tier accessible (1-5)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    plan = relationship("ProductPlan", back_populates="plan_modules")
    module = relationship("Module")


# ==================== Product Bundles (Suites) ====================

class ProductBundle(Base):
    """A bundle of products sold together (e.g. Hospital Suite = RIS + HRIS + Inventory)."""
    __tablename__ = "product_bundles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    label = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    discount_percent = Column(Numeric(5, 2), default=0)
    sort_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    items = relationship("ProductBundleItem", back_populates="bundle", cascade="all, delete-orphan", lazy="selectin")


class ProductBundleItem(Base):
    """Individual product within a bundle, with its default plan tier."""
    __tablename__ = "product_bundle_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bundle_id = Column(UUID(as_uuid=True), ForeignKey("product_bundles.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    included_plan_id = Column(UUID(as_uuid=True), ForeignKey("product_plans.id", ondelete="SET NULL"), nullable=True)
    sort_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    bundle = relationship("ProductBundle", back_populates="items")
    product = relationship("Product")
    included_plan = relationship("ProductPlan")
