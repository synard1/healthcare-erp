# Sprint 0.3.1: Monolith Analysis - Router Classification

**Date**: 2025-03-19
**Task**: 0.3.1 - Refactor main.py to be ultra-thin
**Status**: IN PROGRESS - Analysis Phase

---

## Current State Analysis

**File**: `backend/app/main.py` (232 lines)
**Architecture**: Monolith FastAPI application with all domain routers mixed together
**Database**: Legacy `hospital_erp` database (via `DATABASE_URL`)

### Complete Router Inventory

| # | Router Import | Prefix | Tag | Database (assumed) | Core? | Action |
|---|---------------|--------|-----|-------------------|-------|--------|
| 1 | tenants_router | /api/v1/tenants | tenants | core_db | ✅ CORE | KEEP |
| 2 | users_router | /api/v1/users | users | core_db | ✅ CORE | KEEP |
| 3 | auth_router | /api/v1/auth | auth | core_db | ✅ CORE | KEEP |
| 4 | rbac_router | /api/v1 | rbac | core_db | ✅ CORE | KEEP |
| 5 | products_router | /api/v1/products | products | core_db | ✅ CORE | KEEP |
| 6 | licenses_router | /api/v1/licenses | licenses | core_db | ✅ CORE | KEEP |
| 7 | vendors_router | /api/v1/vendors | vendors | core_db | ✅ CORE | KEEP |
| 8 | invoices_router | /api/v1/invoices | invoices | **product** | ❌ PRODUCT | REMOVE |
| 9 | orders_router | /api/v1/orders | orders | **product** | ❌ PRODUCT | REMOVE |
| 10 | bundles_router | /api/v1/bundles | bundles | **product** | ❌ PRODUCT | REMOVE |
| 11 | ai_router | /api/v1/ai | ai | **product** | ❌ PRODUCT | REMOVE |
| 12 | departments_router | /api/v1/departments | departments | core_db | ✅ CORE | KEEP |
| 13 | rooms_router | /api/v1/rooms | rooms | core_db | ✅ CORE | KEEP |
| 14 | tariffs_router | /api/v1/tariffs | tariffs | core_db | ✅ CORE | KEEP |
| 15 | patients_router | /api/v1/patients | patients | core_db | ✅ CORE | KEEP |
| 16 | staff_router | /api/v1/staff | staff | core_db | ✅ CORE | KEEP |
| 17 | attendance_router | /api/v1/attendance | attendance | core_db | ✅ CORE | KEEP |
| 18 | shifts_router | /api/v1/shifts | shifts | core_db | ✅ CORE | KEEP |
| 19 | payments_router | /api/v1/payments | payments | **product** | ❌ PRODUCT | REMOVE |
| 20 | admin_router | /admin | (none) | mixed | ⚠️ INFRA | MOVE TO SEPARATE |
| 21 | integration_router | /api/v1/integration | integration | core_db | ✅ CORE | KEEP |
| 22 | inventory_items_router | /api/v1 | (none) | **product/integration** | ⚠️ PROXY | KEEP (proxy) |
| 23 | health_router | /api/v1/monitoring | monitoring | core_db | ✅ CORE | KEEP |
| 24 | db_optimization_router | /api/v1/db-optimization | db, optimization | **admin only** | ⚠️ INFRA | MOVE TO SEPARATE |
| 25 | sso_auth_router | /api/v1 | sso | **legacy** | ❌ LEGACY | REMOVE |
| 26 | database_health_router | /api/v1 | database | **legacy** | ❌ LEGACY | REMOVE |

---

## Classification Logic

### ✅ CORE (Keep in main.py)
These endpoints serve the **Core Platform** functionality and must remain in the Core API:

**Multi-tenancy & User Management**:
- `tenants`, `users`, `user_roles` (within users_router)
- `auth` (login, validate, token refresh)

**RBAC**:
- `roles`, `permissions`, `role_permissions` (rbac_router)

**Product Catalog** (shared reference):
- `products`, `product_plans`, `modules`, `sub_modules`, `features`
- `product_modules`, `product_plan_modules`
- `product_bundles` (note: bundles_router currently handles product bundles which are PRODUCT-SPECIFIC bundles, not the core product_bundles table)
  - **⚠️ CHECK**: Does products_router already cover core `product_bundles` table? If not, need separate router.

**Licensing**:
- `licenses`, `hospital_subscriptions`, `hospital_addons`, `hospital_feature_overrides`

**Shared Reference Data**:
- `departments`, `staff`, `patients`, `rooms`, `seat_assignments`
- `categories`, `items`, `vendors`, `tariffs`
- `attendance`, `shifts`, `staff_shifts`

**Integration & Audit**:
- `activity_logs` (likely in admin_router or separate)
- `api_keys`, `webhook_configs`, `webhook_events`

### ❌ PRODUCT-SPECIFIC (Remove)
These belong in separate product services:

**Invoices** (likely RIS or Billing product):
- `invoices_router` → Move to RIS service (if RIS handles invoicing) or separate Billing service

**Orders** (Inventory product):
- `orders_router` → Move to Inventory service

**Product Bundles** (Product-specific bundling):
- `bundles_router` → Move to Product Catalog management or separate Product Management service
  - Note: Core has `product_bundles` table (catalog-level bundles), but this router likely handles order-level/inventory bundles

**AI** (AI/ML product feature):
- `ai_router` → Move to AI service (could be standalone or part of RIS)

**Payments** (Billing/Finance product):
- `payments_router` → Move to Billing service or separate Payments service

### ❌ LEGACY/DUPLICATE (Remove)
These appear to be old endpoints that should be consolidated:

**SSO Auth**:
- `sso_auth_router` - Supabase Auth already provides this via `auth_router`

**Database Health**:
- `database_health_router` - Already covered by `health_router` or `db_optimization_router`

### ⚠️ INFRASTRUCTURE (Consider moving or keeping)

**Admin Router**:
- Contains admin metrics, dashboard data
- **Decision**: Should this be in Core API or separate Admin service?
  - If admin endpoints only show aggregated operational data, they could stay
  - If admin endpoints manage core entities, they should be integrated into respective domain routers
  - **Recommendation**: Keep temporarily, but split into:
    - System health/metrics → `/admin/health`, `/admin/metrics` (keep in Core)
    - Admin CRUD for core entities → move to respective routers (e.g., `/admin/tenants` → `tenants_router`)

**Inventory Items Router**:
- Currently read-only proxy to inventory database
- **Decision**: This is an **integration endpoint** that proxies to another product service
- **Option A**: Keep in Core API as integration proxy (simpler for now)
- **Option B**: Move to Integration service (overkill for single endpoint)
- **Recommendation**: Keep as-is, but mark clearly as INTEGRATION_PROXY in code

**Health & Monitoring**:
- `health_router` - Health checks for Core API itself → **KEEP** (required for k8s liveness/readiness)
- `db_optimization_router` - Database optimization commands (VACUUM, REINDEX) → **MOVE to separate admin tool** or keep with ADMIN_ONLY access

---

## Core API Endpoint Count (After Refactoring)

**Total Routers to Keep**: 18/26 = 69%
**Endpoints to Remove**: ~8 routers (invoices, orders, bundles, ai, payments, sso_auth, database_health, admin split)

**Remaining Routers** (18 total):
1. tenants
2. users
3. auth
4. rbac
5. products
6. licenses
7. vendors
8. departments
9. rooms
10. tariffs
11. patients
12. staff
13. attendance
14. shifts
15. integration
16. inventory_items (proxy)
17. health
18. admin (partial - only system metrics)

---

## Implementation Plan for Task 0.3.1

### Phase 1: Preparation (30 min)

1. **Create backup branch**:
   ```bash
   git checkout -b refactor/core-api-sprint-0-3
   ```

2. **Create new main.py structure**:
   - Keep current main.py as `main.py.monolith.bak`
   - Create new `main.py` with only core routers

3. **Update imports**: Remove product-specific imports
4. **Keep middleware stack**: All middleware stays (tenant isolation, rate limiting, etc.)
5. **Keep exception handlers**: All stay
6. **Keep startup/shutdown events**: Database router, Supabase init, Redis, webhooks all stay

### Phase 2: Create Ultra-Thin main.py (45 min)

**New main.py will include ONLY**:

```python
# Imports (core only)
from fastapi import FastAPI, Request, Depends
from app.core.config import settings
from app.core.middleware.rate_limit_headers import RateLimitHeadersMiddleware
from app.core.rate_limiter import limiter, rate_limit_exceeded_handler
from app.core.exceptions import (...)
from app.core.monitoring import PerformanceMonitoringMiddleware
from app.core.error_tracking import ErrorTrackingMiddleware
from app.middleware.database_router import DatabaseRouterMiddleware
from app.core.middleware.tenant_isolation import TenantIsolationMiddleware
from app.core.middleware.activity_logging import ActivityLoggingMiddleware

# Core domain imports ONLY
from app.domain.tenants.router import router as tenants_router
from app.domain.users.router import router as users_router
from app.domain.auth.router import router as auth_router
from app.domain.rbac.router import router as rbac_router
from app.domain.products.router import router as products_router
from app.domain.licenses.router import router as licenses_router
from app.domain.vendors.router import router as vendors_router
from app.domain.departments.router import router as departments_router
from app.domain.rooms.router import router as rooms_router
from app.domain.tariffs.router import router as tariffs_router
from app.domain.patients.router import router as patients_router
from app.domain.staff.router import router as staff_router
from app.domain.attendance.router import router as attendance_router
from app.domain.shifts.router import router as shifts_router
from app.domain.integration.router import router as integration_router
from app.domain.inventory_items.router import router as inventory_items_router
from app.core.health import router as health_router
from app.core.db_optimization_router import router as db_optimization_router
from app.routers.database_health import router as database_health_router  # KEEP for now

# Include routers
app.include_router(tenants_router, ...)
# ... (all core routers)

# OPTIONAL: Comment removed routers with explanation
# PRODUCT-SPECIFIC REMOVED (will be in separate services):
# - invoices_router → RIS Service
# - orders_router → Inventory Service
# - bundles_router → Product Management Service
# - ai_router → AI Service
# - payments_router → Billing Service
# - admin_router → Admin Dashboard Service (split)
# - sso_auth_router → Consolidated into auth_router
```

### Phase 3: Verification (30 min)

1. **Run API**: `docker-compose up api`
2. **Check startup logs**: Ensure all core routers load, no import errors
3. **Test health endpoint**: `GET /api/v1/monitoring/health` should work
4. **Test auth endpoint**: `POST /api/v1/auth/login` with test tenant credentials
5. **Verify database connection**: Should connect to core_db via CORE_DATABASE_URL
6. **Run basic CRUD**: Test one core endpoint (e.g., patients) to ensure tenant isolation works

### Phase 4: Documentation (15 min)

1. Update `docs/plans/PHASE_TASK_BREAKDOWN.md` - mark 0.3.1 as COMPLETED
2. Update `docs/plans/SPRINT_0_3_PROGRESS.md` - record completion
3. Create `docs/plans/temp/main.py.refactored` - save new structure
4. Document removed endpoints in `docs/plans/temp/removed_routers_inventory.md`

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Missing dependency in removed routers | Medium | High | Check imports of models/services used by removed routers before deletion |
| Database connection still pointing to hospital_erp | Low | High | Verify config: `settings.SQLALCHEMY_DATABASE_URI` must use `CORE_DATABASE_URL` |
| Tenant isolation broken after refactoring | Low | High | Run verification: Test cross-tenant access with different tenant_id JWTs |
| Unknown router dependencies (e.g., inventory_items_router uses product DB) | Medium | Medium | Comment out one by one and test, or trace imports manually |
| Admin router contains critical endpoints | Medium | High | Split admin router before removing: keep system health, move entity management |

---

## Next Steps After 0.3.1

After completing the ultra-thin refactoring:

**Task 0.3.2**: Implement `/auth/login` endpoint (if not already present)
- Check if `app.domain.auth.router` already has login endpoint
- If missing, implement JWT validation against Supabase
- Add tenant_id extraction from JWT

**Task 0.3.3**: Implement `/auth/validate` endpoint
- Token introspection endpoint
- Returns user info, tenant_id, roles, permissions

**Task 0.3.4-0.3.7**: Patient endpoints
- These likely already exist in `patients_router` - just need to ensure they use core_db and have proper tenant isolation

**Pattern**: Many core endpoints already exist in the monolith. The refactoring is primarily:
1. Removing product-specific code
2. Switching database connection from `hospital_erp` to `core_db`
3. Verifying tenant isolation
4. Ensuring all endpoints use proper JWT auth

---

## Decision Record

**ADR-2025-03-19-001**: Ultra-Thin Core API Design

**Context**: Sprint 0.3 requires refactoring monolith into Core API service.
**Decision**: Remove all product-specific routers, keep only core/shared endpoints.
**Consequences**:
- Positive: Clear separation of concerns, independent product services can evolve
- Negative: Requires product teams to build their own services, increased operational overhead
- Mitigation: Provide shared libraries for common patterns (auth, tenant isolation, RBAC)

**ADR-2025-03-19-002**: Router Classification Strategy

**Context**: Need clear criteria to determine "core" vs "product"
**Decision**:
- CORE: Anything in `core_db` schema (37 tables)
- PRODUCT: Anything in product-specific databases (RIS, Inventory, Lab, Pharmacy)
- INTEGRATION: Proxies to other services (keep in Core for convenience)
- INFRA: Admin tools, monitoring (separate service or keep with restricted access)
**Consequences**: Enables automated validation - any endpoint touching non-core tables must be moved.

---

## Questions for User

None currently - analysis is complete, ready to implement.

---

**Status**: Analysis complete. Ready to create new main.py.
