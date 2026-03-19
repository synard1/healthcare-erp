# ADR-001: Database Splitting Strategy

**Status**: Proposed
**Date**: March 19, 2025
**Deciders**: Technical Team
**Stakeholders**: Engineering, DevOps, Product

---

## Context

The current `hospital_erp` database contains all tables for multiple products (RIS, Inventory, etc.) in a single PostgreSQL database. This causes:

- **Tight coupling**: Products depend on each other's tables
- **Performance bottleneck**: All queries compete for same DB resources
- **Scalability limits**: Can't scale products independently
- **Difficult deployments**: Any change to any product risks affecting others
- **Data ownership confusion**: No clear boundary of who owns which data

We need to split into multiple databases while maintaining shared data access.

---

## Decision

We will adopt **Database-per-Product** architecture with a **Shared Core Database**:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│    Core DB      │    │     RIS DB      │    │   Inventory DB  │
│ (shared data)   │    │ (radiology)     │    │ (inventory)     │
├─────────────────┤    ├─────────────────┤    ├─────────────────┤
│ tenants         │    │ radiology_orders│    │ products        │
│ users           │    │ radiology_reports│   │ invoices        │
│ shared_patients │    │ pacs_studies    │    │ vendors         │
│ shared_staff    │    │ worklist_items  │    │ stock_levels    │
│ shared_departments│  │ signature_audit │    │ purchase_orders │
│ shared_rooms    │    │                 │    │ transactions    │
│ licenses        │    │                 │    │ warehouses      │
│ roles           │    │                 │    │                 │
│ permissions     │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
        ▲                       ▲                       ▲
        │                       │                       │
        └───────────┬───────────┴───────────┬───────────┘
                    │                       │
            ┌───────┴───────┐       ┌───────┴───────┐
            │   Core API    │       │  RIS Service  │
            │   (SSO, etc.) │       │               │
            └───────────────┘       └───────────────┘
```

**Ownership Rules**:

1. **Core Database** (shared):
   - Contains: tenants, users, user_tenant_mapping, roles, permissions, licenses
   - Contains **shared reference data**: patients (demographics only), staff, departments, rooms
   - Owned by: Core Platform team
   - Access pattern: Products call Core API (not direct DB connection)

2. **Product Database** (isolated):
   - Each product owns its own database
   - Product DB contains ONLY that product's business data
   - References to shared entities use UUIDs (no foreign keys to Core DB)
   - Product team has full control over schema, indexes, optimization

3. **Gateway Nginx**:
   - Routes `/api/core/*` → Core API (connects to core_db)
   - Routes `/api/ris/*` → RIS service (connects to ris_db)
   - Routes `/api/inventory/*` → Inventory service (connects to inv_db)
   - Routes `/api/lab/*` → Lab service (connects to lab_db)
   - JWT token passed through in Authorization header

---

## Why This Approach?

### ✅ Advantages

1. **Independent Scaling**:
   - RIS DB can be on powerful hardware (large DICOM metadata)
   - Inventory DB can be optimized for transaction volume
   - Core DB relatively small (metadata + users)

2. **Fault Isolation**:
   - Inventory DB down → only inventory features affected
   - RIS DB down → only radiology affected
   - Core DB down → all products affected (but can cache aggressively)

3. **Team Autonomy**:
   - RIS team owns RIS DB schema, migrations, indexes
   - Inventory team owns Inventory DB
   - No coordination needed for product-specific schema changes

4. **Technology Flexibility**:
   - Could use different PostgreSQL versions per product
   - Could move specific product to different storage (e.g., RIS to timescaleDB for time-series)
   - Could even use different database types (future)

5. **Cleaner Security Boundaries**:
   - Each product DB has its own credentials
   - Compromise of one product DB doesn't expose others
   - Easier to audit access per product

6. **Backup & Restore Granularity**:
   - Can backup RIS DB more frequently (high transaction volume)
   - Can archive old radiology data separately
   - Restore single product without affecting others

### ❌ Disadvantages & Mitigations

1. **Increased Infrastructure Complexity**:
   - Multiple databases to manage
   - **Mitigation**: Use Docker Compose/K8s with consistent patterns; automate provisioning

2. **Cross-Database Joins Not Possible**:
   - Can't do `SELECT * FROM radiology_orders r JOIN patients p ON r.patient_id = p.id`
   - **Mitigation**: Application-level joins via Core API; cache patient data in Redis per product

3. **Eventually Consistent Shared Data**:
   - Patient updated in Core DB → product cache stale for up to 10 min
   - **Mitigation**: Acceptable for demographics; critical updates can push invalidation events via webhook

4. **More Network Calls**:
   - RIS service needs to call Core API for patient info
   - **Mitigation**: Aggressive caching; bulk sync for frequently accessed patients

5. **Transaction Boundaries**:
   - Can't have single transaction across databases
   - **Mitigation**: Redesign workflows to be eventually consistent; use saga pattern if needed

---

## Alternatives Considered

### Alternative 1: Single Database with Schema Separation
- Keep one DB but use separate schemas: `core`, `ris`, `inventory`
- **Rejected**: Still single point of failure; harder to scale individual schemas; PostgreSQL doesn't support per-schema resource limits

### Alternative 2: Microservices with Shared Database
- All services connect to same DB but with row-level security (RLS)
- **Rejected**: Still tight coupling; schema changes require coordination; backup/restore all-or-nothing

### Alternative 3: Event-Driven Data Sync
- Each product has own DB; changes in Core publish events → products sync
- **Partially adopted**: We'll use Core API pull-based for simplicity initially; may add event-driven sync later for caching

---

## Consequences

### Technical
1. **All product services must implement Core API client** for shared data
2. **JWT token must include tenant_id** for multi-tenant filtering
3. **No foreign keys across databases**; only UUID references with application-level validation
4. **Each product Docker compose** needs its own DB service
5. **Nginx gateway** must proxy to multiple backend services

### Operational
1. **Monitoring**: Need health checks per DB + per service
2. **Backups**: Multiple backup schedules (Core: daily, RIS: hourly, Inventory: every 4h?)
3. **Disaster Recovery**: Can restore individual products independently
4. **Metrics**: Separate DB metrics collection (connection pools, slow queries)

### Security
1. **Credentials**: Each product DB needs separate credentials stored in vault/env
2. **Network**: All services on same Docker network; consider network policies
3. **Audit**: Logging per product DB; consider centralized log aggregation

---

## Implementation Plan

1. **Week 1-2**: Create `core_db`, migrate CORE + SHARED tables
2. **Week 3-4**: Create `ris_db`, migrate RIS tables, update RIS service
3. **Week 5-6**: Create `inv_db`, migrate Inventory tables, update Inventory service
4. **Week 7**: Cleanup main backend (only Core now)
5. **Week 8**: Cutover with rollback plan

See: `DATABASE_MIGRATION_PLAN.md` for detailed steps.

---

## Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Data corruption during migration | Low | Critical | Full backup tested restore; dry-run on staging 3x; rollback ready |
| Performance degradation | Medium | High | Load test after migration; optimize queries; add indexes |
| Incomplete data migration | Low | High | Row count validation before/after; spot-check critical records |
| Application bugs from removed FKs | Medium | Medium | Extensive integration testing; monitor error logs |
| Increased latency for shared data | Medium | Medium | Cache aggressively; bulk sync; monitor API response times |

---

## Success Criteria

- ✅ All services running on separate databases
- ✅ No cross-database foreign keys
- ✅ Shared data accessed via Core API only
- ✅ Tenant isolation enforced at application level
- ✅ Performance: Each service meets SLA independently
- ✅ Can restart one product DB without affecting others
- ✅ Backup/restore process validated per DB

---

**Related Decisions**:
- ADR-002: JWT token format (for tenant isolation across databases)
- ADR-003: Shared data access pattern (pull vs push)
- ADR-004: License enforcement (per-product check)

---

*This ADR will be reviewed after Phase 1 completion to evaluate if the chosen approach meets expectations.*
