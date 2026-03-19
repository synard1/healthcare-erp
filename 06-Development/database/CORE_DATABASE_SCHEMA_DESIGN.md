# Sprint 0.2: Core Database Schema Design

## Executive Summary

**Objective**: Design the `core_db` schema for the ultra-thin Core platform that will host shared data for all healthcare SaaS products.

**Classification Source**: `DATABASE_CLASSIFICATION.csv` (40 tables analyzed)

**Core DB Scope**:
- **CORE tables** (25): Platform infrastructure, multi-tenancy, RBAC, licensing
- **SHARED tables** (12): Reference data accessed by multiple products via API

**Tables Excluded**:
- Product-specific tables (none exist yet in dev DB)
- DEPRECATED: `_hospitals_legacy` (to be removed in Phase 1)

**Total Tables in core_db**: 37 tables

---

## Database Classification Summary

| Category | Count | Purpose | In core_db? |
|----------|-------|---------|-------------|
| CORE | 25 | Platform infrastructure (tenants, users, RBAC, licenses, modules, features) | ✅ Yes |
| SHARED | 12 | Reference data: patients, staff, departments, rooms, items, vendors, tariffs, attendance, shifts | ✅ Yes |
| DEPRECATED | 1 | Legacy hospital data | ❌ No (to be removed) |
| Product-Specific | 0 | RIS, Inventory, Lab tables (not in current dev DB) | ❌ No (separate DBs) |

---

## Core Database Schema

### 1. Multi-Tenancy & Organization

#### `tenants`
Primary table for hospital/tenant organizations in the SaaS platform.

```sql
CREATE TABLE tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    code VARCHAR(50) UNIQUE NOT NULL, -- e.g., 'SMA_JAKARTA', 'RS_BETINA'
    subdomain VARCHAR(100) UNIQUE, -- for SaaS URL: tenant.example.com
    email VARCHAR(255),
    phone VARCHAR(50),
    address TEXT,
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100) DEFAULT 'Indonesia',
    postal_code VARCHAR(20),
    tax_id VARCHAR(100), -- NPWP for Indonesian healthcare
    hospital_type VARCHAR(50), -- 'general', 'specialist', 'clinic', 'lab'
    bed_capacity INTEGER,
    is_active BOOLEAN DEFAULT true,
    is_verified BOOLEAN DEFAULT false,
    verification_token VARCHAR(255),
    subscription_plan VARCHAR(50) DEFAULT 'free_trial',
    subscription_status VARCHAR(50) DEFAULT 'trial',
    subscription_start_date TIMESTAMPTZ,
    subscription_end_date TIMESTAMPTZ,
    trial_ends_at TIMESTAMPTZ,
    max_users INTEGER DEFAULT 10,
    max_storage_gb INTEGER DEFAULT 5,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    updated_by UUID REFERENCES users(id)
);

CREATE INDEX idx_tenants_code ON tenants(code);
CREATE INDEX idx_tenants_subdomain ON tenants(subdomain);
CREATE INDEX idx_tenants_is_active ON tenants(is_active);
CREATE INDEX idx_tenants_subscription_status ON tenants(subscription_status);
```

**Critical Notes**:
- `code` = business identifier (used in JWT tenant validation)
- `subdomain` = SaaS tenant isolation (optional for enterprise)
- `subscription_plan` maps to `products` table (license enforcement)
- `max_users` and `max_storage_gb` used for quota enforcement

---

#### `clients`
Alias/legacy compatibility for `tenants`. May be merged or removed in future.

```sql
CREATE TABLE clients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    code VARCHAR(50) UNIQUE NOT NULL,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_clients_tenant_id ON clients(tenant_id);
CREATE INDEX idx_clients_code ON clients(code);
```

**Rationale**: Keep for backward compatibility with existing code. May consolidate with `tenants` in future.

---

### 2. User Management & Authentication

#### `users`
User accounts (staff, providers, administrators) that can belong to multiple tenants.

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    email_verified BOOLEAN DEFAULT false,
    verification_token VARCHAR(255),
    password_hash VARCHAR(255), -- bcrypt/argon2
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(50),
    avatar_url TEXT,
    is_active BOOLEAN DEFAULT true,
    is_superadmin BOOLEAN DEFAULT false, -- platform admins only
    last_login_at TIMESTAMPTZ,
    last_login_ip INET,
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMPTZ,
    password_changed_at TIMESTAMPTZ,
    mfa_enabled BOOLEAN DEFAULT false,
    mfa_secret VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_is_active ON users(is_active);
CREATE INDEX idx_users_verified ON users(email_verified);
```

**Security Considerations**:
- Store only password hashes (never plain text)
- `mfa_secret` encrypted if stored
- `locked_until` for brute force protection
- `failed_login_attempts` for account lockout policy

---

#### `client_users` (or `user_tenants`)
Mapping table: which user belongs to which tenant (hospital). This is the **multi-tenancy junction**.

```sql
CREATE TABLE user_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    role_id UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(user_id, tenant_id, role_id)
);

CREATE INDEX idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX idx_user_roles_tenant_id ON user_roles(tenant_id);
CREATE INDEX idx_user_roles_role_id ON user_roles(role_id);
CREATE INDEX idx_user_roles_user_tenant ON user_roles(user_id, tenant_id);
```

**Note**: This table is the **tenant isolation boundary**. Every query from product APIs must filter by `tenant_id` derived from JWT and this mapping.

---

### 3. Role-Based Access Control (RBAC)

#### `roles`
Role definitions (admin, doctor, nurse, pharmacist, etc.)

```sql
CREATE TABLE roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    code VARCHAR(50) UNIQUE NOT NULL, -- e.g., 'ADMIN', 'DOCTOR', 'NURSE'
    description TEXT,
    is_system_role BOOLEAN DEFAULT false, -- true for built-in roles (cannot delete)
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_roles_code ON roles(code);
CREATE INDEX idx_roles_is_active ON roles(is_active);
```

**System Roles** (pre-seeded):
- `SUPER_ADMIN` - Platform administrators
- `TENANT_ADMIN` - Hospital admins
- `DOCTOR` - Physicians
- `NURSE` - Nursing staff
- `PHARMACIST` - Pharmacy staff
- `RADIOLOGIST` - Radiology specialists
- `INVENTORY_MANAGER` - Inventory staff
- `LAB_TECHNICIAN` - Laboratory staff

---

#### `permissions`
Granular permission definitions for all actions in the system.

```sql
CREATE TABLE permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(100) UNIQUE NOT NULL, -- e.g., 'patients:read', 'orders:delete'
    name VARCHAR(255) NOT NULL,
    description TEXT,
    module VARCHAR(50) NOT NULL, -- 'patients', 'orders', 'rbac', 'licenses', etc.
    resource VARCHAR(50) NOT NULL, -- entity type: 'patient', 'order', 'user'
    action VARCHAR(50) NOT NULL, -- 'create', 'read', 'update', 'delete', 'approve'
    is_system_permission BOOLEAN DEFAULT false,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_permissions_code ON permissions(code);
CREATE INDEX idx_permissions_module ON permissions(module);
CREATE INDEX idx_permissions_resource ON permissions(resource);
CREATE INDEX idx_permissions_is_active ON permissions(is_active);
```

**Permission Code Convention**: `{resource}:{action}` (e.g., `patients:read`, `orders:approve`)

---

#### `role_permissions`
Junction table: which role has which permissions.

```sql
CREATE TABLE role_permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    role_id UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(role_id, permission_id)
);

CREATE INDEX idx_role_permissions_role_id ON role_permissions(role_id);
CREATE INDEX idx_role_permissions_permission_id ON role_permissions(permission_id);
```

**Note**: Permission evaluation is: `user_role --> role --> role_permissions --> permissions`

---

### 4. Product Catalog & Licensing

#### `products`
Catalog of available SaaS products (RIS, Inventory, Lab, etc.)

```sql
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(50) UNIQUE NOT NULL, -- 'RIS', 'INVENTORY', 'LAB', 'PHARMACY'
    name VARCHAR(255) NOT NULL,
    description TEXT,
    version VARCHAR(50),
    is_active BOOLEAN DEFAULT true,
    is_featured BOOLEAN DEFAULT false,
    deployment_type VARCHAR(50) DEFAULT 'multi_tenant', -- 'multi_tenant', 'single_tenant', 'hybrid'
    pricing_model VARCHAR(50) DEFAULT 'subscription', -- 'subscription', 'perpetual', 'usage_based'
    base_price_monthly DECIMAL(10,2) DEFAULT 0,
    base_price_annual DECIMAL(10,2) DEFAULT 0,
    trial_period_days INTEGER DEFAULT 14,
    requires_setup BOOLEAN DEFAULT true,
    setup_instructions TEXT,
    documentation_url TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_products_code ON products(code);
CREATE INDEX idx_products_is_active ON products(is_active);
```

**Seeded Data**:
- RIS/PACS product entry
- Inventory Management product entry
- Laboratory Information System product entry

---

#### `plans`
Subscription plans (pricing tiers - Free, Basic, Professional, Enterprise)

```sql
CREATE TABLE product_plans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    code VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price_monthly DECIMAL(10,2) NOT NULL,
    price_annual DECIMAL(10,2),
    max_users INTEGER,
    max_storage_gb INTEGER,
    max_transactions_per_month INTEGER,
    features JSONB, -- list of feature codes enabled in this plan
    is_active BOOLEAN DEFAULT true,
    is_public BOOLEAN DEFAULT true, -- visible in pricing page
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(product_id, code)
);

CREATE INDEX idx_product_plans_product_id ON product_plans(product_id);
CREATE INDEX idx_product_plans_code ON product_plans(code);
CREATE INDEX idx_product_plans_is_active ON product_plans(is_active);
```

---

#### `modules`
Product modules (feature bundles that can be enabled/disabled)

```sql
CREATE TABLE modules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    code VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    category VARCHAR(100), -- 'core', 'advanced', 'integration'
    is_core BOOLEAN DEFAULT false, -- true = always enabled, cannot be disabled
    is_active BOOLEAN DEFAULT true,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_modules_product_id ON modules(product_id);
CREATE INDEX idx_modules_code ON modules(code);
```

---

#### `sub_modules`
Granular subunits within a module (for fine-grained feature control)

```sql
CREATE TABLE sub_modules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    module_id UUID NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    code VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(module_id, code)
);

CREATE INDEX idx_sub_modules_module_id ON sub_modules(module_id);
```

---

#### `features`
Feature flags for product configuration (A/B testing, gradual rollout)

```sql
CREATE TABLE features (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    product_id UUID REFERENCES products(id) ON DELETE SET NULL,
    module_id UUID REFERENCES modules(id) ON DELETE SET NULL,
    sub_module_id UUID REFERENCES sub_modules(id) ON DELETE SET NULL,
    is_active BOOLEAN DEFAULT false, -- false = feature disabled globally
    rollout_percentage INTEGER DEFAULT 0, -- 0-100 for gradual rollout
    rollout_tenant_ids UUID[], -- specific tenants in rollout
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_features_code ON features(code);
CREATE INDEX idx_features_product_id ON features(product_id);
CREATE INDEX idx_features_is_active ON features(is_active);
```

---

#### `product_modules`
Junction: which modules belong to which product

```sql
CREATE TABLE product_modules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    module_id UUID NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    is_default BOOLEAN DEFAULT true, -- included in all plans by default
    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(product_id, module_id)
);

CREATE INDEX idx_product_modules_product_id ON product_modules(product_id);
CREATE INDEX idx_product_modules_module_id ON product_modules(module_id);
```

---

#### `product_plan_modules`
Junction: which modules are included in which plan

```sql
CREATE TABLE product_plan_modules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id UUID NOT NULL REFERENCES product_plans(id) ON DELETE CASCADE,
    module_id UUID NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    is_enabled BOOLEAN DEFAULT true, -- can be disabled even if plan includes it
    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(plan_id, module_id)
);

CREATE INDEX idx_product_plan_modules_plan_id ON product_plan_modules(plan_id);
CREATE INDEX idx_product_plan_modules_module_id ON product_plan_modules(module_id);
```

---

#### `product_bundles`
Product bundles (marketing packages)

```sql
CREATE TABLE product_bundles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_product_bundles_code ON product_bundles(code);
```

---

#### `product_bundle_items`
Junction: which products are in which bundle

```sql
CREATE TABLE product_bundle_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bundle_id UUID NOT NULL REFERENCES product_bundles(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    plan_id UUID REFERENCES product_plans(id) ON DELETE SET NULL, -- optional specific plan
    quantity INTEGER DEFAULT 1,
    discount_percentage DECIMAL(5,2) DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(bundle_id, product_id)
);

CREATE INDEX idx_product_bundle_items_bundle_id ON product_bundle_items(bundle_id);
CREATE INDEX idx_product_bundle_items_product_id ON product_bundle_items(product_id);
```

---

#### `licenses`
Customer license keys for product activation (for on-premise/hybrid deployments)

```sql
CREATE TABLE licenses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    license_key VARCHAR(255) UNIQUE NOT NULL,
    license_type VARCHAR(50) NOT NULL, -- 'trial', 'subscription', 'perpetual', 'node_locked'
    status VARCHAR(50) DEFAULT 'active', -- 'active', 'expired', 'revoked', 'suspended'
    issued_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    max_seats INTEGER,
    used_seats INTEGER DEFAULT 0,
    allowed_ips INET[], -- restricted IP addresses
    allowed_domains TEXT[], -- restricted domains
    metadata JSONB, -- additional license metadata
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_licenses_tenant_id ON licenses(tenant_id);
CREATE INDEX idx_licenses_product_id ON licenses(product_id);
CREATE INDEX idx_licenses_license_key ON licenses(license_key);
CREATE INDEX idx_licenses_status ON licenses(status);
CREATE INDEX idx_licenses_expires_at ON licenses(expires_at);
```

**Notes**:
- For SaaS, licenses may be purely virtual (seat-based) without keys
- `used_seats` tracks concurrent/user count vs `max_seats`

---

#### `hospital_subscriptions`
Tenant subscription to a specific product with plan and billing details

```sql
CREATE TABLE hospital_subscriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    plan_id UUID REFERENCES product_plans(id) ON DELETE SET NULL,
    license_id UUID REFERENCES licenses(id) ON DELETE SET NULL,
    status VARCHAR(50) DEFAULT 'active', -- 'trial', 'active', 'suspended', 'cancelled'
    billing_cycle VARCHAR(50) DEFAULT 'monthly', -- 'monthly', 'annual', 'quarterly'
    current_period_start TIMESTAMPTZ DEFAULT NOW(),
    current_period_end TIMESTAMPTZ,
    trial_start_date TIMESTAMPTZ,
    trial_end_date TIMESTAMPTZ,
    cancel_at_period_end BOOLEAN DEFAULT false,
    cancellation_reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, product_id)
);

CREATE INDEX idx_hospital_subscriptions_tenant_id ON hospital_subscriptions(tenant_id);
CREATE INDEX idx_hospital_subscriptions_product_id ON hospital_subscriptions(product_id);
CREATE INDEX idx_hospital_subscriptions_status ON hospital_subscriptions(status);
CREATE INDEX idx_hospital_subscriptions_period_end ON hospital_subscriptions(current_period_end);
```

---

#### `hospital_addons`
Additional paid add-ons purchased by a tenant for a product

```sql
CREATE TABLE hospital_addons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subscription_id UUID NOT NULL REFERENCES hospital_subscriptions(id) ON DELETE CASCADE,
    addon_code VARCHAR(100) NOT NULL, -- e.g., 'AI_DIAGNOSTICS', 'ADVANCED_REPORTING'
    addon_name VARCHAR(255) NOT NULL,
    addon_price DECIMAL(10,2) NOT NULL,
    billing_cycle VARCHAR(50) NOT NULL, -- 'monthly', 'annual'
    quantity INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT true,
    start_date TIMESTAMPTZ DEFAULT NOW(),
    end_date TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_hospital_addons_subscription_id ON hospital_addons(subscription_id);
CREATE INDEX idx_hospital_addons_addon_code ON hospital_addons(addon_code);
```

---

#### `hospital_feature_overrides`
Per-tenant feature overrides (e.g., enable beta feature for specific hospital)

```sql
CREATE TABLE hospital_feature_overrides (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    feature_id UUID NOT NULL REFERENCES features(id) ON DELETE CASCADE,
    is_enabled BOOLEAN NOT NULL,
    reason TEXT,
    enabled_by UUID REFERENCES users(id),
    enabled_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ, -- temporary override

    UNIQUE(tenant_id, product_id, feature_id)
);

CREATE INDEX idx_hospital_feature_overrides_tenant_id ON hospital_feature_overrides(tenant_id);
CREATE INDEX idx_hospital_feature_overrides_product_id ON hospital_feature_overrides(product_id);
```

---

### 5. Shared Reference Data

#### `departments`
Hospital department master data (radiology, pathology, pharmacy, admin, etc.)

```sql
CREATE TABLE departments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    code VARCHAR(50) NOT NULL,
    department_type VARCHAR(100), -- 'clinical', 'administrative', 'support'
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, code)
);

CREATE INDEX idx_departments_tenant_id ON departments(tenant_id);
CREATE INDEX idx_departments_code ON departments(code);
CREATE INDEX idx_departments_is_active ON departments(is_active);
```

**Note**: Each tenant's departments are isolated (tenant-scoped)

---

#### `staff`
Employee/staff master data (doctors, nurses, admin, technicians)

```sql
CREATE TABLE staff (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL, -- optional link to auth user
    employee_id VARCHAR(100) NOT NULL, -- company employee number
    full_name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    department_id UUID REFERENCES departments(id) ON DELETE SET NULL,
    position VARCHAR(100), -- 'Chief of Medicine', 'Senior Nurse', 'Technician'
    specialization VARCHAR(255), -- 'Radiology', 'Pathology', 'Cardiology'
    qualification TEXT, -- education, certifications
    license_number VARCHAR(100), -- medical license ID
    license_expiry DATE,
    is_active BOOLEAN DEFAULT true,
    hire_date DATE,
    termination_date DATE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, employee_id)
);

CREATE INDEX idx_staff_tenant_id ON staff(tenant_id);
CREATE INDEX idx_staff_user_id ON staff(user_id);
CREATE INDEX idx_staff_department_id ON staff(department_id);
CREATE INDEX idx_staff_is_active ON staff(is_active);
CREATE INDEX idx_staff_employee_id ON staff(employee_id);
```

**Note**: `user_id` links to Core authentication system. Staff may exist without user account (e.g.,contractors).

---

#### `patients`
Patient demographic records (PHI - Protected Health Information)

```sql
CREATE TABLE patients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    mrn VARCHAR(100) NOT NULL, -- Medical Record Number (hospital-specific)
    national_id VARCHAR(100), -- ID card/passport number (encrypted at rest)
    full_name VARCHAR(255) NOT NULL,
    gender VARCHAR(20), -- 'male', 'female', 'other'
    birth_date DATE,
    birth_place VARCHAR(255),
    address TEXT,
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100) DEFAULT 'Indonesia',
    postal_code VARCHAR(20),
    phone VARCHAR(50),
    email VARCHAR(255),
    emergency_contact_name VARCHAR(255),
    emergency_contact_phone VARCHAR(50),
    emergency_contact_relation VARCHAR(100),
    insurance_provider VARCHAR(255),
    insurance_number VARCHAR(100),
    blood_type VARCHAR(10),
    allergies TEXT[], -- array of allergies
    chronic_conditions TEXT[], -- array of chronic conditions
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, mrn),
    UNIQUE(tenant_id, national_id) -- if present
);

CREATE INDEX idx_patients_tenant_id ON patients(tenant_id);
CREATE INDEX idx_patients_mrn ON patients(mrn);
CREATE INDEX idx_patients_full_name ON patients(full_name);
CREATE INDEX idx_patients_is_active ON patients(is_active);
CREATE INDEX idx_patients_birth_date ON patients(birth_date);
```

**Security & Compliance**:
- All PHI must be encrypted at rest (database TDE or application-level encryption)
- `national_id` and `insurance_number` must be encrypted
- Access logs mandatory for all queries (HIPAA compliance)
- Data retention policies enforced automatically

---

#### `rooms`
Physical room/bed locations in the hospital

```sql
CREATE TABLE rooms (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    building VARCHAR(255),
    floor INTEGER,
    room_number VARCHAR(50) NOT NULL,
    room_name VARCHAR(255),
    room_type VARCHAR(100) NOT NULL, -- 'ward', 'icu', 'operating_room', 'radiology_room', 'laboratory'
    capacity INTEGER DEFAULT 1,
    current_occupancy INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT true,
    is_available BOOLEAN DEFAULT true,
    features JSONB, -- amenities, equipment present in room
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, building, floor, room_number)
);

CREATE INDEX idx_rooms_tenant_id ON rooms(tenant_id);
CREATE INDEX idx_rooms_room_type ON rooms(room_type);
CREATE INDEX idx_rooms_is_available ON rooms(is_available);
```

---

#### `seat_assignments`
Seat/room assignments for patients or staff (bed management)

```sql
CREATE TABLE seat_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    room_id UUID NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    assigned_to_type VARCHAR(50) NOT NULL, -- 'patient' or 'staff'
    assigned_to_id UUID NOT NULL, -- references patients.id or staff.id
    assigned_by UUID REFERENCES users(id),
    assigned_at TIMESTAMPTZ DEFAULT NOW(),
    discharged_at TIMESTAMPTZ,
    discharge_reason TEXT,
    notes TEXT,

    UNIQUE(room_id) -- one assignment per room at a time
);

CREATE INDEX idx_seat_assignments_tenant_id ON seat_assignments(tenant_id);
CREATE INDEX idx_seat_assignments_room_id ON seat_assignments(room_id);
CREATE INDEX idx_seat_assignments_assigned_to ON seat_assignments(assigned_to_type, assigned_to_id);
CREATE INDEX idx_seat_assignments_active ON seat_assignments(discharged_at) WHERE discharged_at IS NULL;
```

---

#### `attendance`
Staff attendance records (clock-in/clock-out)

```sql
CREATE TABLE attendance (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    staff_id UUID NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    check_in TIMESTAMPTZ NOT NULL,
    check_out TIMESTAMPTZ,
    work_shift_id UUID REFERENCES shifts(id) ON DELETE SET NULL,
    is_late BOOLEAN DEFAULT false,
    late_minutes INTEGER DEFAULT 0,
    is_early_leave BOOLEAN DEFAULT false,
    early_leave_minutes INTEGER DEFAULT 0,
    total_work_minutes INTEGER,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, staff_id, check_in) -- one check-in per staff per day
);

CREATE INDEX idx_attendance_tenant_id ON attendance(tenant_id);
CREATE INDEX idx_attendance_staff_id ON attendance(staff_id);
CREATE INDEX idx_attendance_check_in ON attendance(check_in);
CREATE INDEX idx_attendance_work_shift_id ON attendance(work_shift_id);
```

---

#### `shifts`
Work shift definitions (morning, evening, night shifts)

```sql
CREATE TABLE shifts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    code VARCHAR(50) NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    break_duration_minutes INTEGER DEFAULT 0,
    expected_work_minutes INTEGER NOT NULL,
    color_hex VARCHAR(7), -- for calendar display
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, code)
);

CREATE INDEX idx_shifts_tenant_id ON shifts(tenant_id);
CREATE INDEX idx_shifts_code ON shifts(code);
```

---

#### `staff_shifts`
Staff shift assignments/schedule

```sql
CREATE TABLE staff_shifts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    staff_id UUID NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    shift_id UUID NOT NULL REFERENCES shifts(id) ON DELETE CASCADE,
    scheduled_date DATE NOT NULL,
    is_assigned BOOLEAN DEFAULT true,
    assignment_reason TEXT,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, staff_id, scheduled_date, shift_id)
);

CREATE INDEX idx_staff_shifts_tenant_id ON staff_shifts(tenant_id);
CREATE INDEX idx_staff_shifts_staff_id ON staff_shifts(staff_id);
CREATE INDEX idx_staff_shifts_scheduled_date ON staff_shifts(scheduled_date);
```

---

### 6. Products (Catalog Items - SHARED)

#### `categories`
Product/category taxonomy for inventory/catalog

```sql
CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    parent_category_id UUID REFERENCES categories(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    code VARCHAR(100) NOT NULL,
    description TEXT,
    category_type VARCHAR(50) NOT NULL, -- 'medical_device', 'supply', 'medication', 'equipment'
    is_active BOOLEAN DEFAULT true,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, code),
    UNIQUE(tenant_id, parent_category_id, name)
);

CREATE INDEX idx_categories_tenant_id ON categories(tenant_id);
CREATE INDEX idx_categories_parent_id ON categories(parent_category_id);
CREATE INDEX idx_categories_category_type ON categories(category_type);
```

---

#### `items`
Product catalog items (medical supplies, equipment, medications)

```sql
CREATE TABLE items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    category_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    sku VARCHAR(100) NOT NULL, -- Stock Keeping Unit
    upc VARCHAR(50), -- Universal Product Code (barcode)
    name VARCHAR(255) NOT NULL,
    description TEXT,
    brand VARCHAR(255),
    model VARCHAR(255),
    unit VARCHAR(50) NOT NULL, -- 'each', 'box', 'pack', 'ml', 'mg'
    package_size INTEGER DEFAULT 1, -- units per package
    purchase_price DECIMAL(12,2),
    selling_price DECIMAL(12,2),
    tax_rate DECIMAL(5,2) DEFAULT 0,
    is_active BOOLEAN DEFAULT true,
    is_track_inventory BOOLEAN DEFAULT true,
    reorder_point INTEGER DEFAULT 0,
    max_stock_level INTEGER,
    expiration_tracking BOOLEAN DEFAULT false, -- for medications
    serial_number_tracking BOOLEAN DEFAULT false, -- for high-value equipment
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, sku),
    UNIQUE(tenant_id, upc) -- if present
);

CREATE INDEX idx_items_tenant_id ON items(tenant_id);
CREATE INDEX idx_items_sku ON items(sku);
CREATE INDEX idx_items_category_id ON items(category_id);
CREATE INDEX idx_items_is_active ON items(is_active);
CREATE INDEX idx_items_name ON items(name);
```

**Note**: `items` table is **shared reference data** but scoped per tenant. Multiple products (Inventory, Purchasing, Pharmacy) can reference the same item catalog.

---

#### `vendors`
Vendor/supplier master data for procurement

```sql
CREATE TABLE vendors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    vendor_code VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    contact_person VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    address TEXT,
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100) DEFAULT 'Indonesia',
    postal_code VARCHAR(20),
    tax_id VARCHAR(100), -- NPWP
    payment_terms VARCHAR(255), -- 'Net 30', 'COD', etc.
    currency VARCHAR(3) DEFAULT 'IDR',
    is_active BOOLEAN DEFAULT true,
    is_preferred BOOLEAN DEFAULT false,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_vendors_tenant_id ON vendors(tenant_id);
CREATE INDEX idx_vendors_vendor_code ON vendors(vendor_code);
CREATE INDEX idx_vendors_is_active ON vendors(is_active);
```

---

#### `tariffs`
Pricing tariff schedules (service pricing - e.g., radiology procedures, lab tests)

```sql
CREATE TABLE tariffs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    code VARCHAR(100) NOT NULL,
    description TEXT,
    tariff_type VARCHAR(50) NOT NULL, -- 'procedure', 'bed', 'consultation', 'lab_test'
    category VARCHAR(100), -- e.g., 'radiology', 'pathology', 'surgery'
    unit_price DECIMAL(12,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'IDR',
    effective_date DATE NOT NULL,
    expiry_date DATE,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, code, effective_date)
);

CREATE INDEX idx_tariffs_tenant_id ON tariffs(tenant_id);
CREATE INDEX idx_tariffs_code ON tariffs(code);
CREATE INDEX idx_tariffs_tariff_type ON tariffs(tariff_type);
CREATE INDEX idx_tariffs_effective_date ON tariffs(effective_date);
CREATE INDEX idx_tariffs_is_active ON tariffs(is_active);
```

---

### 7. Audit & Logging

#### `activity_logs`
Compliance audit trail for user actions (HIPAA mandatory)

```sql
CREATE TABLE activity_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL, -- 'CREATE', 'READ', 'UPDATE', 'DELETE', 'LOGIN', 'LOGOUT', 'EXPORT'
    resource_type VARCHAR(100) NOT NULL, -- 'PATIENT', 'ORDER', 'REPORT', 'USER'
    resource_id UUID, -- ID of affected record
    old_values JSONB, -- for UPDATE actions: previous state
    new_values JSONB, -- for CREATE/UPDATE: new state
    ip_address INET,
    user_agent TEXT,
    session_id VARCHAR(255),
    metadata JSONB, -- additional context (browser, device, etc.)
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_activity_logs_tenant_id ON activity_logs(tenant_id);
CREATE INDEX idx_activity_logs_user_id ON activity_logs(user_id);
CREATE INDEX idx_activity_logs_action ON activity_logs(action);
CREATE INDEX idx_activity_logs_resource_type ON activity_logs(resource_type);
CREATE INDEX idx_activity_logs_resource_id ON activity_logs(resource_type, resource_id);
CREATE INDEX idx_activity_logs_created_at ON activity_logs(created_at);
-- Partition by month for large scale (optional):
-- CREATE INDEX idx_activity_logs_created_at_month ON activity_logs(date_trunc('month', created_at));
```

**Compliance**:
- **Never delete** activity logs (legal requirement)
- Implement WORM (Write Once Read Many) storage for archival
- Retain minimum 7 years (varies by jurisdiction)
- Encrypt sensitive fields if PII leaked via old_values/new_values

---

### 8. Integration & Webhooks

#### `api_keys`
API key management for external integrations (EHR, lab systems, etc.)

```sql
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL, -- who created this key
    name VARCHAR(255) NOT NULL,
    key_hash VARCHAR(255) UNIQUE NOT NULL, -- hashed version of the API key
    key_prefix VARCHAR(20) NOT NULL, -- first 8 chars for identification (unhashed)
    hashed_secret VARCHAR(255), -- for key rotation
    permissions JSONB NOT NULL, -- array of permission codes this key has
    scopes JSONB NOT NULL, -- e.g., ['read:patients', 'write:orders']
    expires_at TIMESTAMPTZ,
    last_used_at TIMESTAMPTZ,
    last_used_ip INET,
    is_active BOOLEAN DEFAULT true,
    revoked_at TIMESTAMPTZ,
    revoked_by UUID REFERENCES users(id),
    revocation_reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_api_keys_tenant_id ON api_keys(tenant_id);
CREATE INDEX idx_api_keys_key_hash ON api_keys(key_hash);
CREATE INDEX idx_api_keys_key_prefix ON api_keys(key_prefix);
CREATE INDEX idx_api_keys_is_active ON api_keys(is_active);
CREATE INDEX idx_api_keys_expires_at ON api_keys(expires_at);
```

**Security**:
- Store only `key_hash` (sha256 of full key)
- `key_prefix` used for identification without exposing full key
- Client sends full key in `X-API-Key` header; server hashes and looks up
- Scopes limit what API key can access (subset of user permissions)

---

#### `webhook_configs`
Outgoing webhook endpoint configurations

```sql
CREATE TABLE webhook_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL, -- who created
    name VARCHAR(255) NOT NULL,
    url TEXT NOT NULL,
    secret_hash VARCHAR(255) NOT NULL, -- HMAC secret for signature verification
    events JSONB NOT NULL, -- array of event types: ['patient.created', 'order.updated']
    headers JSONB DEFAULT '{}', -- custom headers to send
    is_active BOOLEAN DEFAULT true,
    failure_count INTEGER DEFAULT 0,
    last_triggered_at TIMESTAMPTZ,
    last_delivery_status VARCHAR(50),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_webhook_configs_tenant_id ON webhook_configs(tenant_id);
CREATE INDEX idx_webhook_configs_is_active ON webhook_configs(is_active);
```

---

#### `webhook_events`
Outgoing webhook delivery attempt log (for retry and debugging)

```sql
CREATE TABLE webhook_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    webhook_config_id UUID NOT NULL REFERENCES webhook_configs(id) ON DELETE CASCADE,
    event_type VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    signature VARCHAR(255),
    delivery_status VARCHAR(50) NOT NULL, -- 'pending', 'sent', 'delivered', 'failed', 'retrying'
    response_status_code INTEGER,
    response_body TEXT,
    attempts INTEGER DEFAULT 0,
    last_attempt_at TIMESTAMPTZ,
    next_retry_at TIMESTAMPTZ,
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_webhook_events_webhook_config_id ON webhook_events(webhook_config_id);
CREATE INDEX idx_webhook_events_delivery_status ON webhook_events(delivery_status);
CREATE INDEX idx_webhook_events_next_retry_at ON webhook_events(next_retry_at) WHERE delivery_status = 'retrying';
CREATE INDEX idx_webhook_events_created_at ON webhook_events(created_at);
```

---

### 9. Data Imports & Replication Status (Optional)

#### `external_data_sync_status`
Track sync status from external systems (EHR, lab interfaces)

```sql
CREATE TABLE external_data_sync_status (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    system_name VARCHAR(100) NOT NULL, -- 'EHR', 'LIS', 'PIS'
    table_name VARCHAR(100) NOT NULL,
    last_sync_start TIMESTAMPTZ,
    last_sync_end TIMESTAMPTZ,
    records_processed INTEGER DEFAULT 0,
    records_created INTEGER DEFAULT 0,
    records_updated INTEGER DEFAULT 0,
    records_failed INTEGER DEFAULT 0,
    sync_status VARCHAR(50) DEFAULT 'idle', -- 'idle', 'running', 'success', 'failed'
    error_message TEXT,
    sync_metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(tenant_id, system_name, table_name)
);

CREATE INDEX idx_external_data_sync_status_tenant_id ON external_data_sync_status(tenant_id);
CREATE INDEX idx_external_data_sync_status_system_name ON external_data_sync_status(system_name);
CREATE INDEX idx_external_data_sync_status_sync_status ON external_data_sync_status(sync_status);
```

---

## Database Schema Diagram (ERD)

```mermaid
graph TD
    Tenants[tenants] -->|1:N| UserRoles[user_roles]
    Tenants -->|1:N| Subscriptions[hospital_subscriptions]
    Tenants -->|1:N| Departments
    Tenants -->|1:N| Staff
    Tenants -->|1:N| Patients
    Tenants -->|1:N| Rooms
    Tenants -->|1:N| Vendors
    Tenants -->|1:N| Categories
    Tenants -->|1:N| Items
    Tenants -->|1:N| Tariffs
    Tenants -->|1:N| Attendance
    Tenants -->|1:N| ApiKeys
    Tenants -->|1:N| WebhookConfigs

    Users[users] -->|1:N| UserRoles
    Users -->|1:1| Staff
    Users -->|1:N| ApiKeys
    Users -->|1:N| ActivityLogs

    Roles[roles] -->|1:N| RolePermissions
    Permissions[permissions] -->|1:N| RolePermissions

    UserRoles -->|N:1| Roles
    UserRoles -->|N:1| Users
    UserRoles -->|N:1| Tenants

    Products[products] -->|1:N| Modules
    Products -->|1:N| Plans
    Products -->|1:N| Features
    Products -->|1:N| Licenses

    Plans -->|N:M| Modules[modules] -->|1:N| SubModules[sub_modules]
    Plans -->|N:M| ProductModules[product_modules]
    Plans -->|N:M| ProductPlanModules[product_plan_modules]

    Features -->|N:1| Modules
    Features -->|N:1| SubModules

    Subscriptions -->|1:1| Plans
    Subscriptions -->|1:1| Licenses
    Subscriptions -->|1:N| HospitalAddons[hospital_addons]
    Subscriptions -->|1:N| HospitalFeatureOverrides[hospital_feature_overrides]

    Patients -->|1:N| SeatAssignments[seat_assignments]
    Staff -->|1:N| Attendance
    Staff -->|1:N| StaffShifts[staff_shifts]
    Departments -->|1:N| Staff
    Rooms -->|1:N| SeatAssignments
    Shifts[shifts] -->|1:N| StaffShifts
    Shifts -->|1:N| Attendance

    Items -->|N:1| Categories
    Vendors -->|1:N| PurchaseOrders[not in core_db]  # future

    ActivityLogs[activity_logs] -->|N:1| Tenants
    ActivityLogs -->|N:1| Users
    WebhookConfigs -->|1:N| WebhookEvents[webhook_events]
```

---

## Migration Strategy (from current monolith to core_db)

### Phase A: Preparation (Week 1)
1. **Create core_db** PostgreSQL database
2. **Create all tables** using DDL above
3. **Seed initial data**:
   - System roles (SUPER_ADMIN, TENANT_ADMIN, DOCTOR, NURSE, etc.)
   - Core permissions (all CRUD for all resources)
   - Products (RIS, Inventory, Lab)
   - Default plans (Free, Basic, Professional)
   - Default modules per product
4. **Update docker-compose.yml**: Add `core_db` service

### Phase B: Data Migration (Week 2)
1. **Export data from current `hospital_erp`** (CORE + SHARED tables only)
2. **Transform**: Add `tenant_id` to all tables (currently missing in some)
3. **Load into core_db** preserving foreign keys
4. **Validate**: Row counts match, foreign key integrity, no orphaned records
5. **Cutover**: Update all product services' DATABASE_URL to point to core_db for shared data access
6. **Monitor**: 48-hour observation period with fallback to old DB

### Phase C: Cleanup (Week 3)
1. Remove deprecated tables from monolith (`_hospitals_legacy`)
2. Remove product-specific tables from monolith (will be in product DBs)
3. Update `DatabaseRouterMiddleware` to route to core_db for shared data
4. Update API services to use Core API for shared entities (patients, staff, etc.) instead of direct DB access

---

## Design Principles Applied

1. **UUID Primary Keys**: All tables use UUIDs for distributed system compatibility
2. **Tenant-Scoped**: Every table includes `tenant_id` for multi-tenancy isolation
3. **Time Auditing**: `created_at`, `updated_at` on all tables
4. **Soft Deletes**: `is_active` flag instead of DELETE for audit compliance
5. **Enumerated Types**: Use VARCHAR with CHECK constraints for flexibility (can add new values without DB migration)
6. **JSONB for Flexible Schema**: `features`, `metadata`, `permissions` use JSONB for schema evolution
7. **Indexes for Performance**: Every foreign key and frequently filtered column indexed
8. **Referential Integrity**: Foreign keys with ON DELETE CASCADE/SET NULL as appropriate
9. **Uniqueness Constraints**: Business keys (code, sku, mrn) scoped by tenant

---

## Open Questions & Decisions Needed

1. **Consolidate `clients` vs `tenants`?**
   - Current: Both exist; are they the same thing?
   - Recommendation: Merge into single `tenants` table, remove `clients`

2. **`national_id` Encryption Strategy**?
   - Should be encrypted at rest (col-level encryption or application-level)
   - Decision needed: PostgreSQL pgcrypto or application-level?

3. **Activity Logs Partitioning Strategy**?
   - 1M+ rows per month expected
   - Recommendation: Monthly partitioning with `CREATE INDEX CONCURRENTLY`
   - Retention: Archive >7 years to object storage (S3/Blob)

4. **API Key Rotation Policy**?
   - Current: `hashed_secret` for rotation support
   - Need: Automated rotation reminder (90 days)

5. **Feature Flag Evaluation Performance**?
   - 216 features in current DB
   - Need: Redis cache for feature lookups (TTL 5 min)
   - Plan: Implement `feature_flags` service with Redis backend

6. **Sync Status Table Placement**?
   - `external_data_sync_status` may belong in product DBs
   - Decision: Move to product DB if sync is product-specific; keep in core if platform-wide

---

## Next Steps

1. **Task 0.2.1 Complete**: Schema design document finalized ✅
2. **Task 0.2.2**: Review & refine with team
   - Share this document with stakeholders
   - Get sign-off on table structures
   - Resolve open questions above
3. **Task 0.2.3**: Create `core_db` in PostgreSQL
   - Execute DDL statements
   - Create indexes concurrently
4. **Task 0.2.4**: Run migration scripts
   - Write Python ETL to migrate data from hospital_erp to core_db
5. **Task 0.2.5**: Seed initial data
   - Roles, permissions, products, plans
6. **Task 0.2.6**: Update `docker-compose.yml`
   - Add core_db service definition
   - Update product services to include core_db connection
7. **Task 0.2.7**: Migration verification queries
   - Row count comparisons
   - Foreign key integrity checks
   - Sample data validation

---

## Success Metrics

- ✅ All 37 tables created without errors
- ✅ All foreign keys properly constrained
- ✅ Indexes created concurrently (no locking)
- ✅ Seed data loaded (roles, permissions, products)
- ✅ Data migration validates (row counts ±0.1%)
- ✅ No FK violations in migrated data
- ✅ Application queries pass against core_db

---

**Created**: 2025-03-19
**Author**: PM Agent (Phase 0 Sprint 0.2)
**Status**: Draft - Ready for Review
