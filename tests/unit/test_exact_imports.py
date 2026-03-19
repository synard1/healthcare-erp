#!/usr/bin/env python3
"""Simulate app/database.py imports WITHOUT try/except to see the actual error"""

import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("SIMULATING app/database.py IMPORTS (no suppression)")
print("=" * 80)

# Import in exact same order
imports = [
    "from app.domain.tenants.models import Hospital",
    "from app.domain.users.models import User",
    "from app.domain.rbac.models import (Role, Permission, RolePermission, UserRole, PermissionGroup, Module, HospitalSubscription, HospitalAddon, HospitalFeatureOverride)",
    "from app.domain.products.models import Category, Item",
    "from app.domain.departments.models import Department",
    "from app.domain.patients.models import Patient",
    "from app.domain.staff.models import Staff",
    "from app.domain.rooms.models import Room",
    "from app.domain.tariffs.models import Tariff",
]

for import_stmt in imports:
    print(f"\nExecuting: {import_stmt}")
    try:
        exec(import_stmt)
        print("  -> OK")
    except Exception as e:
        print(f"  -> FAILED: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        print("\n*** STOPPING DUE TO ERROR ***")
        break

print("\n" + "=" * 80)
print("Check Base.metadata.tables")
print("=" * 80)
from app.core.database import Base
print(f"Count: {len(Base.metadata.tables)}")