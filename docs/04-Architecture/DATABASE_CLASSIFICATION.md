# Database Classification for Multi-Product SaaS

**Purpose**: Classify all tables in current `hospital_erp` database to determine ownership in the new multi-product architecture.

**Date**: March 19, 2025
**Status**: Draft - Requires verification against live database

---

## Classification Methodology

Each table is assigned to one of these categories:

| Category | Description | Database | Example Tables |
|----------|-------------|----------|----------------|
| **CORE** | Shared reference data, authentication, licensing | `core_db` | users, tenants, roles, permissions, licenses |
| **SHARED** | Business data accessed by multiple products (via API only) | `core_db` | patients, staff, departments, rooms |
| **RIS** | Radiology/PACS product-specific data | `ris_db` | radiology_orders, pacs_studies, radiology_reports |
| **INVENTORY** | Inventory management product data | `inv_db` | products, purchase_orders, vendors, stock_levels |
| **LAB** | Laboratory Information System (future) | `lab_db` | lab_orders, lab_results, lab_specimens |
| **PHARMACY** | Pharmacy management (future) | `pharmacy_db` | prescriptions, drugs, dispensary |
| **BILLING** | Revenue cycle management (future) | `billing_db` | claims, payments, invoices |
| **DEPRECATED** | Old tables to be deleted | N/A | temp tables, logs (moved elsewhere) |

---

## Tables Classification

Based on analysis of code in `backend/app/domain/` and migrations folder.

### CORE Tables (move to `core_db`)

| Table | Current Domain | Reason | Estimated Rows |
|-------|----------------|--------|----------------|
| tenants | `app.domain.tenants` | Core multi-tenancy | ~10-100 |
| users | `app.domain.users` | Global user catalog | ~1000-10000 |
| user_roles / user_tenant_mapping | `app.domain.rbac` | Permission assignments | ~1000-5000 |
| roles | `app.domain.rbac` | Role definitions | ~10-50 |
| permissions | `app.domain.rbac` | Permission definitions | ~100-500 |
| role_permissions | `app.domain.rbac` | Role-permission mapping | ~200-1000 |
| licenses | `app.domain.licenses` | Product subscriptions | ~100-500 |
| audit_logs | `app.core.middleware.activity_logging` | Centralized audit (may stay per-product) | High |

### SHARED Tables (move to `core_db`, accessible via API)

| Table | Current Domain | Reason | Estimated Rows |
|-------|----------------|--------|----------------|
| patients | `app.domain.patients` | Shared demographics | ~10000-100000 |
| staff | `app.domain.staff` | Employee master data | ~500-5000 |
| departments | `app.domain.departments` | Hospital departments | ~20-100 |
| rooms | `app.domain.rooms` | Physical rooms/beds | ~50-500 |
| tariffs | `app.domain.tariffs` | Pricing schedules (may be shared) | ~100-1000 |
| products (if used for both inventory AND shared catalog) | `app.domain.products` | Product catalog (medical items) | ~1000-10000 |

**Note**: These tables will be in `core_db`, but products will access them via Core API (not direct DB connection in most cases). Some high-performance needs may replicate to product DBs.

---

### RIS Tables (move to `ris_db`)

| Table | Current Domain / File | Reason | Estimated Rows |
|-------|----------------------|--------|----------------|
| radiology_orders | `backend/app/routers/radiology.py` | RIS order management | ~10000-50000 |
| radiology_reports | `backend/app/routers/radiology.py` | Radiology reports | ~10000-50000 |
| pacs_studies | `backend/app/routers/radiology.py` | DICOM study metadata | ~50000-200000 |
| radiology_worklist_items | `backend/app/routers/radiology.py` | DICOM worklist | ~1000-10000 |
| signature_audit_log | `backend/app/routers/radiology.py` | Report signature audit | ~10000-50000 |
| radiology_stats | `backend/app/routers/radiology.py` | Daily statistics | ~365/year |
| imaging_modalities | Likely in domain | Modality definitions | ~10-50 |
| radiologists | Likely in domain or staff | Radiologist profiles | ~10-100 |

---

### INVENTORY Tables (move to `inv_db`)

| Table | Current Domain / File | Reason | Estimated Rows |
|-------|----------------------|--------|----------------|
| products | `app.domain.products` (but careful - might be shared product catalog) | Inventory items | ~1000-10000 |
| invoices | `app.domain.invoices` | Purchase invoices | High |
| invoice_items | `app.domain.invoices` | Invoice line items | High |
| payments | `app.domain.payments` | Payment transactions | High |
| orders | `app.domain.orders` | Sales/purchase orders | High |
| order_items | `app.domain.orders` | Order line items | High |
| vendors | `app.domain.vendors` | Supplier data | ~100-1000 |
| vendor_products | `app.domain.vendors` | Vendor-product mapping | ~1000-5000 |
| inventory_transactions | Need to verify exists | Stock movement | Very high |
| stock_levels | Need to verify exists | Current inventory | ~1000-5000 |
| warehouses | Need to verify exists | Storage locations | ~10-100 |
| requisitions | Need to verify exists | Internal requests | Medium |

**Important**: The `products` table might be **shared** (medical supplies catalog used by multiple products). Need to verify if products is truly inventory-specific or shared across products.

---

### Billing Tables (future - where should they go?)

Current tables that might eventually belong to a dedicated Billing service:

| Table | Current Domain | Recommended Future Home |
|-------|----------------|-------------------------|
| invoices | `app.domain.invoices` | Could stay in Inventory? Or move to Billing service? |
| payments | `app.domain.payments` | Could be Billing service |
| tariffs | `app.domain.tariffs` | Might be shared (pricing) in Core? |

**Decision needed**: Are invoices/payments part of Inventory (purchase management) or separate Billing/Revenue Cycle product? For hospital ERP, typically:
- `invoices` = supplier invoices (accounts payable) → Inventory/Finance
- `payments` = both supplier payments AND patient payments → might need separation

For now, keep in `inv_db` with Inventory, but flag for future review.

---

### Deprecated / Cleanup

| Table | Reason to Remove | Action |
|-------|------------------|--------|
| Any `temp_*` tables | Temporary data | Drop |
| `cart_*` tables | E-commerce leftover? | Drop if unused |
| `webhook_*` tables | Should stay, but where? | Can stay in each product DB OR centralized audit |
| Log tables with no retention policy | Should be archived | Move to time-series DB or archive |

---

## Cross-Product Foreign Key Analysis

### Current Coupling Points (dangerous - will break after split)

| Table | Column | References | Problem | Solution |
|-------|--------|------------|---------|----------|
| radiology_orders | patient_id | patients(id) | RIS → Core | Remove FK, use application-level validation; OR keep patient data in RIS with periodic sync |
| orders | vendor_id | vendors(id) | Inventory internal FK - OK | Keep within inv_db |
| invoice_items | product_id | products(id) | Inventory internal - OK | Keep within inv_db |
| orders | created_by | users(id) | Product → Core users | Keep user_id as UUID, no FK constraint; fetch user details from Core API |
| audit_logs | user_id | users(id) | All products → Core users | Keep UUID, no FK; resolve via API |

**Recommendation**:
1. **Remove all foreign keys that cross product boundaries**
2. **Use UUIDs as identifiers without database constraints**
3. **Application layer ensures referential integrity via API calls**
4. **Accept eventual consistency** (user deleted in Core but still referenced in RIS is OK, just show "Deleted User")

---

## Migration Strategy

### Phase A: Core Database (Week 1-2)
1. Create `core_db`
2. Migrate CORE + SHARED tables from `hospital_erp` to `core_db`
3. Update Core API to connect to `core_db`
4. Test Core API functionality

### Phase B: RIS Database (Week 3-4)
1. Create `ris_db`
2. Migrate RIS tables from `hospital_erp` to `ris_db`
3. Update RIS service (mwl-pacs-ui) to connect to `ris_db`
4. Modify RIS queries: remove FKs to non-RIS tables
5. Add patient data fetch from Core API
6. Test RIS functionality

### Phase C: Inventory Database (Week 5-6)
1. Create `inv_db`
2. Migrate Inventory tables from `hospital_erp` to `inv_db`
3. Update Inventory service to connect to `inv_db`
4. Modify queries to remove cross-FKs
5. Add Core API calls for shared data (departments, rooms if needed)
6. Test Inventory functionality

### Phase D: Main Backend Cleanup (Week 7)
1. Remove all product-specific models/routers from main backend
2. Point main backend to `core_db` only
3. Update docker-compose to remove `hospital_erp` DB
4. Gateway routing already configured (from Phase 0)
5. Full integration test

### Phase E: Cutover (Week 8)
1. Freeze writes to `hospital_erp` (read-only mode)
2. Final delta migration (any new data since last sync)
3. Switch all services to new databases
4. Smoke tests
5. Monitor for 48 hours
6. Keep `hospital_erp` as backup for 30 days

---

## Data Volume Estimates

Need to run these queries on production to get actual counts:

```sql
-- Get row counts for all tables
SELECT
    schemaname AS schema,
    tablename AS table,
    n_tup_ins + n_tup_upd + n_tup_del AS total_changes,
    n_live_tup AS estimated_rows,
    pg_size_pretty(pg_total_relation_size(quote_ident(schemaname) || '.' || quote_ident(tablename))) AS size
FROM pg_stat_user_tables
ORDER BY n_live_tup DESC;
```

**Expected volumes** (based on typical hospital):
- `patients`: 10,000 - 100,000
- `radiology_orders`: 1,000 - 5,000 per month
- `pacs_studies`: 10,000 - 50,000 (storage heavy)
- `inventory_transactions`: 10,000 - 50,000 per month
- `audit_logs`: millions (needs partitioning or time-series DB)

---

## Open Questions

1. **Products table**: Is this shared product catalog or inventory-specific?
   - If shared: move to `core_db`
   - If inventory-only: keep in `inv_db`

2. **Tariffs table**: Pricing schedules - shared or per-product?
   - Could be in Core if used by multiple products
   - Could be in each product if different pricing models

3. **Audit logs**: Centralized or per-product?
   - Option A: Each product logs to own DB + Core logs auth events
   - Option B: All logs shipped to centralized audit DB
   - Recommendation: Start with per-product, add centralization later if needed

4. **Large objects** (DICOM files):
   - Where are DICOM files stored currently?
   - Filesystem? S3? Database BLOB?
   - Should stay with RIS service (not in `core_db`)

5. **Search indexing**:
   - Full-text search on patients? Elasticsearch?
   - Each product may need own search index

---

## Next Steps

1. **Run classification queries** on actual database to verify table list
2. **Count rows** for each table to estimate migration complexity
3. **Identify large tables** (>1M rows) for special handling
4. **Review with team** and adjust classification
5. **Create migration scripts** for each database
6. **Test migration** on staging with production-like data

---

**Todo**:
- [ ] Get actual table list from production DB
- [ ] Verify each table's purpose with domain experts
- [ ] Confirm data volumes
- [ ] Finalize classification
- [ ] Write migration scripts (SQL + Python)
- [ ] Test on staging
