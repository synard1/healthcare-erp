# Hierarchical RBAC Permission System Documentation

## Overview

This document describes the comprehensive hierarchical permission system implemented in the Hospital ERP Base project. The system provides granular, future-proof permission management suitable for multi-tenant SaaS platforms.

---

## Table of Contents

1. [Architecture](#architecture)
2. [Permission Structure](#permission-structure)
3. [Database Schema](#database-schema)
4. [Backend Implementation](#backend-implementation)
5. [Frontend Implementation](#frontend-implementation)
6. [Usage Examples](#usage-examples)
7. [Migration Guide](#migration-guide)
8. [Best Practices](#best-practices)

---

## Architecture

### Permission Hierarchy

```
Module (Billing)
    └── Group (Invoices)
        └── Action (create, read, update, delete, export, print, send)
```

**Format:** `module:group:action`

**Examples:**
- `billing:invoices:read` - View invoice list
- `billing:invoices:create` - Create new invoice
- `billing:payments:refund` - Process payment refund
- `billing:reports:revenue:export` - Export revenue reports

### Permission Flow

```
User Login
    ↓
Get User Roles from DB
    ↓
Get Role Permissions from DB
    ↓
Extract Permission Names
    ↓
Create JWT Token with permissions array
    ↓
Frontend reads permissions from JWT
    ↓
UI components check permissions via usePermissions hook
```

---

## Permission Structure

### Available Modules

| Module | Description |
|--------|-------------|
| `dashboard` | Dashboard & Analytics |
| `users` | User Management |
| `roles` | Role Management |
| `permissions` | Permission Management |
| `hospitals` | Hospital/Tenant Management |
| `patients` | Patient Records (EMR) |
| `radiology` | Radiology (RIS/PACS) |
| `pharmacy` | Pharmacy Management |
| `lab` | Laboratory Information System |
| `billing` | Billing & Invoicing |
| `appointments` | Appointment Scheduling |
| `finance` | Financial Management |
| `hr` | Human Resources |
| `inventory` | Inventory & Procurement |
| `reports` | Reports & Analytics |
| `settings` | System Settings |
| `audit` | Audit Logs |

### Available Actions

| Action | Description |
|--------|-------------|
| `read` | View/List items |
| `create` | Create new items |
| `update` | Modify existing items |
| `delete` | Delete/Void items |
| `export` | Export data |
| `print` | Print documents |
| `send` | Send via email |
| `approve` | Approve items |
| `reject` | Reject items |
| `process` | Process items |
| `refund` | Process refunds |
| `cancel` | Cancel items |
| `view` | View (reports) |
| `manage` | Full management |

### Billing Module Permission Groups

```typescript
// Example: Full billing permissions structure
const BILLING_PERMISSIONS = {
  invoices: [
    'billing:invoices:read',
    'billing:invoices:create',
    'billing:invoices:update',
    'billing:invoices:delete',
    'billing:invoices:export',
    'billing:invoices:print',
    'billing:invoices:send',
  ],
  payments: [
    'billing:payments:read',
    'billing:payments:create',
    'billing:payments:refund',
    'billing:payments:cancel',
    'billing:payments:export',
  ],
  claims: [
    'billing:claims:read',
    'billing:claims:create',
    'billing:claims:approve',
    'billing:claims:reject',
    'billing:claims:process',
    'billing:claims:export',
  ],
  reports: [
    'billing:reports:revenue:read',
    'billing:reports:revenue:export',
    'billing:reports:outstanding:read',
    'billing:reports:outstanding:export',
    'billing:reports:insurance:read',
    'billing:reports:insurance:export',
  ],
  settings: [
    'billing:settings:tariffs:read',
    'billing:settings:tariffs:update',
    'billing:settings:payment_methods:read',
    'billing:settings:payment_methods:update',
    'billing:settings:discounts:read',
    'billing:settings:discounts:update',
  ],
};
```

---

## Database Schema

### Permissions Table

```sql
CREATE TABLE public.permissions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,  -- e.g., 'billing:invoices:create'
    description VARCHAR(255),
    module VARCHAR(100) NOT NULL,        -- e.g., 'Billing'
    category_name VARCHAR(100),          -- e.g., 'Finance'
    permission_group VARCHAR(50),        -- e.g., 'invoices' (NEW - for hierarchical structure)
);
```

### Role-Permission Mapping

```sql
CREATE TABLE public.role_permissions (
    role_id UUID REFERENCES roles(id) ON DELETE CASCADE,
    permission_id UUID REFERENCES permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);
```

---

## Backend Implementation

### Model (SQLAlchemy)

```python
# backend/app/domain/rbac/models.py

class Permission(Base):
    __tablename__ = "permissions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(String(255), nullable=True)
    module = Column(String(100), nullable=False)
    category_name = Column(String(100), nullable=True)
    permission_group = Column(String(50), nullable=True)  # NEW
    
    roles = relationship("Role", secondary=role_permissions, back_populates="permissions")
```

### JWT Token Creation

```python
# backend/app/core/security.py

def create_access_token(
    subject: Union[str, Any], 
    hospital_id: Union[str, Any] = None,
    roles: list[str] = None,
    permissions: list[str] = None,  # Array of permission strings
    expires_delta: timedelta = None
) -> str:
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "hospital_id": str(hospital_id) if hospital_id else None,
        "roles": roles or ["user"],
        "permissions": permissions or []  # Hierarchical permissions
    }
    # ... encode JWT
```

### Login Endpoint

```python
# backend/app/domain/auth/router.py

@router.post("/login")
async def login_for_access_token(...):
    user = await services.authenticate_user(db, form_data)
    
    # Extract unique permissions from all roles
    user_permissions = list({p.name for r in user.roles for p in r.permissions})
    
    access_token = create_access_token(
        subject=user.id,
        hospital_id=user.hospital_id,
        roles=[r.name for r in user.roles],
        permissions=user_permissions,  # Include in JWT
        expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}
```

---

## Frontend Implementation

### Permission Constants

```typescript
// frontend/src/config/permissions.ts

import { PERMISSION_MODULES, PERMISSION_ACTIONS, getPermission } from '@/config/permissions';

// Usage: getPermission('billing', 'invoices', 'create')
// Result: 'billing:invoices:create'
```

### usePermissions Hook

```typescript
// frontend/src/hooks/usePermissions.ts

const { 
  hasPermission,           // Check single permission
  hasAnyPermission,       // Check any of permissions (OR)
  hasAllPermissions,      // Check all permissions (AND)
  hasModulePermission,    // Check module access (billing:*)
  hasGroupPermission,     // Check group access (billing:invoices:*)
  hasAction,              // Check specific action
  canAccessBilling,       // Pre-built billing access object
  canAccessPatients,      // Pre-built patients access object
  isSuperAdmin,
  isHospitalAdmin,
} = usePermissions();
```

### PermissionGuard Component

```tsx
// Single permission
<PermissionGuard permission="billing:invoices:create">
  <Button>Create Invoice</Button>
</PermissionGuard>

// Multiple permissions (OR)
<PermissionGuard permission={['billing:invoices:read', 'billing:payments:read']}>
  <Link>View Transactions</Link>
</PermissionGuard>

// Multiple permissions (AND)
<PermissionGuard permission={['billing:invoices:read', 'billing:invoices:create']} requireAll>
  <div>Full Access</div>
</PermissionGuard>
```

### ModuleGuard Component

```tsx
// Check module-level access
<ModuleGuard module={PERMISSION_MODULES.BILLING}>
  <BillingDashboard />
</ModuleGuard>
```

### GroupGuard Component

```tsx
// Check group-level access within module
<GroupGuard 
  module={PERMISSION_MODULES.BILLING} 
  group="invoices"
>
  <InvoiceList />
</GroupGuard>
```

### ActionGuard Component

```tsx
// Check specific action
<ActionGuard 
  module={PERMISSION_MODULES.BILLING} 
  group="invoices" 
  action={PERMISSION_ACTIONS.CREATE}
>
  <Button>Create Invoice</Button>
</ActionGuard>
```

### Pre-built Access Objects

```tsx
const { canAccessBilling } = usePermissions();

// Direct boolean checks
if (canAccessBilling.invoices.read) {
  // show invoice list
}

if (canAccessBilling.invoices.create) {
  // show create button
}

if (canAccessBilling.payments.refund) {
  // show refund button
}

if (canAccessBilling.reports.revenue.export) {
  // show export button
}
```

---

## Usage Examples

### Example 1: Invoice Management Page

```tsx
import { 
  PermissionGuard, 
  ModuleGuard, 
  GroupGuard, 
  ActionGuard,
  PERMISSION_MODULES,
  PERMISSION_ACTIONS 
} from '@/components/auth/PermissionGuard';
import { usePermissions } from '@/hooks/usePermissions';

export function InvoiceManagementPage() {
  const { canAccessBilling } = usePermissions();

  return (
    <ModuleGuard module={PERMISSION_MODULES.BILLING}>
      <div className="invoice-page">
        <h1>Invoice Management</h1>

        {/* Header Actions */}
        <div className="flex gap-2">
          <ActionGuard 
            module={PERMISSION_MODULES.BILLING}
            group="invoices"
            action={PERMISSION_ACTIONS.CREATE}
          >
            <Button>Create Invoice</Button>
          </ActionGuard>

          <ActionGuard 
            module={PERMISSION_MODULES.BILLING}
            group="invoices"
            action={PERMISSION_ACTIONS.EXPORT}
          >
            <Button variant="outline">Export</Button>
          </ActionGuard>
        </div>

        {/* Invoice List - Check read permission */}
        <GroupGuard 
          module={PERMISSION_MODULES.BILLING}
          group="invoices"
        >
          <InvoiceList />
        </GroupGuard>

        {/* Payment Section */}
        <GroupGuard 
          module={PERMISSION_MODULES.BILLING}
          group="payments"
        >
          <PaymentSection />
        </GroupGuard>

        {/* Reports Section */}
        <GroupGuard 
          module={PERMISSION_MODULES.BILLING}
          group="reports"
        >
          <ReportsSection />
        </GroupGuard>

        {/* Settings - Only for tariff management */}
        <PermissionGuard permission="billing:settings:tariffs:update">
          <TariffSettings />
        </PermissionGuard>
      </div>
    </ModuleGuard>
  );
}
```

### Example 2: Role-Based Menu

```tsx
import { usePermissions } from '@/hooks/usePermissions';

export function SidebarMenu() {
  const { hasModulePermission, canAccessBilling } = usePermissions();

  return (
    <nav>
      {/* Always show dashboard */}
      <NavItem path="/dashboard" icon={Dashboard} />

      {/* Show billing menu if has any billing permission */}
      {hasModulePermission('billing') && (
        <NavItem path="/billing" icon={DollarSign}>
          {canAccessBilling.invoices.read && <NavItem path="/billing/invoices" />}
          {canAccessBilling.payments.read && <NavItem path="/billing/payments" />}
          {canAccessBilling.claims.read && <NavItem path="/billing/claims" />}
          {canAccessBilling.reports.revenue.read && <NavItem path="/billing/reports" />}
        </NavItem>
      )}
    </nav>
  );
}
```

### Example 3: API Request with Permission Check

```tsx
const { hasAction } = usePermissions();

const handleCreateInvoice = async () => {
  if (!hasAction('billing', 'invoices', 'create')) {
    toast.error('You do not have permission to create invoices');
    return;
  }

  await createInvoiceAPI(data);
};
```

---

## Migration Guide

### Step 1: Database Migration

```bash
# Apply migration to add permission_group column
psql -h localhost -U postgres -d hospital_erp -f \
  supabase/migrations/20260302000002_add_permission_group_column.sql
```

### Step 2: Update Permissions

```bash
# Option A: Clean slate - clear and reseed
psql -h localhost -U postgres -d hospital_erp -c "DELETE FROM role_permissions;"
psql -h localhost -U postgres -d hospital_erp -c "DELETE FROM permissions;"
psql -h localhost -U postgres -d hospital_erp -f \
  supabase/seeders/init_rbac_data_v3_hierarchical.sql

# Option B: Add new permissions to existing (careful with duplicates)
```

### Step 3: Restart Backend

```bash
# Restart backend to pick up model changes
cd backend
uvicorn app.main:app --reload
```

### Step 4: Test Login

```bash
# Login and verify JWT contains hierarchical permissions
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=demo@kt.com&password=demo123"

# Decode JWT to verify permissions array contains:
# ["billing:invoices:read", "billing:invoices:create", ...]
```

### Step 5: Verify Frontend

1. Login as demo user
2. Open browser console
3. Check `localStorage` or context for user permissions
4. Test PermissionGuard components

---

## Best Practices

### 1. Always Use Hierarchical Checks

```tsx
// ❌ Bad - Hardcoded string
<PermissionGuard permission="billing:invoices:create">

// ✅ Good - Use constants
<ActionGuard 
  module={PERMISSION_MODULES.BILLING} 
  group="invoices" 
  action={PERMISSION_ACTIONS.CREATE}
/>
```

### 2. Use Pre-built Access Objects

```tsx
// ❌ Bad - Manual check
const { hasAction } = usePermissions();
if (hasAction('billing', 'invoices', 'create')) { ... }

// ✅ Good - Pre-built object
const { canAccessBilling } = usePermissions();
if (canAccessBilling.invoices.create) { ... }
```

### 3. Super Admin Bypass

The system automatically grants superadmin users access to everything:

```typescript
// This is automatically handled in usePermissions
if (isSuperAdmin) {
  return true; // Grant all access
}
```

### 4. Add New Permissions

When adding new features, follow the hierarchy:

1. Determine the **module** (e.g., `billing`)
2. Determine the **group** (e.g., `refunds`)
3. Determine the **action** (e.g., `approve`)
4. Add to seeder: `billing:refunds:approve`
5. Add to `frontend/src/config/permissions.ts`

### 5. Database Indexes

The migration creates indexes for performance:

```sql
CREATE INDEX idx_permissions_permission_group ON permissions(permission_group);
CREATE INDEX idx_permissions_module_group ON permissions(module, permission_group);
```

---

## Troubleshooting

### Permission Check Returns False

1. Check role is assigned to user
2. Verify permissions are in JWT token
3. Check permission string matches exactly (case-sensitive)
4. Verify role has the permission in `role_permissions` table

### JWT Token Missing Permissions

1. Check login endpoint returns permissions
2. Verify `user.roles` eager loads permissions
3. Check `create_access_token` includes permissions

### Frontend Not Updating

1. Clear browser localStorage
2. Re-login to get new JWT with permissions
3. Check browser console for errors

---

## Future Enhancements

1. **Permission Groups API** - Endpoint to fetch permissions by module/group
2. **Custom Permissions** - Allow admins to create custom permissions
3. **Permission Templates** - Pre-defined permission sets for common roles
4. **Audit Trail** - Log all permission changes
5. **API Versioning** - Maintain backward compatibility

---

## Changelog

### Version 2.0.0 (2026-03-02)

#### New Features

1. **Hierarchical Permission Structure**
   - New format: `module:group:action` (e.g., `billing:invoices:create`)
   - Support for nested actions (e.g., `billing:reports:revenue:export`)
   - 150+ permissions across 17 modules

2. **New Database Column**
   - Added `permission_group` column to `permissions` table
   - Indexes for faster group-based queries

3. **New Frontend Components**
   - `ModuleGuard` - Check module-level access
   - `GroupGuard` - Check group-level access within module
   - `ActionGuard` - Check specific action
   - Pre-built access objects (`canAccessBilling`, `canAccessPatients`)

4. **Updated Permission Check Page**
   - Hierarchical display with expandable modules
   - Group-based permission visualization
   - Permission count per group
   - Visual indicators for granted permissions

#### Files Changed

| File | Change Type | Description |
|------|-------------|-------------|
| `supabase/migrations/20260302000002_add_permission_group_column.sql` | NEW | DB migration for permission_group |
| `supabase/seeders/init_rbac_data_v3_hierarchical.sql` | NEW | Seeder with 150+ hierarchical permissions |
| `backend/app/domain/rbac/models.py` | MODIFIED | Added permission_group column |
| `backend/app/domain/rbac/schemas.py` | MODIFIED | Added permission_group to schemas |
| `backend/app/domain/auth/services.py` | MODIFIED | Updated mock with hierarchical permissions |
| `frontend/src/config/permissions.ts` | NEW | Permission constants & helpers |
| `frontend/src/hooks/usePermissions.ts` | MODIFIED | Added hierarchical checks |
| `frontend/src/components/auth/PermissionGuard.tsx` | MODIFIED | Added ModuleGuard, GroupGuard, ActionGuard |
| `frontend/src/api/users.ts` | MODIFIED | Added CRUD for roles/permissions |
| `frontend/src/pages/account/members/permissions-check/components/permissions-check.tsx` | MODIFIED | Hierarchical display |
| `docs/RBAC_HIERARCHICAL_PERMISSIONS.md` | NEW | Full documentation |

#### Breaking Changes

- Old permission format (`users:read`, `billing:create`) no longer works
- Must run new seeder to populate hierarchical permissions
- JWT tokens will contain new permission format

---

## Complete File Reference

### Database

| File | Description |
|------|-------------|
| `supabase/migrations/20260302000001_add_rbac_columns.sql` | Original RBAC migration |
| `supabase/migrations/20260302000002_add_permission_group_column.sql` | NEW - permission_group column |
| `supabase/seeders/init_rbac_data_v2.sql` | Original seeder (deprecated) |
| `supabase/seeders/init_rbac_data_v3_hierarchical.sql` | NEW - Hierarchical permissions |

### Backend

| File | Description |
|------|-------------|
| `backend/app/domain/rbac/models.py` | Permission & Role SQLAlchemy models |
| `backend/app/domain/rbac/schemas.py` | Pydantic schemas for API |
| `backend/app/domain/rbac/router.py` | RBAC API endpoints |
| `backend/app/domain/rbac/services.py` | RBAC business logic |
| `backend/app/domain/auth/router.py` | Login endpoint with permissions |
| `backend/app/domain/auth/services.py` | Auth service with mock data |
| `backend/app/core/security.py` | JWT token creation |
| `backend/app/domain/users/services.py` | User service with role loading |

### Frontend - Core

| File | Description |
|------|-------------|
| `frontend/src/config/permissions.ts` | NEW - Permission constants & helpers |
| `frontend/src/hooks/usePermissions.ts` | Permission checking hook |
| `frontend/src/components/auth/PermissionGuard.tsx` | Guard components |
| `frontend/src/components/auth/RoleGuard.tsx` | Role-based guards |
| `frontend/src/auth/lib/models.ts` | User model with permissions |
| `frontend/src/auth/adapters/supabase-adapter.ts` | Auth adapter |

### Frontend - API

| File | Description |
|------|-------------|
| `frontend/src/api/users.ts` | Users, Roles, Permissions API |

### Frontend - Pages

| File | Description |
|------|-------------|
| `frontend/src/pages/account/members/roles/components/roles.tsx` | Roles management page |
| `frontend/src/pages/account/members/permissions-check/components/permissions-check.tsx` | MODIFIED - Permission matrix |

### Documentation

| File | Description |
|------|-------------|
| `docs/RBAC_HIERARCHICAL_PERMISSIONS.md` | Full system documentation |
| `docs/RBAC_ENHANCEMENT.md` | Original RBAC enhancement doc |

---

## Quick Reference

### Permission Format

```
{module}:{group}:{action}
```

Examples:
- `billing:invoices:read`
- `billing:payments:refund`
- `billing:reports:revenue:export`
- `patients:medical_records:create`

### Available Modules

```typescript
const PERMISSION_MODULES = {
  DASHBOARD: 'dashboard',
  USERS: 'users',
  ROLES: 'roles',
  PERMISSIONS: 'permissions',
  HOSPITALS: 'hospitals',
  PATIENTS: 'patients',
  RADIOLOGY: 'radiology',
  PHARMACY: 'pharmacy',
  LAB: 'lab',
  BILLING: 'billing',
  APPOINTMENTS: 'appointments',
  FINANCE: 'finance',
  HR: 'hr',
  INVENTORY: 'inventory',
  REPORTS: 'reports',
  SETTINGS: 'settings',
  AUDIT: 'audit',
} as const;
```

### Available Actions

```typescript
const PERMISSION_ACTIONS = {
  READ: 'read',
  CREATE: 'create',
  UPDATE: 'update',
  DELETE: 'delete',
  EXPORT: 'export',
  PRINT: 'print',
  SEND: 'send',
  APPROVE: 'approve',
  REJECT: 'reject',
  PROCESS: 'process',
  REFUND: 'refund',
  CANCEL: 'cancel',
  VIEW: 'view',
  MANAGE: 'manage',
} as const;
```

---

*Document generated: 2026-03-02*
*Project: Hospital ERP Base*
*Version: 2.0.0*
