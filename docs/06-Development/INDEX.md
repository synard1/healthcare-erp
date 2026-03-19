# 06-Development - Implementation Plans & Code Patterns

## Purpose
Implementation guides, sprint plans, development workflows, and code patterns.

## Documents in this Folder

### Sprint Plans & Progress (in `sprints/`)
- `[[sprints/SPRINT_0_2_COMPLETION_SUMMARY.md]]` - Phase 0 Sprint 0.2: Core database creation and seeding ✅
- `[[sprints/SPRINT_0_2_IMPLEMENTATION_REPORT.md]]` - Detailed implementation report for Sprint 0.2
- `[[sprints/SPRINT_0_2_PROGRESS.md]]` - Sprint 0.2 progress tracking
- `[[sprints/SPRINT_0_3_PROGRESS.md]]` - Sprint 0.3 progress (Core API refactoring)
- `[[sprints/SPRINT_0_3_1_ANALYSIS.md]]` - Monolith analysis for Sprint 0.3.1
- `[[sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]` - Sprint 0.4: Nginx gateway configuration ✅ COMPLETED

### Database Implementation Guides (in `database/`)
- `[[database/CORE_DATABASE_SCHEMA_DESIGN.md]]` - Core database schema (37 tables) design
- `[[database/CREATE_CORE_DB_GUIDE.md]]` - Step-by-step guide to creating core_db
- `[[database/MIGRATE_MANUAL.md]]` - Manual migration procedures
- `[[database/RUN_SQL_COMMAND.md]]` - Executing SQL via Python scripts

### Implementation Guides (root-level)
- `[[IMPLEMENTATION_PLAN_REFINED.md]]` - Domain-driven structure: Core, RBAC, Products, Auth, Tenants
- `[[DEMO_ACCOUNTS.md]]` - Demo/test account credentials and permissions
- `[[RBAC_ENHANCEMENT.md]]` - RBAC system enhancement specifications
- `[[RBAC_HIERARCHICAL_PERMISSIONS.md]]` - Hierarchical permission design
- `[[sso-implementation-phase1.md]]` - SSO implementation guide

### Technical Patterns & Historical Logs
- `[[cache/CACHE_ARCHITECTURE.md]]` - Caching strategy and Redis implementation
- `[[debugging/]]` - Debugging session logs and issue resolution
- `[[migration/]]` - Database migration scripts and procedures
- `[[pdca/]]` - Plan-Do-Check-Act quality improvement cycles

## Cross-References

- Implementation here uses API contracts from `[[04-Architecture/API_ENDPOINTS.md]]`
- Follows architecture decisions in `[[02-Frameworks/ADR-xxx.md]]`
- Tested according to `[[07-Tests/]]` specifications
- Updates informed by `[[08-Feedback/]]` from QA and stakeholders

## Key Documents

### `IMPLEMENTATION_PLAN_REFINED.md`
Defines the **domain-driven structure**:
- `/backend/app/core/` - Shared infrastructure
- `/backend/app/domain/[domain]/` - Domain-specific modules
- Pattern: router.py → services.py → models.py → schemas.py → dependencies.py

### `SPRINT_0_4_COMPLETION_SUMMARY.md`
Records Sprint 0.4 gateway configuration completion:
- 6 tasks (5 completed, 1 deferred)
- Multi-product nginx routing implemented
- Docker services added: ris, inventory, inventory_postgres, dicom-postgres-secured, orthanc
- Security headers applied
- HTTPS deferred to Phase 1

## Related Folders
- **Backend code implementation**: `/backend/app/`
- **DevOps configuration**: `/docker-compose.yml`, `/nginx/`
- **Testing**: `[[07-Tests/]]`

