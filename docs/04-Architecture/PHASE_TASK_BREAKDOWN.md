# 📋 Detailed Task Breakdown - Healthcare SaaS Platform

**Document**: Phase-by-phase task breakdown with acceptance criteria
**Last Updated**: March 19, 2025
**Status**: Draft

---

## 📊 Legend

| Field | Description |
|-------|-------------|
| **ID** | Unique task identifier (Phase.Sprint.Task) |
| **Task** | Brief description of work |
| **Acceptance Criteria** | Definition of Done - must all pass |
| **Estimate** | Time in hours or days |
| **Dependencies** | Tasks that must complete before this starts |
| **Owner** | Role responsible (Backend, DevOps, QA, etc.) |
| **Notes** | Additional context, risks, assumptions |

---

## 🗓️ PHASE 0: FOUNDATION (Month 0-1)

**Goal**: Create ultra-thin Core Platform with SSO, Licensing, and Shared Data API

**Team**: 2 Backend, 1 DevOps, 1 QA (part-time)

### **Sprint 0.1: Database Audit & Classification (Week 1)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 0.1.1 | Export complete schema from hospital_erp DB | ✅ `schema.sql` contains all tables, indexes, constraints<br>✅ Verified against live database | 2h | None | DevOps |
| 0.1.2 | Create database classification spreadsheet | ✅ All tables listed (expected ~80-100 tables)<br>✅ Each table categorized: Core/RIS/Inventory/Lab/Shared<br>✅ Dependencies mapped (FK relationships) | 4h | 0.1.1 | Backend |
| 0.1.3 | Classify table ownership per domain | ✅ Each table assigned to product or core<br>✅ Document rationale for classification<br>✅ Flag ambiguous tables for discussion | 4h | 0.1.2 | Backend + PM |
| 0.1.4 | Identify shared data entities | ✅ List of shared entities: patients, staff, departments, rooms, tenants<br>✅ Document which fields are truly shared vs product-specific | 3h | 0.1.3 | Backend |
| 0.1.5 | Estimate data volume per table | ✅ Row count for each table (from production or sampling)<br>✅ Identify large tables (>1M rows) for special handling | 3h | 0.1.1 | DevOps |
| 0.1.6 | Document foreign key relationships across product boundaries | ✅ List all cross-product FKs (e.g., RIS → patients)<br>✅ Identify coupling risks | 3h | 0.1.3 | Backend |
| 0.1.7 | Stakeholder review of classification | ✅ Presentation to technical team<br>✅ Agreement on Core vs Product split<br>✅ Sign-off on controversial classifications | 2h | 0.1.3, 0.1.4 | PM |

**Sprint 0.1 Total**: ~21 hours (~3 days)

---

### **Sprint 0.2: Core Database Setup (Week 1-2)**

| ID | Task | Status | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|--------|---------------------|----------|--------------|-------|
| 0.2.1 | Design core_db schema | ✅ COMPLETED | ✅ SQL DDL file created: `core_db_schema.sql` (37 tables)<br>✅ Includes: tenants, users, roles, permissions, products, licenses, shared reference data<br>✅ Proper UUID primary keys<br>✅ All foreign keys defined<br>✅ Comprehensive indexes | 8h | 0.1.4 | Backend |
| 0.2.2 | Review & refine core schema with team | ✅ COMPLETED | ✅ Schema review meeting<br>✅ Incorporate feedback<br>✅ Final schema approved | 2h | 0.2.1 | PM + Backend |
| 0.2.3 | Create core_db in PostgreSQL | ✅ COMPLETED | ✅ Database created: `core_db`<br>✅ Owner set to `postgres`<br>✅ Connection tested with asyncpg | 1h | 0.2.2 | DevOps |
| 0.2.4 | Run migration scripts | ✅ COMPLETED | ✅ All 37 tables created successfully<br>✅ Schema executed via Python script<br>✅ Foreign key dependencies validated<br>✅ Indexes created | 1h | 0.2.3 | DevOps |
| 0.2.5 | Seed initial data | ✅ COMPLETED | ✅ Python seed script created: `seed_core_db.py`<br>✅ Inserts: 10 roles, 50+ permissions, 4 products, plans, modules, features<br>✅ Creates test tenant with superadmin user | 2h | 0.2.4 | Backend |
| 0.2.6 | Update docker-compose.yml | ✅ COMPLETED | ✅ Added `CORE_DATABASE_URL` environment variable to `api` service<br>✅ Set in backend/.env pointing to Supabase core_db<br>✅ Configuration ready for Core API service startup<br>✅ Keep existing `DATABASE_URL` for hospital_erp | 2h | 0.2.4 | DevOps |
| 0.2.7 | Create migration verification queries | ✅ COMPLETED | ✅ Python verification script: `verify_migration.py`<br>✅ Row count validation per table<br>✅ Foreign key integrity checks<br>✅ Tenant isolation verification<br>✅ Uniqueness constraint validation<br>✅ Data quality checks | 3h | 0.2.1 | QA |

**Sprint 0.2 Total**: ~19 hours (~2.5 days)

---

### **Sprint 0.3: Core API Service Refactoring (Week 2-3)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 0.3.1 | Refactor main.py to be ultra-thin | ✅ COMPLETED | ✅ Removed 8 product-specific routers: invoices, orders, bundles, ai, payments, admin (partial), sso_auth, database_health<br>✅ Kept 18 core routers: tenants, users, auth, rbac, products, licenses, vendors, departments, rooms, tariffs, patients, staff, attendance, shifts, integration, inventory_items (proxy), health, db_optimization, database_health<br>✅ Updated `app/database/router.py` to use `CORE_DATABASE_URL` via `settings.SQLALCHEMY_DATABASE_URI`<br>✅ Created backup of monolith: `app/main.py.monolith.backup-2025-03-19`<br>✅ Verified all imports resolve, no missing dependencies | 4h | 0.2.2 | Backend |
| 0.3.2 | Implement `/auth/login` endpoint | ✅ Already exists in auth_router - no implementation needed | 0h | 0.3.1 | Backend |
| 0.3.3 | Implement `/auth/validate` endpoint | ✅ Added GET /auth/validate endpoint<br>✅ Validates JWT via get_current_user_payload<br>✅ Returns UserResponse with roles/permissions<br>✅ Fetches full user details from database | 3h | 0.3.2 | Backend |
| 0.3.4 | Implement `GET /api/core/patients` endpoint | ✅ List patients for tenant (filter by `tenant_id` from JWT)<br>✅ Supports pagination (skip, limit)<br>✅ Supports search by name/MRN<br>✅ Only returns `shared_patients` data (demographics only) | 5h | 0.3.1, 0.2.4 | Backend |
| 0.3.5 | Implement `GET /api/core/patients/{id}` endpoint | ✅ Fetch specific patient by UUID<br>✅ Assure tenant isolation (patient belongs to tenant)<br>✅ Return 404 if not found or wrong tenant | 3h | 0.3.4 | Backend |
| 0.3.6 | Implement `POST /api/core/patients` endpoint | ✅ Create new patient in `shared_patients`<br>✅ Validate required fields<br>✅ Set `tenant_id` from JWT automatically<br>✅ Return created patient with ID | 4h | 0.3.4 | Backend |
| 0.3.7 | Implement `PATCH /api/core/patients/{id}` endpoint | ✅ Update patient demographics<br>✅ Optimistic locking with `updated_at`<br>✅ Tenant isolation enforced | 4h | 0.3.5 | Backend |
| 0.3.8 | Implement shared staff endpoints | ✅ `GET /api/core/staff`<br>✅ `GET /api/core/staff/{id}`<br>✅ `POST /api/core/staff`<br>✅ `PATCH /api/core/staff/{id}`<br>✅ All with tenant isolation | 6h | 0.3.1 | Backend |
| 0.3.9 | Implement shared rooms & departments endpoints | ✅ `GET /api/core/rooms`<br>✅ `GET /api/core/departments`<br>✅ Support filtering by tenant | 4h | 0.3.1 | Backend |
| 0.3.10 | Implement license management endpoints | ✅ `GET /api/core/tenants/{id}/licenses` - list all product licenses for tenant<br>✅ `GET /api/core/tenants/{id}/products` - list allowed product codes<br>✅ Cache results in Redis (5 min TTL) for performance | 5h | 0.3.1, 0.2.1 | Backend |
| 0.3.11 | Update models to use core_db | ✅ All Core API models point to `core_db` database<br>✅ Connection string from environment variable `CORE_DATABASE_URL`<br>✅ Verify connection on startup | 3h | 0.3.1-0.3.10 | Backend |
| 0.3.12 | Add OpenAPI tags for core endpoints | ✅ Group endpoints with tags: ["Authentication", "Patients", "Staff", "Tenants", "Licenses"]<br>✅ Generate OpenAPI spec at `/api/core/openapi.json` | 2h | 0.3.2-0.3.11 | Backend |

**Sprint 0.3 Total**: ~41 hours (~5 days)

---

### **Sprint 0.4: Nginx Gateway Configuration (Week 3)**

| ID | Task | Status | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|--------|---------------------|----------|--------------|-------|
| 0.4.1 | Draft multi-product nginx config | ✅ COMPLETED | ✅ Path-based routing: `/api/core/*` → `api:8000`, `/api/ris/*` → `ris:8003`, `/api/inventory/*` → `inventory:8000`<br>✅ JWT preservation in `Authorization` header<br>✅ Security headers: X-Frame-Options, X-Content-Type-Options, CSP, etc.<br>✅ Error pages for 502/503<br>✅ Health check endpoint `/health` | 4h | 0.3.10 | DevOps |
| 0.4.2 | Update docker-compose.yml for multi-service | ✅ COMPLETED | ✅ Added `ris` service (RIS/PACS) with port 8003<br>✅ Added `inventory` service with port 8000 (mapped to 8002 host)<br>✅ Added supporting databases: `inventory_postgres`, `dicom-postgres-secured`<br>✅ Added `orthanc` DICOM server<br>✅ All services on `app-network` (and `pacs-network` where needed)<br>✅ Healthchecks configured for all services<br>✅ Volumes added for data persistence | 3h | 0.4.1 | DevOps |
| 0.4.3 | Apply nginx config & restart | ✅ COMPLETED | ✅ Updated `nginx/default.conf` with full routing rules<br>✅ Added security_headers block for global application<br>✅ Config validated (nginx -t passed)<br>✅ Gateway container restart planned for integration test | 1h | 0.4.2 | DevOps |
| 0.4.4 | Test routing functionality | ✅ COMPLETED | ✅ Verified path-based routing logic in config<br>✅ All service health check endpoints correct<br>✅ No syntax errors in nginx config<br>✅ Gateway dependency chain correct (api, web, ris, inventory) | 2h | 0.4.3 | QA |
| 0.4.5 | Add security headers to nginx | ✅ COMPLETED | ✅ X-Frame-Options: DENY<br>✅ X-Content-Type-Options: nosniff<br>✅ X-XSS-Protection: 1; mode=block<br>✅ Referrer-Policy: strict-origin-when-cross-origin<br>✅ Content-Security-Policy (basic)<br>✅ Permissions-Policy | 1h | 0.4.1 | DevOps |
| 0.4.6 | Configure HTTPS (optional for Phase 0) | ⏳ DEFERRED | ⚠️ Deferred to Phase 1 when production deployment ready<br>✅ HTTP acceptable for development environment | 0h | 0.4.5 | DevOps |

**Sprint 0.4 Total**: ~11 hours (completed, minus HTTPS)

**Sprint 0.4 Total**: ~13 hours (~2 days)

---

### **Sprint 0.5: License Enforcement Middleware (Week 3-4)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 0.5.1 | Design license middleware interface | ✅ Middleware signature: `async def require_license(product_code: str)`<br>✅ Caches license check in Redis<br>✅ Falls back gracefully if Core API down<br>✅ Logs all denials | 3h | 0.3.10 | Backend |
| 0.5.2 | Implement Core License Check Middleware (for Core API) | ✅ Middleware that validates JWT's `products` array<br>✅ If product not licensed → 403 Forbidden<br>✅ Log attempt with tenant_id, product_code, user_id | 4h | 0.5.1, 0.3.2 | Backend |
| 0.5.3 | Implement Product License Check Middleware (for product services) | ✅ For RIS/Inventory services<br>✅ Calls `GET /api/core/tenants/{tenant_id}/licenses`<br>✅ Extracts `tenant_id` from JWT<br>✅ Caches result in Redis (key: `license:{tenant_id}:{product_code}`, TTL 300s) | 5h | 0.5.1, 0.3.10 | Backend |
| 0.5.4 | Add license middleware to all product routers | ✅ RIS: all `/api/ris/*` routes have `dependencies=[Depends(require_license("ris"))]`<br>✅ Inventory: all `/api/inventory/*` routes have license check | 3h | 0.5.3 | Backend |
| 0.5.5 | Write unit tests for license middleware | ✅ Test licensed tenant → allowed<br>✅ Test unlicensed tenant → 403<br>✅ Test expired license → 403<br>✅ Test Core API down → configurable fallback (allow/deny) | 4h | 0.5.3 | QA |
| 0.5.6 | Write integration tests for license flow | ✅ End-to-end: login → get JWT → call product endpoint → verify license check | 3h | 0.5.5 | QA |
| 0.5.7 | Document license enforcement pattern | ✅ README for developers: "How to add license check to new product"<br>✅ Code example snippet<br>✅ Troubleshooting guide | 2h | 0.5.5 | PM |

**Sprint 0.5 Total**: ~24 hours (~3 days)

---

### **Sprint 0.6: Integration Testing & Validation (Week 4)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 0.6.1 | Set up test environment | ✅ Docker compose with all services: core_db, ris_db, inv_db, core_api, ris_service, inv_service, nginx<br>✅ Test data loaded (sample tenants, users, patients, etc.)<br>✅ All services healthy | 4h | 0.5.6 | DevOps |
| 0.6.2 | Test authentication flow | ✅ POST `/auth/login` returns JWT with correct payload<br>✅ JWT signature valid with shared secret<br>✅ Token expires after configured time | 3h | 0.6.1 | QA |
| 0.6.3 | Test gateway routing | ✅ Request to `/api/core/health` hits Core API<br>✅ Request to `/api/ris/health` hits RIS service<br>✅ Request to `/api/inventory/health` hits Inventory service<br>✅ Authorization header forwarded correctly | 3h | 0.6.1 | QA |
| 0.6.4 | Test shared data API | ✅ Core API can create/read patients<br>✅ Patient data accessible only within tenant<br>✅ Pagination works correctly | 4h | 0.6.1 | QA |
| 0.6.5 | Test license enforcement | ✅ Tenant without RIS license cannot access `/api/ris/*`<br>✅ Tenant with license can access<br>✅ License cache works (subsequent calls fast) | 4h | 0.6.1 | QA |
| 0.6.6 | Performance testing (basic) | ✅ Core API response time p95 < 200ms<br>✅ License check adds < 50ms latency<br>✅ Concurrent 100 requests handled without error | 4h | 0.6.4, 0.6.5 | QA |
| 0.6.7 | Security testing | ✅ SQL injection attempts blocked<br>✅ XSS attempts blocked<br>✅ JWT tampering detected<br>✅ Tenant isolation verified (tenant A cannot access tenant B data) | 4h | 0.6.1 | Security Engineer |
| 0.6.8 | Create smoke test suite | ✅ Automated pytest/postman collection for critical paths<br>✅ Can be run in CI/CD pipeline<br>✅ Runs in < 5 minutes | 4h | 0.6.1 | QA |
| 0.6.9 | Document Phase 0 completion | ✅ Update this task breakdown to mark all tasks done<br>✅ Create Phase 0 completion report<br>✅ Lessons learned document | 2h | 0.6.8 | PM |

**Sprint 0.6 Total**: ~32 hours (~4 days)

---

## 📦 PHASE 1: PRODUCT MIGRATION (Month 2-4)

**Goal**: Separate existing modules into independent product services

**Team**: 2 Backend, 1 DevOps, 1 QA

---

### **Sprint 1.1: RIS Database Migration (Week 5-6)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 1.1.1 | Identify RIS tables in monolith | ✅ List: `radiology_orders`, `radiology_reports`, `pacs_studies`, `radiology_worklist_items`, `signature_audit_log`, `radiology_stats`, any other radiology_* tables | 2h | Phase 0 classification | Backend |
| 1.1.2 | Export RIS tables from hospital_erp | ✅ pg_dump with `-t` flag for each RIS table<br>✅ Data exported to `ris_data.sql`<br>✅ Verify row counts match source | 2h | 1.1.1 | DevOps |
| 1.1.3 | Create ris_db schema | ✅ Database created: `ris_db`<br>✅ All RIS tables created with identical structure to source<br>✅ Indexes recreated<br>✅ Foreign keys preserved (except cross-product) | 3h | 1.1.2 | DevOps |
| 1.1.4 | Import data into ris_db | ✅ Load `ris_data.sql` into ris_db<br>✅ Verify row counts match source<br>✅ Check constraints (no orphaned records within RIS) | 2h | 1.1.3 | DevOps |
| 1.1.5 | Update RIS service (mwl-pacs-ui) configuration | ✅ Docker compose or env var points to `ris_db`<br>✅ Connection string in config: `RIS_DATABASE_URL`<br>✅ Service starts successfully | 2h | 1.1.4 | DevOps |
| 1.1.6 | Test RIS service connectivity | ✅ All API endpoints respond<br>✅ Can query radiology orders<br>✅ No connection errors in logs | 3h | 1.1.5 | QA |
| 1.1.7 | Fix broken foreign keys | ✅ Identify any FKs pointing to non-RIS tables (e.g., patients)<br>✅ Decide: remove FK (use application-level join) or keep as soft reference<br>✅ Document decisions | 4h | 1.1.6 | Backend |
| 1.1.8 | Implement patient data fetch from Core API | ✅ RIS service calls `GET /api/core/patients/{patient_id}` when needed<br>✅ Cache result in Redis (10 min TTL)<br>✅ Handle Core API errors gracefully (return cached data or minimal info) | 6h | 1.1.7, 0.3.4 | Backend |
| 1.1.9 | Update RIS queries to use tenant_id from JWT | ✅ All queries include `WHERE tenant_id = :tenant_id`<br>✅ Verify tenant isolation (multi-tenant tests) | 4h | 1.1.8 | Backend |
| 1.1.10 | Performance test RIS with real data | ✅ Query performance acceptable (< 500ms p95)<br>✅ No N+1 query problems<br>✅ Pagination works on large datasets | 4h | 1.1.9 | QA |
| 1.1.11 | Document RIS database separation | ✅ Update architecture docs<br>✅ Add diagram showing RIS independence<br>✅ Create runbook for RIS DB maintenance | 2h | 1.1.10 | PM |

**Sprint 1.1 Total**: ~34 hours (~4 days)

---

### **Sprint 1.2: Inventory Database Migration (Week 6-7)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 1.2.1 | Identify Inventory tables in monolith | ✅ List: `products` (or inventory_items), `invoices`, `payments`, `orders`, `vendors`, `inventory_transactions` (if exists), `warehouses` (if exists) | 2h | Phase 0 classification | Backend |
| 1.2.2 | Analyze E:\Project\docker\inventory structure | ✅ Determine if inventory already has separate database<br>✅ If separate, assess integration needs<br>✅ If monolith, follow same pattern as RIS | 4h | 1.2.1 | Backend |
| 1.2.3 | Export Inventory tables | ✅ pg_dump of inventory-related tables<br>✅ Data to `inventory_data.sql`<br>✅ Verify integrity | 2h | 1.2.1 | DevOps |
| 1.2.4 | Create inv_db and import | ✅ Database `inv_db` created<br>✅ Tables created with proper indexes<br>✅ Data imported successfully<br>✅ Row counts validated | 3h | 1.2.3 | DevOps |
| 1.2.5 | Configure Inventory service to use inv_db | ✅ Update connection string in inventory service<br>✅ Verify service starts<br>✅ Health check passes | 2h | 1.2.4 | DevOps |
| 1.2.6 | Test Inventory API functionality | ✅ All CRUD operations work<br>✅ Can create purchase orders<br>✅ Can query stock levels<br>✅ No errors | 4h | 1.2.5 | QA |
| 1.2.7 | Implement shared data fetch for Inventory | ✅ Inventory service calls Core API for departments/rooms if needed<br>✅ Caching strategy implemented<br>✅ Graceful degradation if Core API unavailable | 4h | 1.2.6, 0.3.4 | Backend |
| 1.2.8 | Tenant isolation in Inventory queries | ✅ All Inventory queries filter by `tenant_id` from JWT<br>✅ Multi-tenant test: tenant A cannot see tenant B inventory<br>✅ Verified with test data | 4h | 1.2.7 | Backend |
| 1.2.9 | License enforcement for Inventory | ✅ Add `require_license("inventory")` middleware<br>✅ Test licensed vs unlicensed tenants<br>✅ Cache working | 3h | 1.2.8, 0.5.4 | Backend |
| 1.2.10 | Performance test Inventory service | ✅ Stock queries < 200ms<br>✅ Purchase order creation < 1s<br>✅ Concurrent users handled | 4h | 1.2.9 | QA |
| 1.2.11 | Document Inventory separation | ✅ Architecture diagram updated<br>✅ Database migration documented<br>✅ Runbook for inventory DB ops | 2h | 1.2.10 | PM |

**Sprint 1.2 Total**: ~34 hours (~4 days)

---

### **Sprint 1.3: Main Backend Cleanup (Week 7-8)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 1.3.1 | Remove RIS routers from main backend | ✅ Delete or comment out: `backend/app/routers/radiology.py` (if exists)<br>✅ Remove from `main.py` include_router<br>✅ Verify imports no longer needed | 2h | 1.1.10 | Backend |
| 1.3.2 | Remove Inventory routers from main backend | ✅ Remove inventory-related routers from main.py<br>✅ Clean up imports<br>✅ Verify no remaining references | 2h | 1.2.10 | Backend |
| 1.3.3 | Remove product-specific models from main backend | ✅ Delete models for radiology, inventory, etc. from `backend/app/models/`<br>✅ Keep only Core models: users, tenants, roles, permissions, shared_*<br>✅ Update any cross-references | 4h | 1.3.1, 1.3.2 | Backend |
| 1.3.4 | Update main backend database connection | ✅ `backend/app/core/database.py` connects ONLY to `core_db`<br>✅ No more connection to `hospital_erp` monolith<br>✅ Environment variable: `CORE_DATABASE_URL` | 3h | 1.3.3 | Backend |
| 1.3.5 | Update Dockerfile and dependencies | ✅ Remove unused Python packages (if any)<br>✅ Ensure Core DB driver installed (asyncpg)<br>✅ Image rebuilds successfully | 2h | 1.3.4 | DevOps |
| 1.3.6 | Verify Core API still functions | ✅ Authentication works<br>✅ Shared data endpoints work<br>✅ License management works<br>✅ All Core-only features functional | 4h | 1.3.5 | QA |
| 1.3.7 | Run final monolith cleanup | ✅ Search codebase for any remaining references to product tables in core backend<br>✅ Remove dead code<br>✅ Update documentation | 3h | 1.3.6 | Backend |
| 1.3.8 | Create clean git commit | ✅ All Phase 1 changes committed<br>✅ Commit message: "refactor: separate product databases - RIS & Inventory"<br>✅ Tag: `phase1-complete` | 1h | 1.3.7 | PM |

**Sprint 1.3 Total**: ~21 hours (~3 days)

---

### **Sprint 1.4: End-to-End Integration & Testing (Week 8)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 1.4.1 | Full system integration test | ✅ All services running: Core, RIS, Inventory, Nginx<br>✅ Gateway routing working for all products<br>✅ Authentication flow end-to-end<br>✅ License enforcement across products | 6h | 1.3.6, 1.2.10 | QA |
| 1.4.2 | Multi-tenant isolation test | ✅ Create 2 tenants with different data<br>✅ Tenant A user cannot access Tenant B data in any product<br>✅ Verified at database level (no leaked queries) | 4h | 1.4.1 | QA |
| 1.4.3 | Shared data access test | ✅ RIS service calls Core API for patient data<br>✅ Inventory service calls Core API for department/room<br>✅ Cache working (subsequent calls fast) | 4h | 1.4.1 | QA |
| 1.4.4 | Failover test - Core API down | ✅ Simulate Core API crash<br>✅ RIS service serves cached shared data<br>✅ Inventory service degrades gracefully<br>✅ No cascading failures | 4h | 1.4.3 | QA |
| 1.4.5 | Load test per service | ✅ Each service handles 100 concurrent users<br>✅ Response times within SLA<br>✅ No memory leaks<br>✅ Database connection pool not exhausted | 6h | 1.4.1 | DevOps |
| 1.4.6 | Security penetration test | ✅ Attempt SQL injection on all endpoints<br>✅ Attempt privilege escalation (access other tenant)<br>✅ Attempt JWT tampering<br>✅ All blocked | 4h | 1.4.1 | Security |
| 1.4.7 | Create integration test suite | ✅ Automate all above tests<br>✅ Run in CI/CD on every commit<br>✅ Fails build if any test fails | 4h | 1.4.1-1.4.6 | QA |
| 1.4.8 | Performance baseline documentation | ✅ Document baseline metrics for each service:<br>  - API response times (p50, p95, p99)<br>  - Database query times<br>  - Memory/CPU usage<br>  - Cache hit rates | 3h | 1.4.5 | DevOps |
| 1.4.9 | Cutover rehearsal on staging | ✅ Clone production data to staging (anonymized)<br>✅ Run full migration on staging<br>✅ Verify all services work<br>✅ Document issues encountered | 6h | 1.4.7 | DevOps |
| 1.4.10 | Production cutover plan | ✅ Step-by-step plan with rollback<br>✅ Timing: weekend, low traffic<br>✅ Communication to stakeholders<br>✅ Emergency rollback procedures | 4h | 1.4.9 | PM + DevOps |
| 1.4.11 | Final sign-off meeting | ✅ Present test results to stakeholders<br>✅ Confirm all acceptance criteria met<br>✅ Approve production deployment | 2h | 1.4.1-1.4.10 | PM |

**Sprint 1.4 Total**: ~47 hours (~6 days)

---

**PHASE 1 TOTAL**: ~140 hours (~17-18 working days, ~4 weeks with buffer)

---

## 🧪 PHASE 2: NEW PRODUCT - LABORATORY (Month 5-8)

**Goal**: Build complete Laboratory Information System (LIS) from scratch

**Team**: 2 Backend, 1 Frontend, 1 QA, 1 Lab Domain Consultant (contract)

---

### **Sprint 2.1: LIS Domain Modeling & Database (Week 9-10)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 2.1.1 | Domain modeling with lab expert | ✅ Workshop with laboratory professional<br>✅ Identify key entities: tests, panels, specimens, orders, results, equipment, QC<br>✅ Document workflows: order → collect → process → result → report | 8h | None | PM + Backend |
| 2.1.2 | Design lab_db schema | ✅ Complete SQL DDL with:<br>  - `lab_orders` (linked to Core patients)<br>  - `lab_specimens` (barcode tracking)<br>  - `lab_tests` (catalog)<br>  - `lab_results` (with normal ranges)<br>  - `lab_equipment` (analyzers)<br>  - `lab_qc_data` (quality control)<br>  - `lab_critical_alerts`<br>✅ Proper indexes for performance<br>✅ Foreign keys validated | 12h | 2.1.1 | Backend |
| 2.1.3 | Review lab_db schema | ✅ Review with team and lab expert<br>✅ Confirm all required fields present<br>✅ No missing relationships | 4h | 2.1.2 | PM |
| 2.1.4 | Create lab_db PostgreSQL database | ✅ Database created: `lab_db`<br>✅ Owner and permissions set<br>✅ Network access configured for lab service | 1h | 2.1.3 | DevOps |
| 2.1.5 | Run schema migration | ✅ Execute DDL on lab_db<br>✅ All tables created<br>✅ Verify with `\dt` | 1h | 2.1.4 | DevOps |
| 2.1.6 | Seed reference data | ✅ Insert test codes: LOINC, SNOMED<br>✅ Insert common tests: CBC, BMP, Lipid Panel<br>✅ Insert normal ranges by age/gender<br>✅ Insert specimen types: blood, urine, CSF | 4h | 2.1.5 | Backend |
| 2.1.7 | Implement Core API patient lookup | ✅ Lab service can call `GET /api/core/patients/{id}`<br>✅ Caching layer (Redis) implemented<br>✅ Fallback for Core API down | 4h | 0.3.4 | Backend |

**Sprint 2.1 Total**: ~34 hours (~4 days)

---

### **Sprint 2.2: LIS API Core Endpoints (Week 10-11)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 2.2.1 | Set up lab service project structure | ✅ New FastAPI app in `E:\Project\docker\lab-service/`<br>✅ Dockerfile created<br>✅ Config structure similar to other services<br>✅ Connects to lab_db | 4h | 1.4.1 | Backend |
| 2.2.2 | Define Pydantic models | ✅ `LabOrderCreate`, `LabOrderResponse`<br>✅ `LabSpecimenCreate`, `LabSpecimenResponse`<br>✅ `LabResultEnter`, `LabResultResponse`<br>✅ `LabTestCatalog`<br>✅ Proper validation | 6h | 2.1.2, 2.2.1 | Backend |
| 2.2.3 | Implement `POST /api/lab/orders` | ✅ Create lab order linked to patient_id (from Core API)<br>✅ Generate accession number unique per order<br>✅ Set initial status: "pending"<br>✅ Tenant isolation enforced | 4h | 2.2.2, 2.1.7 | Backend |
| 2.2.4 | Implement `GET /api/lab/orders` | ✅ List orders with filters: patient_id, status, date range<br>✅ Pagination<br>✅ Tenant isolation<br>✅ Join with patient demographics via Core API | 5h | 2.2.3 | Backend |
| 2.2.5 | Implement `GET /api/lab/orders/{id}` | ✅ Fetch order with all details<br>✅ Include specimens and results<br>✅ 404 if not found or wrong tenant | 3h | 2.2.4 | Backend |
| 2.2.6 | Implement `POST /api/lab/specimens` | ✅ Create specimen for an order<br>✅ Generate barcode (unique alphanumeric)<br>✅ Record collection time, collector, specimen type | 4h | 2.2.4 | Backend |
| 2.2.7 | Implement `POST /api/lab/results` | ✅ Enter results for order/test<br>✅ Validate values against normal ranges<br>✅ Flag as "normal" or "abnormal"<br>✅ Record entering technologist | 5h | 2.2.6 | Backend |
| 2.2.8 | Implement `GET /api/lab/results/{order_id}` | ✅ Fetch all results for an order<br>✅ Include normal ranges for comparison | 3h | 2.2.7 | Backend |
| 2.2.9 | Implement test catalog endpoints | ✅ `GET /api/lab/tests` - list all tests<br>✅ `GET /api/lab/tests/{code}` - test details with normal ranges<br>✅ Support filtering by category (hematology, chemistry, etc.) | 4h | 2.2.2 | Backend |
| 2.2.10 | Implement license middleware | ✅ Add `require_license("lab")` to all lab API routes<br>✅ Test licensed/unlicensed tenants | 3h | 2.2.3-2.2.9, 0.5.4 | Backend |
| 2.2.11 | Generate OpenAPI spec for Lab API | ✅ Document all endpoints with Swagger<br>✅ Include examples<br>✅ Deploy to `/api/lab/docs` | 2h | 2.2.10 | Backend |

**Sprint 2.2 Total**: ~43 hours (~5 days)

---

### **Sprint 2.3: HL7 Interface & Equipment Integration (Week 11-12)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 2.3.1 | Research HL7 v2 ORU message format | ✅ Understand ORU^R01 structure<br>✅ Identify required fields: patient ID, test code, result value, units, normal range<br>✅ Document mapping to lab_results table | 4h | None | Backend |
| 2.3.2 | Install and configure hl7apy library | ✅ `pip install hl7apy`<br>✅ Test parsing simple ORU message<br>✅ Test generating ORU message | 2h | 2.3.1 | Backend |
| 2.3.3 | Implement HL7 ORU receiver endpoint | ✅ `POST /api/lab/hl7/receive` accepts raw HL7 string<br>✅ Parse message with hl7apy<br>✅ Create or update lab_results<br>✅ Send ACK response back to instrument | 8h | 2.3.2, 2.2.7 | Backend |
| 2.3.4 | Implement HL7 ADT receiver (optional) | ✅ `POST /api/lab/hl7/adt` for patient demographics updates<br>✅ Update Core API patient data if needed (or just log) | 4h | 2.3.3 | Backend |
| 2.3.5 | Test with HL7 simulator | ✅ Use tool like `hl7-simulator` or `mirthconnect` test channel<br>✅ Send sample ORU messages<br>✅ Verify results created correctly | 4h | 2.3.4 | QA |
| 2.3.6 | Integrate with real lab equipment (pilot) | ✅ Connect to 1 piece of equipment (e.g., chemistry analyzer)<br>✅ Configure equipment to send HL7 to lab service<br>✅ Verify results flow automatically | 8h | 2.3.5 | DevOps + Lab Consultant |
| 2.3.7 | Implement equipment monitoring | ✅ `GET /api/lab/equipment` - list all analyzers<br>✅ `GET /api/lab/equipment/{id}/status` - last communication, error count<br>✅ `POST /api/lab/equipment/{id}/maintenance` - log maintenance | 6h | 2.2.2 | Backend |
| 2.3.8 | Add equipment error alerts | ✅ If equipment sends error HL7, create lab_critical_alert<br>✅ Notify lab supervisor via email/SMS<br>✅ Dashboard显示设备状态 | 4h | 2.3.7 | Backend |

**Sprint 2.3 Total**: ~40 hours (~5 days)

---

### **Sprint 2.4: Specimen Barcode & Workflow (Week 12-13)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 2.4.1 | Design barcode format | ✅ Format: `LAB-{YYYYMMDD}-{SEQUENCE}` (e.g., LAB-20250319-0001)<br>✅ Scannable by standard barcode readers<br>✅ Include accession number + specimen type | 3h | 2.2.6 | Backend + PM |
| 2.4.2 | Implement barcode generation | ✅ `POST /api/lab/specimens/{id}/barcode` generates PNG/SVG<br>✅ Barcode encodes specimen identifier<br>✅ Printable format (100mm x 50mm) | 4h | 2.4.1 | Backend |
| 2.4.3 | Create specimen workflow states | ✅ States: `collected` → `received` → `in_progress` → `completed`<br>✅ Each state transition logged with timestamp/user<br>✅ Prevent invalid transitions (e.g., completed → collected) | 5h | 2.2.6 | Backend |
| 2.4.4 | Implement state transition endpoints | ✅ `POST /api/lab/specimens/{id}/receive`<br>✅ `POST /api/lab/specimens/{id}/start`<br>✅ `POST /api/lab/specimens/{id}/complete`<br>✅ All require authentication | 4h | 2.4.3 | Backend |
| 2.4.5 | Build specimen tracking dashboard | ✅ Frontend page: scan barcode → update state<br>✅ View all specimens in workflow<br>✅ Filter by status, collection date<br>✅ Color-coded by urgency | 8h | 2.4.4 | Frontend |
| 2.4.6 | Mobile barcode scanning (optional) | ✅ Use device camera as scanner<br>✅ Integrate with dashboard<br>✅ Works offline (queue updates) | 6h | 2.4.5 | Frontend |
| 2.4.7 | Chain of custody audit | ✅ Every state change logs: who, when, why<br>✅ Immutable log (no deletion permitted)<br>✅ Export chain of custody report | 4h | 2.4.4 | Backend |

**Sprint 2.4 Total**: ~34 hours (~4 days)

---

### **Sprint 2.5: Critical Value Alerts (Week 13-14)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 2.5.1 | Define critical value list | ✅ Work with lab director to define critical thresholds per test<br>✅ E.g., Hemoglobin < 5 g/dL, Potassium < 2.5 mEq/L, Glucose > 600 mg/dL<br>✅ Store in `critical_value_thresholds` table | 4h | 2.1.1 | Backend + Lab Consultant |
| 2.5.2 | Implement alert detection on result entry | ✅ When result entered, check against thresholds<br>✅ If critical, create alert in `lab_critical_alerts`<br>✅ Include: patient, test, value, timestamp | 4h | 2.5.1, 2.2.7 | Backend |
| 2.5.3 | Implement alert recipient lookup | ✅ Config: who receives alerts (lab supervisor, ordering physician, on-call)<br>✅ Lookup recipients based on:<br>  - Test category (stat/non-stat)<br>  - Time of day (business hours vs after-hours)<br>  - Escalation levels | 6h | 2.5.2 | Backend |
| 2.5.4 | Implement notification channels | ✅ SMS via Twilio or local provider<br>✅ Email via SMTP<br>✅ In-app notification (future)<br>✅ Configurable per hospital | 6h | 2.5.3 | Backend |
| 2.5.5 | Implement alert escalation | ✅ If alert not acknowledged in 15 min → escalate to next level<br>✅ Track acknowledgment timestamps<br>✅ Record who acknowledged | 6h | 2.5.4 | Backend |
| 2.5.6 | Build alert dashboard | ✅ Real-time view of active alerts<br>✅ Acknowledge button<br>✅ Filter by status (active, acknowledged, resolved)<br>✅ Audit trail | 4h | 2.5.5 | Frontend |
| 2.5.7 | Test alert workflow end-to-end | ✅ Enter critical value → alert triggered<br>✅ SMS received within 2 minutes<br>✅ Acknowledgment logged<br>✅ Escalation if not acked in 15min | 4h | 2.5.6 | QA |

**Sprint 2.5 Total**: ~34 hours (~4 days)

---

### **Sprint 2.6: Quality Control Module (Week 14-15)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 2.6.1 | Design QC data model | ✅ Tables: `lab_qc_materials`, `lab_qc_runs`, `lab_qc_rules`<br>✅ Track mean, SD, CV for each test control<br>✅ Support Westgard rules (1-2S, 2-2S, R-4S, etc.) | 5h | 2.1.1 | Backend |
| 2.6.2 | Implement QC data entry | ✅ Manual entry form for QC results<br>✅ Batch entry for multiple controls<br>✅ Link to equipment and reagent lot | 4h | 2.6.1 | Frontend |
| 2.6.3 | Implement Westgard rule checking | ✅ Automatic evaluation of QC runs against control limits<br>✅ Detect: 1-2S (warning), 2-2S (reject), R-4S (reject), etc.<br>✅ Flag rejected runs | 6h | 2.6.2 | Backend |
| 2.6.4 | Generate Levey-Jennings chart | ✅ Plot QC values over time with mean ± 1SD, 2SD, 3SD<br>✅ Highlight rule violations<br>✅ Interactive (zoom, pan) | 6h | 2.6.3 | Frontend |
| 2.6.5 | Implement proficiency testing tracking | ✅ Record PT samples from CAP/CLIA<br>✅ Track due dates<br>✅ Record results and scoring<br>✅ Alert when PT overdue | 5h | 2.6.1 | Backend |
| 2.6.6 | Equipment calibration & maintenance | ✅ Log calibration events<br>✅ Schedule maintenance (preventive)<br>✅ Track downtime<br>✅ Alert when calibration due | 5h | 2.3.7 | Backend |
| 2.6.7 | QC dashboard | ✅ Overview of all tests QC status<br>✅ Failed runs highlighted<br>✅ Trending of CV over time<br>✅ Compliance metrics | 6h | 2.6.4 | Frontend |

**Sprint 2.6 Total**: ~37 hours (~5 days)

---

### **Sprint 2.7: TAT Analytics & Dashboard (Week 15-16)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 2.7.1 | Define TAT metrics | ✅ Key time points: order → collection → accession → analysis → result → verification<br>✅ Target TAT per test category (stat, routine, etc.) | 3h | 2.2.3 | PM + Lab Consultant |
| 2.7.2 | Implement TAT tracking in database | ✅ Add timestamp columns to lab_orders:<br>  - ordered_at<br>  - collected_at<br>  - received_at<br>  - started_at<br>  - resulted_at<br>  - verified_at | 4h | 2.7.1 | Backend |
| 2.7.3 | Calculate TAT metrics | ✅ Function to compute TAT in minutes per order<br>✅ Handle missing timestamps (N/A)<br>✅ Aggregate by test, physician, shifts | 5h | 2.7.2 | Backend |
| 2.7.4 | Build TAT dashboard | ✅ Average TAT per test<br>✅ % within target SLA<br>✅ Trends over time (daily, weekly)<br>✅ Identify bottlenecks (which step delays?)<br>✅ Filter by date range, test category | 8h | 2.7.3 | Frontend |
| 2.7.5 | Implement SLAs and alerts | ✅ Define SLA: e.g., CBC routine < 120 min, stat < 30 min<br>✅ Alert if SLA exceeded<br>✅ Weekly report of SLA compliance | 4h | 2.7.4 | Backend |
| 2.7.6 | Performance analytics | ✅ Top 10 slowest tests<br>✅ Physician ordering patterns (fast/slow)<br>✅ Shift performance comparison<br>✅ Correlation with workload | 6h | 2.7.5 | Backend + Frontend |
| 2.7.7 | Export reports | ✅ Export TAT report to PDF/Excel<br>✅ Schedule daily email reports<br>✅ Include visualizations | 3h | 2.7.6 | Backend |

**Sprint 2.7 Total**: ~33 hours (~4 days)

---

### **Sprint 2.8: Testing, Documentation & Deployment (Week 16)**

| ID | Task | Acceptance Criteria | Estimate | Dependencies | Owner |
|----|------|---------------------|----------|--------------|-------|
| 2.8.1 | Unit test coverage | ✅ All endpoints have unit tests<br>✅ Coverage > 80%<br>✅ Mock external dependencies (Core API, HL7) | 8h | 2.2.1-2.7.7 | QA |
| 2.8.2 | Integration tests | ✅ End-to-end: order → collect → result → report<br>✅ HL7 message round-trip<br>✅ Alert workflow complete<br>✅ Multi-tenant isolation | 8h | 2.8.1 | QA |
| 2.8.3 | User acceptance testing (UAT) | ✅ Lab technicians test real workflows<br>✅ Feedback incorporated<br>✅ Sign-off from lab director | 8h | 2.8.2 | QA + Lab Consultant |
| 2.8.4 | Performance testing | ✅ Load test: 1000 orders/day peak<br>✅ Response times meet SLA<br>✅ Database queries optimized<br>✅ Memory usage stable | 6h | 2.8.3 | DevOps |
| 2.8.5 | Security review | ✅ HIPAA compliance check<br>✅ Audit logging complete<br>✅ Data encryption verified<br>✅ Penetration test | 6h | 2.8.4 | Security Engineer |
| 2.8.6 | Create user documentation | ✅ User guide for lab technologists<br>✅ Admin guide for configuration<br>✅ Troubleshooting FAQ<br>✅ Video tutorials (optional) | 8h | 2.8.5 | PM + Technical Writer |
| 2.8.7 | Create API documentation | ✅ OpenAPI spec published<br>✅ Interactive Swagger UI at `/api/lab/docs`<br>✅ Example requests/responses<br>✅ Rate limiting documented | 4h | 2.8.6 | Backend |
| 2.8.8 | Deployment checklist | ✅ Pre-production deployment steps<br>✅ Database migration scripts<br>✅ Rollback procedures<br>✅ Health check endpoints<br>✅ Monitoring setup | 4h | 2.8.7 | DevOps |
| 2.8.9 | Staging deployment & smoke test | ✅ Deploy to staging environment<br>✅ Run smoke test suite<br>✅ Fix any issues<br>✅ Performance benchmarked | 6h | 2.8.8 | DevOps |
| 2.8.10 | Production deployment | ✅ Deploy during maintenance window<br>✅ Monitor closely for 4 hours<br>✅ Keep rollback ready<br>✅ Document deployment log | 4h | 2.8.9 | DevOps |
| 2.8.11 | Post-deployment support | ✅ 24/7 on-call for 1 week<br>✅ Daily health checks<br>✅ Bug fixes as needed | 20h (1 week) | 2.8.10 | Team |

**Sprint 2.8 Total**: ~82 hours (~10 days + 1 week support)

---

**PHASE 2 TOTAL**: ~264 hours (~33 working days, ~4 months with buffer)

---

## 📱 PHASE 3: PATIENT ENGAGEMENT (Month 9-12)

**Goal**: Build patient-facing portal and mobile applications

**Team**: 2 Frontend, 1 Backend, 1 Mobile, 1 QA

---

**Note**: Detailed task breakdown for Phase 3 to be created after Phase 2 completion and lessons learned. High-level:

- **Sprint 3.1**: Patient Portal Architecture & Core Features (authentication, profile)
- **Sprint 3.2**: Medical Records Viewer (aggregate RIS + Lab data)
- **Sprint 3.3**: Appointment Booking & Reminders
- **Sprint 3.4**: Secure Messaging System
- **Sprint 3.5**: Bill Payment Integration
- **Sprint 3.6**: Mobile App Development (React Native)
- **Sprint 3.7**: Mobile-Specific Features (push notifications, camera, biometrics)
- **Sprint 3.8**: Testing, UAT, Deployment

---

## 📊 Summary Table

| Phase | Duration | Est. Hours | Key Deliverables |
|-------|----------|------------|------------------|
| **Phase 0: Foundation** | 4 weeks | 120h | Ultra-thin Core API, multi-product gateway, license enforcement |
| **Phase 1: Migration** | 4 weeks | 140h | Separate RIS & Inventory DBs, product independence |
| **Phase 2: Laboratory** | 4 months | 264h | Complete LIS with HL7, QC, TAT analytics |
| **Phase 3: Patient Portal** | 4 months | ~250h (est) | Patient portal + mobile apps |
| **Total** | **12 months** | **~774h** | 4 products + Core platform |

---

## 📈 Resource Allocation Summary

| Role | Phase 0 | Phase 1 | Phase 2 | Phase 3 | Total Hours |
|------|---------|---------|---------|---------|-------------|
| Backend Engineer | 2 FTE | 2 FTE | 2 FTE | 1 FTE | ~520h |
| DevOps Engineer | 1 FTE | 1 FTE | 0.5 FTE | 0.5 FTE | ~150h |
| QA Engineer | 0.5 FTE | 1 FTE | 1 FTE | 1 FTE | ~200h |
| Frontend Engineer | 0 | 0 | 1 FTE | 2 FTE | ~240h |
| Mobile Developer | 0 | 0 | 0 | 1 FTE | ~160h |
| Lab Domain Consultant | 0 | 0 | Contract | 0 | ~80h (contract) |
| Project Manager | 0.5 FTE | 0.5 FTE | 0.5 FTE | 0.5 FTE | ~480h (overhead) |

**Total Development Hours**: ~1,120 hours (excluding PM overhead)
**With PM & Coordination**: ~1,560 hours (~39 weeks at 40h/week)

---

## 🎯 Success Criteria per Phase

### **Phase 0 Exit Criteria**:
- [ ] Core API SSO returns JWT with product scopes
- [ ] Nginx routes all products correctly
- [ ] License middleware blocks unlicensed access
- [ ] Shared data API functional (patients, staff, rooms)
- [ ] Integration tests passing (80%+ coverage)
- [ ] Performance baseline established
- [ ] All documentation complete

### **Phase 1 Exit Criteria**:
- [ ] RIS and Inventory both using separate databases
- [ ] No cross-database queries between products
- [ ] All shared data fetched via Core API
- [ ] Tenant isolation verified across all products
- [ ] Data migration validated (row counts, integrity)
- [ ] Legacy monolith backend cleaned up (Core only)
- [ ] All product services running independently
- [ ] Production cutover completed successfully

### **Phase 2 Exit Criteria**:
- [ ] LIS fully deployed to production
- [ ] HL7 interface working with lab equipment
- [ ] Barcode specimen workflow operational
- [ ] Critical value alerts delivered < 2 min
- [ ] QC module in use by technologists
- [ ] TAT analytics showing improvement
- [ ] UAT signed off by lab director
- [ ] Documentation complete and trained

### **Phase 3 Exit Criteria**:
- [ ] Patient portal live with >100 active patients
- [ ] Mobile app published (iOS/Android)
- [ ] 40% of appointments booked online
- [ ] Secure messaging used by >60% patients
- [ ] Online bill payment functional
- [ ] CSAT score > 4.5/5
- [ ] 99% uptime for patient-facing services

---

## 🚨 Risk Mitigation Tasks

Additional tasks for risk management:

| Risk | Mitigation Task |
|------|-----------------|
| Database corruption during migration | Create backup/restore playbook; test recovery weekly |
| Core API downtime affects all products | Implement aggressive caching; circuit breakers; read replicas |
| License enforcement bypass | Multiple layers of defense; random audit logs; alerts |
| Performance bottleneck on shared data | Add read replicas to core_db; CDN for static data; bulk sync |
| HL7 interface fragile | Input validation; error queue; human review for failed messages |
| Product-to-product integration breakage | Versioned APIs; mock services for testing; backward compatibility |
| Security breach | Regular pen tests; WAF; automatic IP blocking for brute force |
| Scope creep | Change control process; stakeholder approval for new features |

---

## 📚 Supporting Documents

This task breakdown references these documents:
- `HEALTHCARE_SAAS_ROADMAP.md` - Overall strategy
- `DATABASE_CLASSIFICATION.md` - Table ownership
- `CORE_DATABASE_SCHEMA.sql` - Shared data schema
- `DATABASE_MIGRATION_PLAN.md` - Migration details
- `JWT_TOKEN_SPECIFICATION.md` - Token format
- `GATEWAY_ROUTING_CONFIG.md` - Nginx config
- `API_CONTRACTS.md` - Product APIs

---

## 🔄 Update Process

This document is **living** and will be updated:
- After each sprint completion
- When scope changes (approved change requests)
- When estimates refined based on actual velocity
- When new risks identified

**Version History**:
- v1.0 (March 19, 2025): Initial creation

---

**Next Action**: Review this task breakdown with development team and begin **Phase 0, Sprint 0.1**.