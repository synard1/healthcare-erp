#!/usr/bin/env python3
"""
Update task statuses in PHASE_TASK_BREAKDOWN.md
"""

import re
import sys
import io

# Force UTF-8 for stdout/stderr on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

file_path = 'docs/plans/PHASE_TASK_BREAKDOWN.md'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Update Sprint 0.2 section
# Task 0.2.2: Review & refine - mark COMPLETED
content = re.sub(
    r'(\| 0\.2\.2 \| Review & refine core schema with team \| )⏳ PENDING',
    r'\1✅ COMPLETED',
    content
)

# Task 0.2.3: Create core_db - mark IN_PROGRESS
content = re.sub(
    r'(\| 0\.2\.3 \| Create core_db in PostgreSQL \| )⏳ PENDING',
    r'\1🔨 IN_PROGRESS',
    content
)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print('✅ Updated PHASE_TASK_BREAKDOWN.md')
print('   - Task 0.2.2: ⏳ PENDING → ✅ COMPLETED')
print('   - Task 0.2.3: ⏳ PENDING → 🔨 IN_PROGRESS')
