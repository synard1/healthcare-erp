#!/usr/bin/env python3
"""Test each import from app/database.py individually to find failing one"""

import sys
import os
import traceback

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# First ensure clean import of Base
from app.core.database import Base

# List of imports exactly as in app/database.py (the ones we want to test)
imports = [
    ("from app.domain.tenants.models import Hospital", "Hospital"),
    ("from app.domain.users.models import User", "User"),
    ("from app.domain.rbac.models import Role, Permission, Module", "Role, Permission, Module"),
    ("from app.domain.rbac.models import HospitalSubscription, HospitalAddon, HospitalFeatureOverride", "HospitalSubscription etc"),
    ("from app.domain.rbac.models import ProductModule", "ProductModule"),
    ("from app.domain.products.models import Category, Item", "Category, Item"),
    ("from app.domain.departments.models import Department", "Department"),
    ("from app.domain.patients.models import Patient", "Patient"),
    ("from app.domain.staff.models import Staff", "Staff"),
    ("from app.domain.rooms.models import Room", "Room"),
    ("from app.domain.tariffs.models import Tariff", "Tariff"),
    ("from app.domain.rbac.models import ProductPlan, ProductPlanModule, ProductBundle, ProductBundleItem", "ProductPlan etc"),
]

print("Testing each import group individually:\n")
for stmt, desc in imports:
    print(f"Test: {desc}")
    print(f"Stmt: {stmt}")
    try:
        exec(stmt)
        print("  -> SUCCESS\n")
    except Exception as e:
        print(f"  -> FAILED: {type(e).__name__}: {e}\n")
        traceback.print_exc()
        print()
        break

print("\nAfter these imports, Base.metadata.tables count:", len(Base.metadata.tables))
print("Tables so far:", list(Base.metadata.tables.keys()))
