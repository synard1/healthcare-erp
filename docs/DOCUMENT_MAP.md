# 📚 Document Map - Cross-Reference Navigation

## Overview

This document provides a machine-readable and human-friendly map of all documentation in the project. AI agents can use this map to navigate and understand relationships between documents.

## Structure Legend

Documents follow this numbering system for lifecycle management:

```
01-Discovery   → Problem statements, requirements, use cases
02-Frameworks  → Architecture decisions, patterns, ADRs
03-PRDs        → Product requirements
04-Architecture→ System design, API specs, database schemas
05-Design      → UI/UX designs, wireframes
06-Development → Implementation, sprints, code patterns
07-Tests       → Test plans, QA strategies
08-Feedback    → Reviews, issues, iteration notes
99-Archive     → Completed/historical (still referenceable)
XX-Archive     → Deleted/deprecated (avoid)
```

## Master Index by Category

### 🗄️ 02-Frameworks (Architecture Decisions)

| Document | Purpose | Related |
|----------|---------|---------|
| `[[02-Frameworks/DYNAMIC_MENU_AND_FEATURES_ARCHITECTURE.md]]` | Dynamic menu system architecture | [[04-Architecture/API_ENDPOINTS.md]] |
| `[[02-Frameworks/RBAC_HIERARCHICAL_PERMISSIONS.md]]` | Hierarchical permission design | [[06-Development/RBAC_ENHANCEMENT.md]] |
| `[[02-Frameworks/adr/2025-03-18-multi-tenant-types-refactoring.md]]` | ADR: Multi-tenant type refactoring | [[06-Development/sprints/SPRINT_0_2_*]] |

### 🏗️ 04-Architecture (Technical Specifications)

| Document | Purpose | Related |
|----------|---------|---------|
| `[[04-Architecture/API_ENDPOINTS.md]]` | **Core API specification** (all endpoints) | All [[06-Development]] sprints |
| `[[04-Architecture/DATABASE_CLASSIFICATION.md]]` | Table ownership (Core vs Product) | [[06-Development/sprints/SPRINT_0_3_*]] |
| `[[04-Architecture/database-routing-phase2.md]]` | Multi-database routing strategy | [[06-Development/database/CREATE_CORE_DB_GUIDE.md]] |
| `[[04-Architecture/INVENTORY_INTEGRATION.md]]` | Core ↔ Inventory Service integration | [[06-Development/sprints/SPRINT_0_5*]] |
| `[[04-Architecture/radiology-api.md]]` | RIS/PACS API specifications | [[06-Development/sprints infrastructure]] |
| `[[04-Architecture/PHASE_TASK_BREAKDOWN.md]]` | **Master roadmap** (12-month plan) | All sprints |
| `[[04-Architecture/HEALTHCARE_SAAS_ROADMAP.md]]` | High-level product roadmap | [[04-Architecture/PHASE_TASK_BREAKDOWN.md]] |

### 🚀 06-Development (Implementation)

#### Sprints
| Document | Phase | Status | Key Deliverables |
|----------|-------|--------|------------------|
| `[[06-Development/sprints/SPRINT_0_2_COMPLETION_SUMMARY.md]]` | 0.2 | ✅ | core_db created, seeded, verified |
| `[[06-Development/sprints/SPRINT_0_3_PROGRESS.md]]` | 0.3 | ✅ | Core API refactored to ultra-thin |
| `[[06-Development/sprints/SPRINT_0_3_1_ANALYSIS.md]]` | 0.3.1 | ✅ | Monolith analysis (26 routers classified) |
| `[[06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]` | 0.4 | ✅ | Nginx gateway configured for multi-product |

#### Implementation Guides
| Document | Area | Purpose |
|----------|------|---------|
| `[[06-Development/IMPLEMENTATION_PLAN_REFINED.md]]` | Architecture | Domain-driven structure definition |
| `[[06-Development/DEMO_ACCOUNTS.md]]` | Testing | Demo/test credentials (superadmin, developer, etc.) |
| `[[06-Development/RBAC_ENHANCEMENT.md]]` | Security | RBAC middleware and dependency injection |
| `[[06-Development/sso-implementation-phase1.md]]` | Auth | SSO /auth/login endpoint implementation |

#### Database Implementation (in `database/`)
| Document | Purpose | Related |
|----------|---------|---------|
| `[[06-Development/database/CORE_DATABASE_SCHEMA_DESIGN.md]]` | Core DB schema (37 tables) | [[04-Architecture/API_ENDPOINTS.md]] |
| `[[06-Development/database/CREATE_CORE_DB_GUIDE.md]]` | Creating core_db via script | [[04-Architecture/database-routing-phase2.md]] |
| `[[06-Development/database/MIGRATE_MANUAL.md]]` | Manual migration guide | `verify_migration.py` in `/backend` |

#### Technical Patterns (subdirectories)
- `[[06-Development/cache/CACHE_ARCHITECTURE.md]]` - Redis caching strategy
- `[[06-Development/debugging/]]` - Issue resolution logs
- `[[06-Development/migration/]]` - Migration scripts and procedures
- `[[06-Development/pdca/]]` - Quality improvement cycles (PDCA)

### 🧪 07-Tests & 08-Feedback

These folders are currently sparse. Test cases are embedded in sprint documents. See:
- `[[06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]` (section: Integration Testing Checklist)
- `[[06-Development/database/RUN_SQL_COMMAND.md]]` (includes verification commands)

### 🗑️ 99-Archive

Placeholder for completed sprints and historical docs. Currently empty.

## Cross-Reference Resolution

AI agents can parse this structure and resolve `[[DOCUMENT_PATH]]` links:

```
Example Link:
  [[06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]

Resolves to:
  /e/Project/docker/healthcare-erp/docs/06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md
```

## Document Metadata Standard

Each document should include frontmatter (see `docs/INDEX.md` for full spec). Example:

```markdown
---
id: SPRINT_0_4_SUMMARY
title: Sprint 0.4 Completion Summary
category: Development
created: 2025-03-19
updated: 2025-03-19
author: PM Agent (Claude Code)
status: completed
version: 1.0
related: [SPRINT_0_3_PROGRESS, API_ENDPOINTS]
depends_on: [SPRINT_0_3_PROGRESS]
---
```

## Navigation Commands for AI Agents

1. **Read document**: Use `Read` tool with full path from project root
2. **Find related**: Use this `DOCUMENT_MAP.md` to look up IDs
3. **Trace dependencies**: Follow `depends_on` and `related` fields in frontmatter
4. **Update links**: When moving documents, update this map and all cross-references

## Quick Reference: Critical Documents

These are the most important documents an agent should know:

1. `[[04-Architecture/PHASE_TASK_BREAKDOWN.md]]` - Master task list (what to build next)
2. `[[04-Architecture/API_ENDPOINTS.md]]` - All API specifications
3. `[[04-Architecture/DATABASE_CLASSIFICATION.md]]` - Database ownership (Core vs Product)
4. `[[06-Development/IMPLEMENTATION_PLAN_REFINED.md]]` - Architecture blueprint
5. `[[06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]` - Latest sprint status
6. `docs/INDEX.md` - Overall documentation guide

## Maintaining This Map

When adding new documents:

1. Categorize into appropriate numbered folder
2. Add entry to relevant section above
3. Update the destination folder's `INDEX.md` with details
4. Include `related` and `depends_on` in document frontmatter
5. For removed documents, move to `99-Archive/` or `XX-Archive/`

When changing document content:

1. Update `updated` date in frontmatter
2. Update this map if relationships change
3. Document the change in `08-Feedback/` if significant
