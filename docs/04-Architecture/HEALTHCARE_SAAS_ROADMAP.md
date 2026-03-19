# 🗺️ Healthcare SaaS Multi-Product Platform Roadmap

**Document Version**: 1.0
**Last Updated**: March 19, 2025
**Status**: Active - Implementation Planning Phase
**Author**: Claude Code PM Agent

---

## 📋 Executive Summary

Project ini adalah **Healthcare SaaS Platform** yang mengelola beberapa produk terpisah (RIS/PACS, Inventory, Lab, dll) dalam satu platform terintegrasi. Setiap product memiliki database sendiri dan berjalan independen, sementara **Core ERP** berfungsi sebagai:

1. **SSO & Authentication Gateway** - Single sign-on untuk semua product
2. **License Management** - Track subscription setiap tenant
3. **Shared Data Service** - Pasien, ruangan, pegawai via API only
4. **User Catalog** - Global user management
5. **API Gateway** - Route request ke product yang tepat

**Architecture Principle**:
- ✅ **Separation of Concerns**: Each product = separate DB + separate service
- ✅ **API-Only Integration**: No direct DB cross-access between products
- ✅ **Ultra-Thin Core**: Core only handles auth, licensing, shared data
- ✅ **Audit Trail**: Per-product + centralized authentication logs
- ✅ **Independent Scaling**: Each product can scale without affecting others

---

## 🎯 Target Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    CLIENT (Rumah Sakit)                     │
│                    [hospital-login.com]                     │
└──────────────────────────┬───────────────────────────────────┘
                           │ HTTPS
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                  NGINX GATEWAY (healthcare-erp/nginx)      │
│                                                              │
│  Routing Rules:                                             │
│  • /api/core/*        → Main ERP Backend (core)           │
│  • /api/ris/*         → RIS/PACS Service (mwl-pacs-ui)    │
│  • /api/inventory/*   → Inventory Service (inventory)     │
│  • /api/lab/*         → Lab Service (future)              │
│  • /auth/*, /docs/*   → Main ERP                          │
└──────────────────────────┼───────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌───────────────┐ ┌──────────────┐ ┌──────────────┐
│  MAIN ERP     │ │   RIS/PACS   │ │  INVENTORY   │
│  (Core)       │ │   Service    │ │   Service    │
├───────────────┤ ├──────────────┤ ├──────────────┤
│ DB: core_db   │ │ DB: ris_db   │ │ DB: inv_db   │
│               │ │              │ │              │
│ • SSO Auth    │ │ • Radiology  │ │ • Inventory  │
│ • Tenant Mgmt │ │ • PACS       │ │ • Purchase   │
│ • User Catalog│ │ • Worklist   │ │ • Vendors    │
│ • License Mgmt│ │ • Reports    │ │ • Stock      │
│ • Shared Data │ │ • DICOM      │ │ • Scanning    │
│   API:       │ │              │ │              │
│   - Patients │ │ Uses Core    │ │ Uses Core    │
│   - Staff     │ │   APIs for   │ │   APIs for   │
│   - Rooms     │ │   shared data│ │   shared data│
│   - Departments│ │              │ │              │
│               │ │ Own business │ │ Own business │
│ License Check │ │ logic        │ │ logic        │
│ for all products│              │ │              │
└───────────────┘ └──────────────┘ └──────────────┘
```

---

## 📊 Current State Analysis

### **Existing Components**

| Component | Location | Status | Notes |
|-----------|----------|--------|-------|
| **Main ERP Core** | `E:\Project\docker\healthcare-erp` | ✅ Exists | Monolithic, needs refactoring |
| **Backend API** | `healthcare-erp/backend/` | ✅ FastAPI | 22 domain modules, single DB |
| **Frontend** | `healthcare-erp/frontend/` | ✅ Vue.js | Needs product-specific routing |
| **Nginx Gateway** | `healthcare-erp/nginx/` | ✅ Basic | Needs multi-product routing |
| **Database** | PostgreSQL `hospital_erp` | ✅ Exists | Single DB → needs splitting |
| **Auth** | Supabase + JWT | ✅ Working | Needs product scopes |
| **RBAC** | `backend/app/domain/rbac/` | ✅ Complete | Granular permissions |
| **RIS/PACS** | `E:\Project\docker\mwl-pacs-ui` | ✅ Separate | Needs Core integration |
| **Inventory** | `E:\Project\docker\inventory` | ⚠️ Unknown | Verify structure |
| **Laboratory** | Not exist | ❌ | To be built Phase 2 |

### **Critical Issues to Fix**

1. **Database Monolith**: All data in one DB → need product-specific DBs
2. **Missing Shared Data API**: Patients/staff accessed directly by products
3. **No License Enforcement**: Tenant can access any product without check
4. **Gateway Routing**: Nginx routes all `/api/*` to single backend
5. **Product Dependencies**: Products depend on each other's data indirectly

---

## 🗓️ 12-Month Implementation Roadmap

### **PHASE 0: FOUNDATION (Month 0-1) - Ultra-Thin Core**

**Objective**: Refactor Main ERP into ultra-thin Core Platform

**Key Deliverables**:
- ✅ `core_db` - Shared data service database
- ✅ Core API Service (FastAPI) - SSO, license, shared data endpoints
- ✅ Nginx gateway with multi-product routing
- ✅ License enforcement middleware
- ✅ Database migration scripts (split monolith)

**Success Criteria**:
- ✅ Login via Core API returns JWT with product scopes
- ✅ Gateway routes `/api/ris/*` → RIS service, `/api/core/*` → Core
- ✅ Products can fetch shared data via Core API
- ✅ License check blocks unlicensed product access

**Estimated Effort**: 4 weeks (2-3 developers)

---

### **PHASE 1: PRODUCT MIGRATION (Month 2-4) - Separate Existing Products**

**Objective**: Migrate existing modules into independent product services

**Key Deliverables**:
- ✅ `ris_db` - Separate RIS/PACS database with all radiology tables
- ✅ `inv_db` - Separate Inventory database
- ✅ RIS API Service (standalone) with DICOM integration
- ✅ Inventory API Service (standalone) with barcode support
- ✅ Data migration from monolith to product DBs
- ✅ Product-to-Core API integration (shared data fetch)

**Success Criteria**:
- ✅ RIS & Inventory operate completely independently
- ✅ No direct DB access between products
- ✅ All shared data fetched via Core API
- ✅ Tenant isolation enforced per product
- ✅ Performance: Each service handles own load

**Estimated Effort**: 12 weeks (2-3 developers)

---

### **PHASE 2: NEW PRODUCT DEVELOPMENT (Month 5-8) - Laboratory Information System**

**Objective**: Build LIS as 3rd SaaS product from scratch

**Key Deliverables**:
- ✅ `lab_db` - Laboratory database with complete LIS domain
- ✅ Laboratory API Service with HL7 v2 interface
- ✅ Specimen barcode tracking workflow
- ✅ Critical value alert system with escalation
- ✅ Quality control module (Levey-Jennings, Westgard)
- ✅ Turnaround time analytics dashboard
- ✅ Equipment maintenance tracking

**Success Criteria**:
- ✅ Process 100+ specimens daily without manual intervention
- ✅ Critical alerts delivered < 2 minutes
- ✅ 95% test results auto-validated
- ✅ Equipment uptime > 98%
- ✅ TAT within target for 90% of tests

**Estimated Effort**: 16 weeks (2-3 developers + lab domain consultant)

---

### **PHASE 3: PATIENT ENGAGEMENT (Month 9-12) - Patient Portal & Mobile**

**Objective**: Build patient-facing applications

**Key Deliverables**:
- ✅ Patient Portal SPA (Vue.js/React)
- ✅ Mobile app (React Native/Flutter)
- ✅ Medical records viewer (aggregates RIS + Lab data)
- ✅ Appointment booking & management
- ✅ Secure messaging system
- ✅ Online bill payment integration
- ✅ Mobile push notifications
- ✅ Biometric authentication (Face ID/Touch ID)

**Success Criteria**:
- ✅ 40% of appointments booked online
- ✅ Patient satisfaction score > 4.5/5
- ✅ < 5 minute average app response time
- ✅ 99% uptime for patient-facing services
- ✅ Secure messaging adoption > 60%

**Estimated Effort**: 16 weeks (2 frontend + 1 backend + 1 mobile)

---

## 📈 Success Metrics

### **Technical Metrics**
| Metric | Target | Measurement |
|--------|--------|-------------|
| API Response Time (p95) | < 200ms | Per service |
| Service Availability | > 99.9% | Uptime monitoring |
| Error Rate (5xx) | < 0.1% | Error tracking |
| Database Connection Pool | < 80% utilization | DB metrics |
| License Check Latency | < 50ms | Core API performance |

### **Business Metrics**
| Metric | Target (Year 1) | Measurement |
|--------|-----------------|-------------|
| Tenants Subscribed | 25 hospitals | Subscription tracking |
| Product Adoption Rate | 80% use 2+ products | License data |
| Monthly Recurring Revenue | $50,000 | Financial reporting |
| Customer Churn | < 5% monthly | Retention metrics |
| Onboarding Time | < 2 weeks | Implementation logs |

### **Operational Metrics**
| Metric | Target | Measurement |
|--------|--------|-------------|
| Average TAT (Lab) | < 2 hours for CBC | LIS analytics |
| Report Signing (Radiology) | < 4 hours average | RIS stats |
| Inventory Accuracy | > 99% | Cycle counts |
| Patient Registration | < 5 minutes | Core API logs |
| Claims First-Pass | > 85% | RCM metrics |

---

## 🚀 Immediate Next Actions (Week 1)

### **Day 1-2: Database Audit & Classification**
```bash
# Export all tables from current DB
pg_dump -s -h localhost -U postgres hospital_erp > /tmp/schema.sql

# Create classification spreadsheet:
# Column A: Table Name
# Column B: Category (Core/RIS/Inventory/Lab/Shared)
# Column C: Current Owner (which domain module)
# Column D: Product Dependencies (FKs to other product tables)
# Column E: Migration Effort (Low/Medium/High)
# Column F: Data Volume (rows estimate)
```

**Deliverable**: `docs/plans/DATABASE_CLASSIFICATION.xlsx`

---

### **Day 3: Define Core Shared Data Schema**
Design `core_db` tables for truly shared entities:

```sql
-- core_db.shared_patients (demographics ONLY)
CREATE TABLE shared_patients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    mrn VARCHAR(100) UNIQUE NOT NULL,
    full_name VARCHAR(200) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender VARCHAR(20) NOT NULL,
    phone VARCHAR(50),
    email VARCHAR(200),
    address JSONB,
    emergency_contact JSONB,
    insurance_info JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    tenant_id UUID NOT NULL  -- Which hospital owns this patient
);

-- core_db.shared_staff (employee master)
CREATE TABLE shared_staff (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id VARCHAR(100) UNIQUE NOT NULL,
    full_name VARCHAR(200) NOT NULL,
    department_id UUID,
    job_title VARCHAR(200),
    phone VARCHAR(50),
    email VARCHAR(200),
    hire_date DATE,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    tenant_id UUID NOT NULL
);

-- core_db.shared_departments
CREATE TABLE shared_departments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    department_code VARCHAR(50) UNIQUE NOT NULL,
    department_name VARCHAR(200) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    tenant_id UUID NOT NULL
);

-- core_db.shared_rooms
CREATE TABLE shared_rooms (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_number VARCHAR(50) UNIQUE NOT NULL,
    room_name VARCHAR(200),
    room_type VARCHAR(100),
    department_id UUID,
    capacity INTEGER,
    equipment JSONB,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    tenant_id UUID NOT NULL
);

-- core_db.tenants (already exists? enhance)
CREATE TABLE tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_code VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    address JSONB,
    phone VARCHAR(50),
    email VARCHAR(200),
    tax_id VARCHAR(100),
    is_active BOOLEAN DEFAULT true,
    subscription_plan VARCHAR(100),
    subscription_start DATE,
    subscription_end DATE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- core_db.users (global user catalog)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(200) UNIQUE NOT NULL,
    full_name VARCHAR(200) NOT NULL,
    password_hash VARCHAR(255),
    is_active BOOLEAN DEFAULT true,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- core_db.user_tenant_roles (multi-tenancy mapping)
CREATE TABLE user_tenant_roles (
    user_id UUID NOT NULL REFERENCES users(id),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    role_id UUID NOT NULL,  -- References RBAC roles
    is_primary BOOLEAN DEFAULT true,
    assigned_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (user_id, tenant_id, role_id)
);

-- core_db.licenses (product subscriptions per tenant)
CREATE TABLE licenses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    product_code VARCHAR(50) NOT NULL,  -- 'ris', 'inventory', 'lab', 'portal'
    license_key VARCHAR(200) UNIQUE NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'active',  -- active, suspended, expired
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    max_users INTEGER,
    max_storage_gb INTEGER,
    features JSONB,  -- Enabled features within product
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(tenant_id, product_code)
);
```

**Deliverable**: `docs/plans/CORE_DATABASE_SCHEMA.sql`

---

### **Day 4: Design JWT Token Structure**

Define JWT payload for multi-product access:

```json
{
  "sub": "user-uuid-12345",
  "email": "dr.smith@hospital.com",
  "tenant_id": "tenant-uuid-67890",
  "tenant_code": "rs-jaya-mekar",
  "roles": ["radiologist", "admin"],
  "permissions": [
    "ris:orders:read",
    "ris:orders:write",
    "ris:reports:sign",
    "inventory:stock:read"
  ],
  "products": [
    {
      "code": "ris",
      "licensed": true,
      "features": ["basic", "pacs"]
    },
    {
      "code": "inventory",
      "licensed": true,
      "features": ["standard"]
    }
  ],
  "iat": 1700000000,
  "exp": 1700086400,
  "jti": "token-id-abc123"
}
```

**Implementation**:
- Core API issues this JWT on `/auth/login`
- Each product service:
  - Validates JWT signature (shared secret)
  - Extracts `tenant_id` for data filtering
  - Checks `products` array for product license
  - Uses `permissions` for RBAC within product

---

### **Day 5: Draft Nginx Gateway Configuration**

```nginx
# E:\Project\docker\healthcare-erp\nginx\conf.d\gateway.conf

upstream core_backend {
    server backend:8000;
}

upstream ris_backend {
    server mwl-pacs-ui:8000;  # Need to confirm port
}

upstream inventory_backend {
    server inventory:8000;    # Need to confirm port
}

upstream lab_backend {
    server lab-service:8000;  # Future
}

server {
    listen 80;
    server_name _;

    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";

    # Health check endpoint (no auth required)
    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }

    # Core API (authentication, shared data, licensing)
    location /api/core/ {
        proxy_pass http://core_backend/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Auth endpoints (login, token validation)
    location /auth/ {
        proxy_pass http://core_backend/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # RIS/PACS Product
    location /api/ris/ {
        # Pre-authorization: validate tenant has RIS license
        # Could implement via Lua or auth_request
        proxy_pass http://ris_backend/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Authorization $http_authorization;
    }

    # Inventory Product
    location /api/inventory/ {
        proxy_pass http://inventory_backend/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Authorization $http_authorization;
    }

    # Lab Product (future)
    location /api/lab/ {
        proxy_pass http://lab_backend/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Authorization $http_authorization;
    }

    # FastAPI docs (only for dev/maintenance)
    location /docs {
        allow 10.0.0.0/8;  # Internal network only
        deny all;
        proxy_pass http://core_backend/docs;
        proxy_set_header Host $host;
    }

    # Frontend (admin portal)
    location / {
        proxy_pass http://frontend:3000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket support for Vite HMR
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

**Deliverable**: `nginx/conf.d/gateway.conf` (draft)

---

### **Day 6-7: Create Migration Plan Document**

Detailed step-by-step for splitting database:

```markdown
# Database Migration Plan: Monolith → Multi-Product

## Phase A: Preparation (Week 1-2)
1. **Backup current database**
   ```bash
   pg_dump -Fc hospital_erp > backup_$(date +%Y%m%d).dump
   ```

2. **Create new databases**
   ```sql
   CREATE DATABASE core_db;
   CREATE DATABASE ris_db;
   CREATE DATABASE inv_db;
   ```

3. **Run classification script** on schema.sql to auto-categorize tables

4. **Test migration on staging** environment with copy of production data

## Phase B: Core Database Migration (Week 3)
1. Export core tables from hospital_erp:
   ```sql
   -- Tables to move to core_db:
   --   tenants, users, user_tenant_roles, roles, permissions,
   --   shared_patients, shared_staff, shared_departments, shared_rooms,
   --   licenses, audit_logs (maybe)

   pg_dump -t tenants -t users ... hospital_erp > core_tables.sql
   ```

2. Import into core_db:
   ```bash
   psql core_db < core_tables.sql
   ```

3. Update foreign keys:
   - Products reference `core_db.shared_patients(id)` via FK
   - Use `dblink` or application-level joins

4. Modify Main Backend to point some models to core_db:
   ```python
   # In backend/app/database.py
   # Add new engine for core_db
   ```

## Phase C: RIS Database Migration (Week 4)
1. Export RIS tables:
   ```sql
   -- radiology_orders, radiology_reports, pacs_studies,
   -- radiology_worklist_items, signature_audit_log
   ```

2. Import into ris_db

3. Update RIS service (mwl-pacs-ui) to use ris_db connection string

4. Test all RIS API endpoints

## Phase D: Inventory Database Migration (Week 5)
[Similar process]

## Phase E: Cutover (Week 6 - Weekend)
1. **Friday evening**: Stop all application writes
2. Final sync: Export deltas since last dump
3. Import to new databases
4. Update connection strings in docker-compose.yml
5. Start all services pointing to new DBs
6. Smoke test all critical paths
7. Monitor for 48 hours
8. Keep old monolith DB as backup for 30 days

## Rollback Plan
If anything fails:
1. Point all services back to hospital_erp DB
2. Restore from backup if needed
3. Investigate, fix, retry

## Validation Queries
Run these before and after migration:
```sql
-- Row counts per table
SELECT 'patients' as table, COUNT(*) FROM patients;
SELECT 'radiology_orders' as table, COUNT(*) FROM radiology_orders;

-- Check for orphaned records
SELECT COUNT(*) FROM radiology_orders ro
WHERE NOT EXISTS (SELECT 1 FROM patients p WHERE p.id = ro.patient_id);

-- Verify tenant isolation still works
SELECT tenant_id, COUNT(*) FROM patients GROUP BY tenant_id;
```

## Risk Mitigation
- [x] Full backup tested restore
- [x] Migration tested on staging 3x
- [x] Rollback script ready (5 min execution)
- [x] Team on-call for 48h post-cutover
- [x] Communication plan to stakeholders
```

**Deliverable**: `docs/plans/DATABASE_MIGRATION_PLAN.md`

---

### **Day 8: Create Task Breakdown Spreadsheet**

Create detailed task list per phase with:
- Task ID
- Description
- Acceptance Criteria
- Estimate (hours/days)
- Dependencies
- Owner (role, not person)
- Status (To Do / In Progress / Done)

See separate file: `docs/plans/PHASE_TASK_BREAKDOWN.md`

---

### **Day 9-10: Stakeholder Review & Sign-off**

Present:
1. Architecture diagram & principles
2. Database classification results
3. Migration plan & risks
4. 12-month roadmap with milestones
5. Resource requirements (devs, DevOps, budget)
6. Success metrics

Get approval before Phase 0 implementation starts.

---

## 📁 Documentation Structure

```
docs/
├── plans/
│   ├── HEALTHCARE_SAAS_ROADMAP.md        (this file)
│   ├── PHASE_TASK_BREAKDOWN.md           (detailed tasks per phase)
│   ├── DATABASE_CLASSIFICATION.md        (table classification)
│   ├── CORE_DATABASE_SCHEMA.sql          (shared data schema)
│   ├── DATABASE_MIGRATION_PLAN.md        (step-by-step migration)
│   ├── JWT_TOKEN_SPECIFICATION.md        (token structure)
│   ├── GATEWAY_ROUTING_CONFIG.md         (nginx config)
│   ├── API_CONTRACTS.md                  (product-to-core APIs)
│   └── ADRs/                             (Architecture Decision Records)
│       ├── ADR-001-database-splitting.md
│       ├── ADR-002-jwt-token-format.md
│       ├── ADR-003-shared-data-access.md
│       └── ADR-004-license-enforcement.md
├── architecture/
│   ├── system-context.md
│   ├── container-diagram.md
│   ├── component-diagrams/
│   └── deployment.md
└── api/
    ├── core-api.openapi.json
    ├── ris-api.openapi.json
    ├── inventory-api.openapi.json
    └── lab-api.openapi.yaml
```

---

## 🎯 Phase 0 Detailed Task Breakdown

See `PHASE_TASK_BREAKDOWN.md` for complete breakdown across all phases.

**Phase 0 Summary**:
- **Sprint 0.1**: Database audit & classification (3 days)
- **Sprint 0.2**: Core database setup & schema (2 days)
- **Sprint 0.3**: Core API service refactoring (5 days)
- **Sprint 0.4**: Nginx gateway configuration (2 days)
- **Sprint 0.5**: License middleware implementation (2 days)
- **Sprint 0.6**: Integration testing & validation (2 days)
- **Total**: ~16 working days (3 weeks with buffer)

---

## 🏁 Conclusion

This roadmap provides a structured, phased approach to transforming the current monolithic healthcare ERP into a **scalable multi-product SaaS platform** where:

1. **Core Platform** = Ultra-thin (SSO + License + Shared Data)
2. **Each Product** = Independent service with own database
3. **Integration** = API-only, no direct DB coupling
4. **Scalability** = Products scale independently
5. **Maintainability** = Clear domain boundaries

**Next Immediate Step**:
- Review this roadmap with technical team
- Approve database classification approach
- Begin Phase 0 Sprint 0.1 (Database Audit)

**Questions for Stakeholders**:
1. Confirm which products to prioritize (RIS, Inventory, Lab, or others)?
2. Approve 12-month timeline and estimated 21 person-months effort?
3. Confirm that shared data access via API is acceptable (performance considerations)?
4. Decide on JWT implementation (Supabase vs custom)?

---

**Ready to proceed with detailed task breakdown for each phase?**