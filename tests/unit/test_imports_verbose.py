#!/usr/bin/env python3
"""Check each import individually with full traceback"""

import sys
import os
import traceback

os.chdir(os.path.dirname(os.path.abspath(__file__)))

imports = [
    "from app.domain.tenants.models import Hospital",
    "from app.domain.users.models import User",
    "from app.domain.rbac.models import Role, Permission, Module",
    "from app.domain.rbac.models import HospitalSubscription, HospitalAddon, HospitalFeatureOverride",
    "from app.domain.rbac.models import ProductModule",
    "from app.domain.products.models import Category, Item, Product, SubModule, Feature",
    "from app.domain.departments.models import Department",
    "from app.domain.patients.models import Patient",
    "from app.domain.staff.models import Staff",
    "from app.domain.rooms.models import Room",
    "from app.domain.tariffs.models import Tariff",
    "from app.domain.rbac.models import ProductPlan, ProductPlanModule, ProductBundle, ProductBundleItem",
]

for stmt in imports:
    print(f"\nExecuting: {stmt}")
    try:
        exec(stmt)
        print("  -> SUCCESS")
    except Exception as e:
        print(f"  -> FAILED: {e}")
        traceback.print_exc()

print("\n" + "=" * 80)
print("Now importing app.database (the actual module):")
print("-" * 80)
try:
    import app.database
    print("app.database imported OK")
except Exception as e:
    print(f"Failed: {e}")
    traceback.print_exc()

print("\nChecking Base.metadata.tables count:", len(__import__('app.core.database').Base.metadata.tables))
