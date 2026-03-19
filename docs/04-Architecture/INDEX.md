# 04-Architecture - System Design & Technical Specifications

## Purpose
System architecture, database schemas, API contracts, and integration designs.

## Documents in this Folder

### ADRs (Architectural Decision Records)
- `[[ADRs/ADR-001-database-splitting-strategy.md]]`
  - Decision: Split monolith database into core_db + product databases
  - Impact: Sprint 0.2-0.3 database refactoring
- `[[ADRs/2025-03-18-multi-tenant-types-refactoring.md]]`
  - Decision: Refactor multi-tenant type system (hospitals→clinics→practices)
  - Context: Expanding beyond hospital-only tenants

### API Specifications
- `[[API_ENDPOINTS.md]]` - **Core Platform API reference**
  - Base URL: `/api/v1`, JWT Bearer auth
  - 20+ endpoint groups: Auth, Tenants, Users, RBAC, Products, Licenses, Orders, Invoices, Payments, Patients, Staff, Departments, Rooms, Tariffs, Attendance, Shifts, Admin, Integration, AI, Health
  - **Primary implementation guide** for all backend development

### Database Architecture
- `[[DATABASE_CLASSIFICATION.md]]` - Database table classification
  - All tables categorized: Core / RIS / Inventory / Lab / Shared
  - Ownership mapping and FK relationships
- `[[database-routing-phase2.md]]` - Multi-database connection routing
  - Strategy for routing queries to core_db vs hospital_erp
- `[[FLOWRIPPLE_INTEGRATION.md.resolved]]` - FlowRipple payment gateway integration
- `[[CORE_DATABASE_SCHEMA_DESIGN.md]]` (actually in `06-Development/database/`)
  - 37-table schema DDL with UUIDs, FKs, indexes

### Integration Architecture
- `[[INVENTORY_INTEGRATION.md]]` - Core API ↔ Inventory Service
  - Proxy patterns, data synchronization design
  - API contract definitions
- `[[radiology-api.md]]` - RIS/PACS service API specs
  - DICOM integration, worklist management

### Roadmaps & Plans
- `[[HEALTHCARE_SAAS_ROADMAP.md]]` - 12-month product roadmap
- `[[PHASE_TASK_BREAKDOWN.md]]` - **Master task list** with status tracking
  - Phase 0 (Foundation): Sprints 0.1-0.4
  - Phase 1-4: Future sprints with acceptance criteria
  - **Critical document for sprint planning**

## Cross-References

- Implementation: `[[06-Development/sprints/]]` (Sprint summaries)
- Database design: `[[06-Development/database/CORE_DATABASE_SCHEMA_DESIGN.md]]`
- Architecture decisions: `[[04-Architecture/ADRs/]]`
- Demo accounts: `[[06-Development/DEMO_ACCOUNTS.md]]`

## Key Files

- **Start here for understanding system**: `[[PHASE_TASK_BREAKDOWN.md]]`
- **For API development**: `[[API_ENDPOINTS.md]]`
- **For database work**: `[[DATABASE_CLASSIFICATION.md]]`
