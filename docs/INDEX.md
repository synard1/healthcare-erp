# Documentation Index - Healthcare SaaS Platform

## 📚 Structure Overview

This documentation follows a **number lifecycle** pattern for easy navigation and AI agent comprehension:

- **01-Discovery**: Problem statements, requirements gathering, use cases
- **02-Frameworks**: Architecture decisions, tech stack, design patterns, ADRs
- **03-PRDs**: Product requirements documents and specifications
- **04-Architecture**: System design, database schemas, API contracts
- **05-Design**: UI/UX designs, wireframes, mockups (if applicable)
- **06-Development**: Implementation guides, code patterns, sprint plans
- **07-Tests**: Test plans, QA strategies, test cases
- **08-Feedback**: User feedback, reviews, iteration notes
- **99-Archive**: Completed/archived work (still referenceable)
- **XX-Archive**: Deleted/deprecated content

## 🔗 Cross-Document Navigation

This system supports **cross-document reading** via:

1. **Explicit Links**: `[[DOC_ID]]` references to related documents
2. **Metadata Tags**: Frontmatter with `related`, `depends_on`, `supersedes`
3. **Index Files**: Each folder contains an `INDEX.md` listing all documents with relationships

## 📋 Document Metadata Standard

Every document should include this frontmatter:

```markdown
---
id: UNIQUE_DOCUMENT_ID
title: Human-readable title
category: [Discovery|Frameworks|PRD|Architecture|Design|Development|Tests|Feedback]
created: YYYY-MM-DD
updated: YYYY-MM-DD
author: [name|role]
status: [draft|active|archived|deprecated]
version: x.y.z
related: [LIST_OF_DOC_IDS]
depends_on: [LIST_OF_DOC_IDS]
supersedes: [OLDER_DOC_ID]
---
```

## 🗂️ Current Contents

See individual folder `INDEX.md` files for complete listings.

## 🚀 Quick Start for AI Agents

New agents should read in order:

1. **`[[DOCUMENT_MAP.md]]`** - Master document map and cross-reference guide
2. **`[[04-Architecture/PHASE_TASK_BREAKDOWN.md]]`** - Current sprint status and roadmap
3. **`[[04-Architecture/API_ENDPOINTS.md]]`** - API specifications
4. **`[[06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]`** - Latest sprint completion details
5. **`[[AI_AGENT_QUICK_START.md]]`** - Comprehensive navigation guide

## 📊 Document Statistics

- **Total folders**: 11 numbered categories
- **Total documents**: ~40 markdown files
- **Architecture decisions**: 2 ADRs
- **Active sprints**: 4 completed (Sprints 0.2-0.4)
- **API endpoints documented**: 20+ groups

## ✅ Usage

Documents use `[[CROSS_REFERENCE]]` syntax for linking. AI agents should:
1. Read `DOCUMENT_MAP.md` first for overview
2. Follow `depends_on` and `related` fields in frontmatter
3. Cache documents after reading to improve performance
4. Update relevant documents after making code changes
