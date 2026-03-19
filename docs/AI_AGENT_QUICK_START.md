# 🤖 AI Agent Quick Start Guide

## Overview

This documentation system is designed for **machine-readability** and **cross-document navigation**. Every document uses a `[[DOC_ID]]` linking syntax that AI agents can resolve.

## How to Navigate

### 1. Start with the Master Map
Read `[[DOCUMENT_MAP.md]]` first. It contains:
- Complete document inventory by category
- Cross-reference relationships
- Quick reference table of critical documents

### 2. Understand the Numbered Lifecycle
```
01-Discovery → 02-Frameworks → 03-PRDs → 04-Architecture → 05-Design → 06-Development → 07-Tests → 08-Feedback → 99-Archive
```

Follow the numbers to trace document evolution:
- Discovery → Frameworks: Problem → Architecture ADR
- Frameworks → Architecture: Patterns → Detailed Specs
- Architecture → Development: Specs → Implementation
- Development → Tests: Implementation → QA
- Tests → Feedback: Results → Issues → Iteration

### 3. Resolve Cross-References

When you encounter `[[DOC_PATH]]` in any document:

**Step 1**: Normalize the path (remove leading `./`, ensure correct extension)
**Step 2**: Prepend with `/e/Project/docker/healthcare-erp/docs/` (absolute project path)
**Step 3**: Check if the file exists and read it
**Step 4**: Cache the document content in memory to avoid repeated reads

**Example Resolution**:
```
Link: [[06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]
Path: /e/Project/docker/healthcare-erp/docs/06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md
```

### 4. Follow Dependencies

Each document has metadata:
```yaml
depends_on: [LIST_OF_DOC_IDS]  # Must read these first
related: [LIST_OF_DOC_IDS]     # Additional context
supersedes: [OLDER_DOC_ID]     # Obsolete, replaced by this
```

**Reading protocol**:
```
Read target document
If has depends_on: recursively read all dependencies first
If has related: optionally read for additional context
If has supersedes: don't read the superseded doc (unless for history)
```

### 5. Key Documents to Load into Context

For **any implementation task**, load these first:

1. `[[04-Architecture/PHASE_TASK_BREAKDOWN.md]]` - What to build next
2. `[[04-Architecture/API_ENDPOINTS.md]]` - API contract details
3. `[[04-Architecture/DATABASE_CLASSIFICATION.md]]` - Database ownership
4. `[[06-Development/IMPLEMENTATION_PLAN_REFINED.md]]` - Architecture blueprint
5. `[[06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]` - Current state
6. `[[docs/INDEX.md]]` - Overall documentation guide
7. `[[07-Tests/TEST_STRATEGY.md]]` - Test organization and strategy

For **sprint planning**, also load:
- `[[06-Development/IMPLEMENTATION_PLAN_REFINED.md]]` (domain structure)
- `[[06-Development/sprints/SPRINT_0_3_PROGRESS.md]]` (previous sprint for context)
- `[[06-Development/sprints/SPRINT_0_3_1_ANALYSIS.md]]` (monolith analysis)
- `[[07-Tests/MIGRATION_EXECUTION_SUMMARY.md]]` (test organization status)

### 6. Document Naming Conventions

- Sprints: `SPRINT_0_x_[TYPE].md`
- ADRs: `ADR-XXX-description.md` (in `02-Frameworks/adr/`)
- API: `*_API.md` or `API_*.md`
- Architecture: `*_ARCHITECTURE.md`, `*_DESIGN.md`
- Database: `DATABASE_*.md`, `*_SCHEMA.md`
- Tests: `TEST_*.md` (in `07-Tests/`)

### 7. Update Documents When Making Changes

Whenever you modify the codebase:

1. **Update the relevant sprint document** (if it exists)
   - Mark tasks as ✅ COMPLETED
   - Add notes about implementation approach
   - Document blockers or decisions

2. **Add to DOCUMENT_MAP.md** if new document created

3. **Update frontmatter** in modified documents:
   ```yaml
   updated: YYYY-MM-DD
   version: increment (e.g., 1.0 → 1.1)
   ```

4. **Log feedback** in `08-Feedback/` if there were issues

### 8. Status Indicators

Use standardized markers in sprint documents:
- ✅ COMPLETED - Task done, verified, documented
- ⏳ IN PROGRESS - Work started, not finished
- ❌ BLOCKED - Waiting on dependency or issue
- 🎯 UP NEXT - Next priority task
- ⚠️ AT RISK - Potential problems identified

### 9. Resolution Cache (for performance)

For AI agents doing multiple operations, maintain an in-memory cache:

```python
document_cache = {}

def read_document(path):
    if path in document_cache:
        return document_cache[path]
    content = Read(path)
    document_cache[path] = content
    return content

def resolve_link(link):
    # Convert [[relative/path.md]] → absolute
    absolute = docs_root + link.strip('[]')
    return read_document(absolute)
```

### 10. Quick Reference Card

```
ASK: "What are the API endpoints?"
→ Read: [[04-Architecture/API_ENDPOINTS.md]]

ASK: "What's the current sprint status?"
→ Read: [[06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]
→ Also: [[04-Architecture/PHASE_TASK_BREAKDOWN.md]]

ASK: "How do I implement a new feature?"
→ Read: [[06-Development/IMPLEMENTATION_PLAN_REFINED.md]]
→ Read: [[06-Development/sprints/SPRINT_0_3_1_ANALYSIS.md]] (for patterns)

ASK: "What database should I use?"
→ Read: [[04-Architecture/DATABASE_CLASSIFICATION.md]]
```

## Document Maintenance

When creating a new document:

1. Choose appropriate folder (01-08)
2. Create with proper frontmatter (see `docs/INDEX.md`)
3. Add entry to `DOCUMENT_MAP.md` in relevant section
4. Add `[[OTHER_DOC]]` links in "Related" section
5. Update INDEX.md in the folder where you placed it

When a document becomes obsolete:
- Move to `99-Archive/` (if historically valuable)
- OR move to `XX-Archive/` (if harmful or duplicate)
- Update any links pointing to it with `DEPRECATED: see XYZ` note

## Troubleshooting

**Problem**: Link `[[SOME_DOC.md]]` not found
- Check spelling (case-sensitive)
- Verify document exists in `docs/` tree
- Search with: `find docs -name "SOME_DOC.md"`

**Problem**: Circular dependency (A depends on B, B depends on A)
- Create third document C to hold shared content
- Update A and B to depend on C instead
- Document in both: "See [[C]] for shared definitions"

**Problem**: Out-of-date document
- Check `updated` field in frontmatter
- Compare with actual code state
- Update or archive as needed
- Log issue in `08-Feedback/`

## Example: End-to-End Navigation

User asks: "How do I add a new patient endpoint?"

**Agent steps**:
1. Load `[[DOCUMENT_MAP.md]]` → discover key documents
2. Load `[[04-Architecture/API_ENDPOINTS.md]]` → find existing patient endpoints pattern
3. Load `[[06-Development/IMPLEMENTATION_PLAN_REFINED.md]]` → understand domain structure
4. Load `[[06-Development/sprints/SPRINT_0_3_PROGRESS.md]]` → see what was implemented last
5. Load `[[04-Architecture/DATABASE_CLASSIFICATION.md]]` → verify patients table in core_db
6. Implement following patterns from existing code: `app/domain/patients/router.py`, `services.py`
7. Update `[[06-Development/sprints/SPRINT_0_4_COMPLETION_SUMMARY.md]]` or next sprint doc

**Result**: Agent used cross-references to understand context, patterns, and current state without asking user.

---

**Last Updated**: 2025-03-19
**Document ID**: AI_AGENT_QUICK_START
**Status**: Active
