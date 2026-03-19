# Hospital ERP Base - Backend API Endpoints Documentation

**Base URL:** `/api/v1` (unless otherwise specified)
**Authentication:** JWT Bearer token (via `Authorization: Bearer <token>`)
**Multi-tenancy:** All endpoints enforce tenant isolation via `hospital_id` filtering

---

## Table of Contents

1. [Authentication & SSO](#authentication--sso)
2. [Tenants (Hospitals)](#tenants-hospitals)
3. [Users](#users)
4. [RBAC (Role-Based Access Control)](#rbac)
5. [Products & Categories](#products--categories)
6. [Licenses & Seat Management](#licenses--seat-management)
7. [Vendors](#vendors)
8. [Orders & Shopping Cart](#orders--shopping-cart)
9. [Invoices](#invoices)
10. [Payments](#payments)
11. [Patients](#patients)
12. [Staff](#staff)
13. [Departments](#departments)
14. [Rooms (Locations)](#rooms)
15. [Tariffs (Pricing)](#tariffs)
16. [Attendance](#attendance)
17. [Shifts](#shifts)
18. [Admin & Dashboard](#admin--dashboard)
19. [Integration APIs](#integration-apis)
20. [Inventory Items (Proxy)](#inventory-items-proxy)
21. [AI Services](#ai-services)
22. [Health & Monitoring](#health--monitoring)
23. [Database Health](#database-health)

---

## Authentication & SSO

### SSO Authentication
**Prefix:** `/sso` (no `/api/v1` prefix)

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/login` | Authenticate user and generate JWT token | None (public) |

### Auth Domain
**Prefix:** `/api/v1/auth`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/auth/login` | Login with email/password | None (public) |
| POST | `/auth/logout` | Logout and invalidate refresh token | Authenticated |
| POST | `/auth/refresh` | Refresh access token using refresh token | Authenticated |
| POST | `/auth/password-reset-request` | Request password reset email | None (public) |
| POST | `/auth/password-reset-confirm` | Confirm password reset with token | None (public) |
| GET | `/auth/sso-credentials/{provider}` | Get SSO provider credentials | Authenticated |

---

## Tenants (Hospitals)

**Prefix:** `/api/v1/tenants`
**Permission Pattern:** `hospitals:hospitals:*`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/` | List all hospitals (with filters: skip, limit, is_active, search, hospital_type) | `hospitals:hospitals:read` or `hospital_admin` or `superadmin` |
| POST | `/` | Create new hospital | `hospitals:hospitals:create` |
| GET | `/{hospital_id}` | Get hospital details by ID | `hospitals:hospitals:read` or `hospital_admin` |
| PATCH | `/{hospital_id}` | Update hospital details | `hospitals:hospitals:update` |
| POST | `/{hospital_id}/toggle-status` | Toggle hospital active status | `hospitals:hospitals:update` |
| POST | `/{hospital_id}/set-primary` | Set hospital as primary | `hospitals:hospitals:update` |
| DELETE | `/{hospital_id}` | Delete hospital | `hospitals:hospitals:delete` |
| GET | `/options/hospital-types` | Get available hospital type options | Public |
| GET | `/options/accreditations` | Get accreditation options | Public |
| GET | `/options/provinces` | Get Indonesian provinces list | Public |

---

## Users

**Prefix:** `/api/v1/users`
**Permission Pattern:** `users:users:*`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create new user | `users:users:create` |
| GET | `/` | List all users (filters: skip, limit, hospital_id) | `users:users:read` |
| GET | `/export` | Export all users as CSV | `users:users:read` |
| GET | `/me` | Get current user profile | Authenticated (no permission check) |
| GET | `/{user_id}` | Get specific user by ID | `users:users:read` |
| PATCH | `/{user_id}` | Update user | `users:users:update` |
| DELETE | `/{user_id}` | Delete user | `users:users:delete` |
| GET | `/{user_id}/activity-logs` | Get user's activity logs | `users:users:read` |
| GET | `/{user_id}/permissions` | Get user's permissions | `users:users:read` |
| POST | `/{user_id}/reset-password` | Reset user password (admin action) | `users:users:update` |
| GET | `/{user_id}/roles` | Get user's assigned roles | `users:users:read` + `roles:roles:read` |
| POST | `/{user_id}/roles` | Assign roles to user | `users:users:update` |
| DELETE | `/{user_id}/roles/{role_id}` | Remove role from user | `users:users:update` |
| POST | `/{user_id}/licenses` | Assign product license to user | `users:users:update` |
| DELETE | `/{user_id}/licenses/{product_id}` | Remove product license from user | `users:users:update` |
| GET | `/{user_id}/licenses` | Get user's product licenses | `users:users:read` |
| GET | `/licenses/hospital/{hospital_id}` | Get all user licenses for a hospital | `users:users:read` |

---

## RBAC (Role-Based Access Control)

**Prefix:** `/api/v1` (multiple endpoints)
**Permission Pattern:** `roles:*`, `permissions:*`, `modules:*`

### Permissions
| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/rbac/permissions` | List permissions (filters: skip, limit, search, module_id) | `permissions:read` or `superadmin` |
| GET | `/rbac/permissions/{permission_id}` | Get specific permission | `permissions:read` or `superadmin` |

### Roles
| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/rbac/roles` | List roles (filters: skip, limit, search) | `roles:read` or `superadmin` |
| GET | `/rbac/roles/{role_id}` | Get specific role (with optional permissions) | `roles:read` or `superadmin` |

### Modules & Menus
| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/rbac/modules` | List all modules with submodules | `modules:read` or `superadmin` |
| GET | `/rbac/menu` | Get user's menu structure based on permissions | Authenticated |

### User-Role Assignments
| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/rbac/user-roles/{user_id}` | Get roles for a specific user | `roles:read` |
| POST | `/rbac/user-roles/{user_id}/roles` | Assign roles to user | `roles:update` |
| DELETE | `/rbac/user-roles/{user_id}/roles/{role_id}` | Remove role from user | `roles:update` |

### Product Bundles
**Prefix:** `/api/v1/bundles`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/bundles` | List product bundles | `bundles:read` or `superadmin` |
| POST | `/bundles` | Create product bundle | `bundles:create` (superadmin only) |
| PATCH | `/bundles/{bundle_id}` | Update product bundle | `bundles:update` |
| DELETE | `/bundles/{bundle_id}` | Delete product bundle | `bundles:delete` |
| POST | `/bundles/{bundle_id}/toggle-status` | Toggle bundle active status | `bundles:update` |

---

## Products & Categories

**Prefix:** `/api/v1/products`
**Note:** Categories are global (not hospital-scoped). Products are hospital-scoped.

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/categories` | Create category (global) | `inventory:categories:create` |
| GET | `/categories` | List all categories (global) | `inventory:categories:view` |
| GET | `/categories/{category_id}` | Get specific category | `inventory:categories:view` |
| PATCH | `/categories/{category_id}` | Update category | `inventory:categories:update` |
| DELETE | `/categories/{category_id}` | Delete category | `inventory:categories:delete` |
| POST | `/categories/{category_id}/toggle-status` | Toggle category status | `inventory:categories:update` |

### Products
| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create product (hospital-scoped) | `inventory:products:create` |
| GET | `/` | List products (hospital-scoped, with filters) | `inventory:products:view` |
| GET | `/{product_id}` | Get specific product | `inventory:products:view` |
| PATCH | `/{product_id}` | Update product | `inventory:products:update` |
| DELETE | `/{product_id}` | Delete product | `inventory:products:delete` |
| POST | `/{product_id}/toggle-status` | Toggle product status | `inventory:products:update` |

### Product Plans
| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/plans` | Create product plan | `inventory:plans:create` |
| GET | `/plans` | List product plans | `inventory:plans:view` |
| GET | `/plans/{plan_id}` | Get specific plan | `inventory:plans:view` |
| PATCH | `/plans/{plan_id}` | Update plan | `inventory:plans:update` |
| DELETE | `/plans/{plan_id}` | Delete plan | `inventory:plans:delete` |

---

## Licenses & Seat Management

**Prefix:** `/api/v1/licenses`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/` | List licenses (filters: page, size, hospital_id, product_id, status) | `licenses:read` |
| GET | `/{license_id}` | Get specific license details | `licenses:read` (own hospital only) |
| POST | `/assign` | Assign license to hospital (create new license) | `licenses:assign` |
| PATCH | `/{license_id}` | Update license (status, expiration, seat capacity) | `licenses:update` |
| POST | `/{license_id}/revoke` | Revoke license | `licenses:update` |
| GET | `/{license_id}/seats` | List seat assignments for license | `licenses:read` |
| POST | `/{license_id}/seats/assign` | Assign single seat to user | `licenses:update` |
| POST | `/{license_id}/seats/bulk-assign` | Bulk assign seats to multiple users | `licenses:update` |
| DELETE | `/seats/{seat_assignment_id}` | Revoke seat assignment | `licenses:update` |

---

## Vendors

**Prefix:** `/api/v1/vendors`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create vendor | `vendors:vendors:create` |
| GET | `/` | List vendors (filters: skip, limit, hospital_id, is_active, search) | `vendors:vendors:read` |
| GET | `/{vendor_id}` | Get specific vendor | `vendors:vendors:read` |
| PATCH | `/{vendor_id}` | Update vendor | `vendors:vendors:update` |
| DELETE | `/{vendor_id}` | Delete vendor (soft delete via is_active) | `vendors:vendors:delete` |

---

## Orders & Shopping Cart

**Prefix:** `/api/v1/orders`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/` | List orders (filters: status_filter, page, limit) | `orders:read` |
| GET | `/{order_id}` | Get specific order details | `orders:read` |
| POST | `/checkout` | Convert cart to order (creates order, clears cart) | `orders:create` |
| POST | `/{order_id}/approve` | Approve order (pending_approval → approved) | `orders:approve` |
| POST | `/{order_id}/reject` | Reject order (terminal state) | `orders:approve` |
| POST | `/{order_id}/cancel` | Cancel order (pending_approval → cancelled) | `orders:cancel` |
| POST | `/{order_id}/mark-invoice` | Mark order as invoice_sent | `orders:approve` |
| POST | `/{order_id}/mark-payment` | Mark order as payment_received | `orders:approve` |
| POST | `/{order_id}/complete` | Mark order as completed | `orders:approve` |
| GET | `/escalated` | List escalated orders (pending > 48h) | `orders:read` |

### Shopping Cart
**Prefix:** `/api/v1/carts`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/` | Get user's cart | `orders:cart:*` (create/update/delete) |
| POST | `/items` | Add item to cart | `orders:cart:create` |
| PATCH | `/items/{item_id}` | Update cart item quantity | `orders:cart:update` |
| DELETE | `/items/{item_id}` | Remove item from cart | `orders:cart:delete` |
| DELETE | `/` | Clear entire cart | `orders:cart:delete` |

---

## Invoices

**Prefix:** `/api/v1/invoices`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create invoice from approved order | `invoices:create` |
| GET | `/` | List invoices (filters: status_filter, page, limit) | `invoices:read` |
| GET | `/{invoice_id}` | Get specific invoice | `invoices:read` |
| POST | `/{invoice_id}/send` | Send invoice via email | `invoices:send` |
| GET | `/{invoice_id}/pdf` | Download invoice PDF | `invoices:read` |
| POST | `/{invoice_id}/void` | Void invoice (cancels) | `invoices:void` |
| GET | `/overdue` | List overdue invoices (due date passed, unpaid) | `invoices:read` |

---

## Payments

**Prefix:** `/api/v1/payments`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Record payment against invoice | `payments:create` |
| GET | `/` | List payments (filters: status_filter, page, limit) | `payments:read` |
| GET | `/{payment_id}` | Get specific payment | `payments:read` |
| PATCH | `/{payment_id}` | Update payment | `payments:update` |
| POST | `/{payment_id}/verify` | Verify payment (mark as verified) | `payments:verify` |

---

## Patients

**Prefix:** `/api/v1/patients`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create patient | `patients:patients:create` |
| GET | `/` | List patients (filters: skip, limit, hospital_id, is_active, insurance_type, search, page) | `patients:patients:read` |
| POST | `/search` | Advanced patient search via POST body | `patients:patients:read` |
| GET | `/{patient_id}` | Get specific patient | `patients:patients:read` |
| PATCH | `/{patient_id}` | Update patient | `patients:patients:update` |
| DELETE | `/{patient_id}` | Delete patient (soft delete) | `patients:patients:delete` |
| GET | `/{patient_id}/medical-history` | Get patient's medical history | `patients:patients:read` |
| POST | `/{patient_id}/medical-history` | Add medical history entry | `patients:patients:update` |

---

## Staff

**Prefix:** `/api/v1/staff`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create staff member | `staff:staff:create` |
| GET | `/` | List staff (filters: skip, limit, hospital_id, department_id, is_active, search, page) | `staff:staff:read` |
| POST | `/search` | Advanced staff search via POST body | `staff:staff:read` |
| GET | `/{staff_id}` | Get specific staff member | `staff:staff:read` |
| PATCH | `/{staff_id}` | Update staff | `staff:staff:update` |
| DELETE | `/{staff_id}` | Delete staff (soft delete) | `staff:staff:delete` |
| GET | `/{staff_id}/schedule` | Get staff schedule | `staff:staff:read` |
| POST | `/{staff_id}/schedule` | Create/update staff schedule | `staff:staff:update` |

---

## Departments

**Prefix:** `/api/v1/departments`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create department | `departments:departments:create` |
| GET | `/` | List departments (filters: skip, limit, hospital_id, is_active, search) | `departments:departments:read` |
| GET | `/{department_id}` | Get specific department | `departments:departments:read` |
| PATCH | `/{department_id}` | Update department | `departments:departments:update` |
| DELETE | `/{department_id}` | Delete department | `departments:departments:delete` |
| GET | `/{department_id}/staff` | List staff in department | `departments:departments:read` |

---

## Rooms (Locations)

**Prefix:** `/api/v1/rooms`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create room/location | `rooms:rooms:create` |
| GET | `/` | List rooms (filters: skip, limit, hospital_id, department_id, room_type, is_active, search, parent_id, page) | `rooms:rooms:read` |
| POST | `/search` | Advanced room search via POST body | `rooms:rooms:read` |
| GET | `/{room_id}` | Get specific room | `rooms:rooms:read` |
| PATCH | `/{room_id}` | Update room | `rooms:rooms:update` |
| DELETE | `/{room_id}` | Delete room | `rooms:rooms:delete` |
| GET | `/tree` | Get room hierarchy tree | `rooms:rooms:read` |

---

## Tariffs (Pricing)

**Prefix:** `/api/v1/tariffs`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create tariff | `tariffs:tariffs:create` |
| GET | `/` | List tariffs (filters: skip, limit, hospital_id, category, is_active, search) | `tariffs:tariffs:read` |
| GET | `/{tariff_id}` | Get specific tariff | `tariffs:tariffs:read` |
| PATCH | `/{tariff_id}` | Update tariff | `tariffs:tariffs:update` |
| DELETE | `/{tariff_id}` | Delete tariff | `tariffs:tariffs:delete` |
| POST | `/{tariff_id}/toggle-status` | Toggle tariff status | `tariffs:tariffs:update` |

---

## Attendance

**Prefix:** `/api/v1/attendance`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create attendance record | `attendance:attendance:create` |
| GET | `/` | List attendance (filters: skip, limit, hospital_id, staff_id, date_from, date_to, status) | `attendance:attendance:read` |
| GET | `/{attendance_id}` | Get specific attendance record | `attendance:attendance:read` |
| PATCH | `/{attendance_id}` | Update attendance (e.g., check-out time) | `attendance:attendance:update` |
| DELETE | `/{attendance_id}` | Delete attendance record | `attendance:attendance:delete` |
| POST | `/bulk-create` | Bulk create attendance records | `attendance:attendance:create` |
| GET | `/summary` | Get attendance summary (by staff/department) | `attendance:attendance:read` |

---

## Shifts

**Prefix:** `/api/v1/shifts`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/` | Create shift definition | `shifts:shifts:create` |
| GET | `/` | List shifts (filters: skip, limit, is_active, search) | `shifts:shifts:read` |
| GET | `/{shift_id}` | Get specific shift | `shifts:shifts:read` |
| PATCH | `/{shift_id}` | Update shift | `shifts:shifts:update` |
| DELETE | `/{shift_id}` | Delete shift | `shifts:shifts:delete` |
| POST | `/{shift_id}/toggle-status` | Toggle shift active status | `shifts:shifts:update` |

---

## Admin & Dashboard

**Prefix:** `/api/v1/admin`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/dashboard/metrics` | Superadmin dashboard metrics (hospital counts, orders, licenses, health indicators) | `admin:dashboard:read` or `superadmin` |
| GET | `/hospital-admin/dashboard/metrics` | Hospital admin dashboard metrics (licenses, cart, orders, users) | `hospital_admin` role only |
| GET | `/activity-logs` | List activity logs (filters: skip, limit, user_id, action, resource_type, date_from, date_to) | `admin:activity:read` or `superadmin` |

---

## Integration APIs

**Prefix:** `/api/v1/integration`
**Authentication:** API Key via `X-API-Key` header (not JWT for some endpoints)

| Method | Endpoint | Description | Authentication |
|--------|----------|-------------|----------------|
| POST | `/license/validate` | Validate user license for external systems | API Key + JWT |
| POST | `/api-key/generate` | Generate new API key | `integration:apikey:create` |
| GET | `/api-key/validate` | Validate API key | API Key |
| GET | `/api-keys` | List API keys | `integration:apikey:read` |
| DELETE | `/api-keys/{key_id}` | Revoke API key | `integration:apikey:delete` |
| POST | `/webhook/config` | Create webhook configuration | `integration:webhook:create` |
| GET | `/webhook/configs` | List webhook configs | `integration:webhook:read` |
| DELETE | `/webhook/configs/{config_id}` | Delete webhook config | `integration:webhook:delete` |
| POST | `/webhook/test` | Test webhook delivery | `integration:webhook:test` |

---

## Inventory Items (Proxy)

**Prefix:** `/api/v1/inventory` (note: no `/inventory/items` - it's `/inventory` directly)
**Note:** This is a read-only proxy to an external Inventory Management System API. JWT is forwarded for audit.

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| GET | `/health` | Check inventory API health (public) | None (public) |
| GET | `/items` | List inventory items with stock levels | `inventory:items:read` |
| GET | `/items/{item_id}` | Get specific inventory item | `inventory:items:read` |
| GET | `/stock` | Get stock levels (with filters) | `inventory:stock:read` |
| GET | `/low-stock` | Get low stock alerts | `inventory:stock:read` |
| GET | `/categories` | List inventory categories | `inventory:categories:view` |
| GET | `/locations` | List storage locations | `inventory:locations:view` |

---

## AI Services

**Prefix:** `/api/v1/ai`

| Method | Endpoint | Description | Permissions |
|--------|----------|-------------|-------------|
| POST | `/recommend-products` | AI-powered product recommendations | `ai:recommend:use` |
| POST | `/suggest-bundles` | Suggest product bundles | `ai:bundles:use` |
| POST | `/analyze-uniqueness` | Analyze product uniqueness vs competitors | `ai:analyze:use` |
| POST | `/optimize-pricing` | Pricing optimization based on market data | `ai:pricing:use` |

---

## Health & Monitoring

**Prefix:** `/api/v1/monitoring`

| Method | Endpoint | Description | Authentication |
|--------|----------|-------------|----------------|
| GET | `/health` | Basic health check (fast, no dependencies) | None |
| GET | `/health/live` | Liveness probe (Kubernetes) | None |
| GET | `/health/ready` | Readiness probe (checks DB & Redis) | None |
| GET | `/health/detailed` | Comprehensive health with all subsystems | None |
| GET | `/metrics` | API performance metrics summary | None |
| GET | `/metrics/endpoints` | Per-endpoint performance breakdown | None |
| GET | `/metrics/recent` | Recent API requests (debug) | None |
| GET | `/metrics/cache` | Redis cache statistics | None |
| POST | `/metrics/reset` | Reset collected metrics | Admin |

---

## Database Health

**Prefix:** `/api/v1/database`

| Method | Endpoint | Description | Authentication |
|--------|----------|-------------|----------------|
| GET | `/health` | Check all database connections | None |
| GET | `/health/{client_code}` | Check specific client database | None |
| GET | `/connections` | List active database connections | None |
| POST | `/connections/{client_code}/test` | Test connection to client database | Admin |
| DELETE | `/connections/{client_code}` | Close client connection | Admin |

---

## Notes

### Permission Format
Permissions follow the pattern: `module:submodule:action`
- Examples: `patients:patients:read`, `inventory:products:create`, `orders:approve`
- Special: `superadmin` role bypasses all checks, `hospital_admin` role has implicit access to own hospital

### Multi-Tenancy
- **Superadmin**: Can access all hospitals' data
- **Hospital Admin**: Automatically scoped to their own hospital (no explicit permission check needed for own hospital)
- **Regular Users**: Explicit permission required + hospital scoping

### Common Query Parameters
- `skip` (int): Pagination offset
- `limit` (int): Page size (usually max 100-200)
- `hospital_id` (UUID): Filter by hospital (for admins)
- `search` (str): Text search across name/description fields
- `is_active` (bool): Filter by active status

### Response Formats
- List endpoints typically return paginated responses with `items`, `total`, `page`, `size`, `total_pages`
- Single resource endpoints return the resource object
- Many endpoints support filtering via query parameters

---

## Quick Reference by Domain

| Domain | Prefix | Main Permissions | Key Features |
|--------|--------|------------------|--------------|
| Auth | `/api/v1/auth` | None (public) | Login, logout, refresh, password reset |
| Tenants | `/api/v1/tenants` | `hospitals:*` | Hospital management, multi-tenancy |
| Users | `/api/v1/users` | `users:*` | User CRUD, role assignment, licenses |
| RBAC | `/api/v1/rbac`, `/api/v1/bundles` | `roles:*`, `permissions:*` | Permissions, roles, modules, menus |
| Products | `/api/v1/products` | `inventory:*` | Categories, products, plans (hierarchical) |
| Licenses | `/api/v1/licenses` | `licenses:*` | License assignment, seat management |
| Vendors | `/api/v1/vendors` | `vendors:*` | Vendor management |
| Orders | `/api/v1/orders`, `/api/v1/carts` | `orders:*`, `orders:cart:*` | Shopping cart, order lifecycle |
| Invoices | `/api/v1/invoices` | `invoices:*` | Invoice generation, sending, PDF |
| Payments | `/api/v1/payments` | `payments:*` | Payment recording, verification |
| Patients | `/api/v1/patients` | `patients:*` | Patient management, medical history |
| Staff | `/api/v1/staff` | `staff:*` | Staff management, schedules |
| Departments | `/api/v1/departments` | `departments:*` | Department management |
| Rooms | `/api/v1/rooms` | `rooms:*` | Room/location management, hierarchy |
| Tariffs | `/api/v1/tariffs` | `tariffs:*` | Pricing tariff management |
| Attendance | `/api/v1/attendance` | `attendance:*` | Attendance tracking, bulk create |
| Shifts | `/api/v1/shifts` | `shifts:*` | Shift definition management |
| Admin | `/api/v1/admin` | `admin:*` | Dashboard metrics, activity logs |
| Integration | `/api/v1/integration` | `integration:*` | API keys, webhooks, external auth |
| Inventory | `/api/v1/inventory` | `inventory:*` | Proxy to external inventory API |
| AI | `/api/v1/ai` | `ai:*` | Gemini AI services |
| Monitoring | `/api/v1/monitoring` | None | Health checks, metrics |
| Database | `/api/v1/database` | None | Database connection management |

---

**Document Version:** 1.0
**Last Updated:** 2026-03-17
**Generated From:** Backend codebase analysis (router files)
