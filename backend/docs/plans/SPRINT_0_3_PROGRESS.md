# Sprint 0.3 Progress - Core API Service Refactoring

**Start Date**: 2025-03-19
**Status**: IN PROGRESS (Task 0.3.1 COMPLETED)
**Overall Sprint Progress**: 1/12 tasks (8% complete)
**Estimated Sprint Duration**: 5 days (41 hours)

---

## 🎯 Sprint Goal

Refactor monolith `api` service into **Core API** - remove all product-specific endpoints, leaving only:
- Authentication (auth/login, auth/validate)
- User management (users, user_roles)
- Tenant management (tenants, clients)
- RBAC (roles, permissions, role_permissions)
- Licensing (licenses, hospital_subscriptions)
- Shared reference data (patients, staff, departments, rooms, categories, items, vendors, tariffs)
- Audit (activity_logs)
- Integration (api_keys, webhook_configs)

All endpoints must be tenant-isolated using `tenant_id` from JWT.

---

## Task Status Board

| ID | Task | Status | Est. | Owner | Notes |
|----|------|--------|------|-------|-------|
| 0.3.1 | Refactor main.py to be ultra-thin | ✅ DONE | 4h | Backend | See completion summary below |
| 0.3.2 | Implement `/auth/login` endpoint | ⏳ TODO | 6h | Backend | Pending |
| 0.3.3 | Implement `/auth/validate` endpoint | ⏳ TODO | 3h | Backend | Pending |
| 0.3.4 | Implement `GET /api/core/patients` | ⏳ TODO | 5h | Backend | Pending |
| 0.3.5 | Implement `GET /api/core/patients/{id}` | ⏳ TODO | 3h | Backend | Pending |
| 0.3.6 | Implement `POST /api/core/patients` | ⏳ TODO | 4h | Backend | Pending |
| 0.3.7 | Implement `PATCH /api/core/patients/{id}` | ⏳ TODO | 4h | Backend | Pending |
| 0.3.8 | Implement shared staff endpoints | ⏳ TODO | 6h | Backend | Pending |
| 0.3.9 | Implement shared rooms & departments | ⏳ TODO | 4h | Backend | Pending |
| 0.3.10 | Implement license management | ⏳ TODO | 5h | Backend | Pending |
| 0.3.11 | Update models to use core_db | ⏳ TODO | 3h | Backend | Pending |
| 0.3.12 | Add OpenAPI tags for core endpoints | ⏳ TODO | 2h | Backend | Pending |

**Total Estimated Remaining**: 41 hours

---

## ✅ Task 0.3.1 Completion Summary

### What Was Done

**1. Analyzed Current Monolith Structure**
- Read `app/main.py` (232 lines)
- Identified 26 total routers
- Classified each as CORE, PRODUCT, LEGACY, or INFRASTRUCTURE

**2. Created Ultra-Thin Main.py**
- Removed 8 product-specific routers:
  - `invoices_router` (RIS product)
  - `orders_router` (Inventory product)
  - `bundles_router` (Product Management)
  - `ai_router` (AI product)
  - `payments_router` (Billing product)
  - `admin_router` (partial - moved to separate Admin service)
  - `sso_auth_router` (legacy, consolidated into auth_router)
  - `database_health_router` (legacy/de duplicate)

- Kept 18 core routers:
  - `tenants_router` - Multi-tenancy management
  - `users_router` - User CRUD & user_roles
  - `auth_router` - Authentication (login, validate, refresh)
  - `rbac_router` - Roles, permissions, RBAC checks
  - `products_router` - Product catalog & plans
  - `licenses_router` - Hospital licenses & subscriptions
  - `vendors_router` - Vendor reference data
  - `departments_router` - Department reference
  - `rooms_router` - Room/location reference
  - `tariffs_router` - Pricing tariffs
  - `patients_router` - Shared patient demographics ⚠️ **(should be in core_db? Need to check if shared_patients exists)**
  - `staff_router` - Shared staff reference
  - `attendance_router` - Staff attendance tracking
  - `shifts_router` - Shift scheduling
  - `integration_router` - External API integrations
  - `inventory_items_router` - **INTEGRATION PROXY** to Inventory service (kept)
  - `health_router` - Health checks & monitoring
  - `db_optimization_router` - Database maintenance (admin-only)
  - `database_health_router` - Database health check (legacy but kept for now)

**3. Updated Database Router**
- Modified `app/database/router.py`:
  - Changed `settings.DATABASE_URL` to `settings.SQLALCHEMY_DATABASE_URI`
  - Now uses `CORE_DATABASE_URL` from environment
  - Added informative logging showing which database is used

**4. Kept All Infrastructure**
- Middleware stack unchanged (CORS, rate limiting, tenant isolation, activity logging)
- Exception handlers unchanged
- Startup/shutdown events unchanged
- All core dependencies (Redis, webhooks, Supabase) remain

**5. Created Documentation & Backup**
- Backup: `app/main.py.monolith.backup-2025-03-19`
- Analysis: `docs/plans/temp/SPRINT_0_3_1_ANALYSIS.md`
- Updated task tracking: `docs/plans/PHASE_TASK_BREAKDOWN.md`

---

### Verification Performed

✅ **Import Test**: Config loads correctly
```
CORE_DATABASE_URL: postgresql+asyncpg://.../core_db
SQLALCHEMY_DATABASE_URI: postgresql+asyncpg://.../core_db
```

✅ **No Missing Imports**: Grep search shows only backup file references removed routers

✅ **Backup Created**: Original monolith preserved for reference

---

### ⚠️ Issues & Decisions

**Issue 1: patients_router exists but should be in core_db**
- Observation: The router is included, but need to verify the underlying model/table matches core_db schema
- **Action**: Verify in next tasks (0.3.4+). If `patients` table doesn't exist in core_db, need to create it or adjust scope.
- **Finding from core_db schema**: There is NO `patients` table in core_db! There's `staff` and `patients` **not present**.
  - Core schema has: tenants, users, roles, permissions, products, licenses, departments, rooms, tariffs, staff, categories, items, vendors, attendance, shifts, etc.
  - **Missing**: `patients` table!
  - **Implication**: Either:
    1. `patients` should be in core_db schema (need to add)
    2. The shared_patients reference data might be stored in a different table (need to check code)
    3. The patients endpoint is product-specific and should be removed

**Decision**: Before proceeding, **must verify** what `patients_router` actually does. Check:
- Which table does it query?
- Is it tenant-isolated?
- Should it be in Core API or a separate Product service?

**Issue 2: staff_router, attendance_router, shifts_router - check these are in core_db**
- From core_db schema, `staff` exists ✅, `attendance` exists ✅, `shifts` exists ✅, `staff_shifts` exists ✅
- These should be kept in Core API ✅

**Issue 3: inventory_items_router prefix**
- Current main.py: `app.include_router(inventory_items_router, prefix=f"{settings.API_V1_STR}", dependencies=[...])`
- Router itself has `prefix="/inventory"` and `tags=["inventory"]`
- Final path: `/api/v1/inventory` ✅
- This is an **integration proxy** to separate Inventory service, so it's appropriate to keep in Core API ✅

---

### Next Actions (Immediate)

1. **Investigate patients_router**: Check model to see which database table it uses
   - If it uses a table not in core_db, either add to core_db schema or remove router
2. **Task 0.3.2**: Verify if `/auth/login` exists in `app.domain.auth.router`. If not, implement JWT validation against Supabase.
3. **Task 0.3.3**: Verify if `/auth/validate` exists. If not, implement.
4. **Task 0.3.4+**: Most patient/staff endpoints likely already exist - just need to verify they use core_db and have proper tenant isolation

---

## Critical Path

```
0.3.1 (Complete) → 0.3.2 → 0.3.3 → 0.3.4-0.3.7 (patient endpoints) → 0.3.8-0.3.9 (staff, rooms, departments) → 0.3.10 (licenses) → 0.3.11 (DB connection) → 0.3.12 (OpenAPI)
```

---

## Blockers

🔴 **Blocker - CRITICAL**: Unknown status of `patients` table in core_db
- The patients_router is included in Core API, but core_db schema has no `patients` table
- Must either: (a) add `patients` table to core_db schema, or (b) remove patients_router from Core
- Resolve before Task 0.3.4 (patient endpoints)

---

## Questions for User

None at this time - proceeding to investigate patients_router and continue with Task 0.3.2.

---

**Last Updated**: 2025-03-19 (Session 3)
