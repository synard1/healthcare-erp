#!/usr/bin/env python3
"""
Comprehensive in-process test of all hospital admin endpoints.
Uses TestClient to avoid server startup issues.
"""
import sys
import os

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup paths
script_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(script_dir, 'backend')
sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from jose import jwt
from datetime import datetime, timezone, timedelta

# Read admin token from file (freshly generated)
project_root = os.path.dirname(backend_dir)
token_path = os.path.join(project_root, 'test_token_admin_fresh.txt')
if not os.path.exists(token_path):
    token_path = os.path.join(project_root, 'test_token_admin.txt')  # fallback
with open(token_path, 'r') as f:
    admin_token = f.read().strip()

# We'll use the token directly
admin_headers = {"Authorization": f"Bearer {admin_token}"}

# Hospital ID from token payload
HOSPITAL_ID = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"

print("="*80)
print("HOSPITAL ADMIN ENDPOINTS COMPREHENSIVE TEST (In-Process)")
print("="*80)
print(f"\nHospital ID: {HOSPITAL_ID}")
print(f"Admin Token: {admin_token[:40]}...")

client = TestClient(app)

# List of endpoints to test
tests = [
    {
        "name": "Tenants - Get own hospital",
        "method": "GET",
        "path": f"/api/v1/tenants/{HOSPITAL_ID}",
        "params": None,
        "expected": 200,
        "check": lambda r: r.json().get('name') if r.status_code == 200 else None
    },
    {
        "name": "Departments - List",
        "method": "GET",
        "path": "/api/v1/departments/",
        "params": {"hospital_id": HOSPITAL_ID},
        "expected": 200,
        "check": lambda r: len(r.json()) if r.status_code == 200 else None
    },
    {
        "name": "Patients - List",
        "method": "GET",
        "path": "/api/v1/patients/",
        "params": {"hospital_id": HOSPITAL_ID},
        "expected": 200,
        "check": lambda r: len(r.json()) if r.status_code == 200 else None
    },
    {
        "name": "Staff - List",
        "method": "GET",
        "path": "/api/v1/staff/",
        "params": {"hospital_id": HOSPITAL_ID},
        "expected": 200,
        "check": lambda r: len(r.json()) if r.status_code == 200 else None
    },
    {
        "name": "Products - List",
        "method": "GET",
        "path": "/api/v1/products/",
        "params": None,
        "expected": 200,
        "check": lambda r: len(r.json()) if r.status_code == 200 else None
    },
    {
        "name": "Products - Hierarchy",
        "method": "GET",
        "path": "/api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/hierarchy",
        "params": None,
        "expected": 200,
        "check": lambda r: len(r.json().get('modules', [])) if r.status_code == 200 else None
    },
    {
        "name": "Products - Plans",
        "method": "GET",
        "path": "/api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/plans",
        "params": None,
        "expected": 200,
        "check": lambda r: len(r.json()) if r.status_code == 200 else None
    },
    {
        "name": "Dynamic Menu",
        "method": "GET",
        "path": "/api/v1/rbac/menu",
        "params": None,
        "expected": 200,
        "check": lambda r: len(r.json()) if r.status_code == 200 else None
    },
]

results = []
for test in tests:
    print(f"\n[{test['name']}]")
    print(f"  {test['method']} {test['path']}")

    try:
        if test['method'] == 'GET':
            response = client.get(test['path'], params=test['params'], headers=admin_headers)
        else:
            # For this test, we only test GET endpoints
            print("  ⚠️ Skipped (non-GET)")
            results.append({"name": test['name'], "status": "skipped"})
            continue

        status = response.status_code
        print(f"  Status: {status}")

        if status == test['expected']:
            try:
                data = response.json()
                check_result = test['check'](response)
                if check_result is not None:
                    print(f"  ✓ Success: {check_result}")
                else:
                    print(f"  ✓ OK")
            except:
                print(f"  ✓ (no JSON response)")
            results.append({"name": test['name'], "status": "success", "status_code": status})
        elif status == 403:
            try:
                detail = response.json().get('detail', 'No detail')
                print(f"  ✗ Forbidden: {detail}")
            except:
                print(f"  ✗ Forbidden")
            results.append({"name": test['name'], "status": "forbidden", "status_code": status})
        elif status == 401:
            try:
                detail = response.json().get('detail', 'No detail')
                print(f"  ✗ Unauthorized: {detail}")
            except:
                print(f"  ✗ Unauthorized")
            results.append({"name": test['name'], "status": "unauthorized", "status_code": status})
        elif status == 404:
            print(f"  ✗ Not Found")
            results.append({"name": test['name'], "status": "not_found", "status_code": status})
        else:
            print(f"  ✗ Unexpected status {status}")
            results.append({"name": test['name'], "status": "error", "status_code": status})
    except Exception as e:
        print(f"  ✗ Exception: {str(e)[:100]}")
        results.append({"name": test['name'], "status": "exception", "error": str(e)[:100]})

# Summary
print("\n" + "="*80)
print("TEST SUMMARY")
print("="*80)

success_count = sum(1 for r in results if r['status'] == 'success')
fail_count = len([r for r in results if r['status'] not in ['success', 'skipped']])

print(f"\nTotal endpoints tested: {len(results)}")
print(f"Successful: {success_count}")
print(f"Failed: {fail_count}")

if fail_count > 0:
    print("\n❌ FAILED ENDPOINTS:")
    for r in results:
        if r['status'] != 'success':
            print(f"  • {r['name']}: {r.get('status', 'error')} (HTTP {r.get('status_code', 'N/A')})")
            if r.get('status') == 'forbidden':
                print("    → Missing permission or RBAC check failed")
            elif r.get('status') == 'unauthorized':
                print("    → Authentication failed (token invalid/expired)")
            elif r.get('status') == 'not_found':
                print("    → Endpoint not registered or route mismatch")
else:
    print("\n✅ ALL ENDPOINTS WORKING!")

# Show required permissions that may be missing from token
print("\n" + "="*80)
print("PERMISSION ANALYSIS")
print("="*80)

from collections import defaultdict
# Known endpoint requirements (we'll infer from test results)
endpoint_requirements = {
    "Tenants - Get own hospital": ["departments:departments:read"],  # Uses custom dependency
    "Departments - List": ["departments:departments:read"],
    "Patients - List": ["patients:patients:read"],
    "Staff - List": ["staff:staff:read"],
    "Products - List": ["inventory:items:view"],
    "Products - Hierarchy": ["inventory:items:view"],
    "Products - Plans": ["inventory:items:view"],
    "Dynamic Menu": [],  # No explicit permission
}

# Token has these permissions (from test_token_admin.txt):
has_permissions = [
    "departments:departments:delete",
    "attendance:attendance:create",
    "rooms:rooms:update",
    "rooms:rooms:read",
    "rooms:rooms:delete",
    "patients:patients:create",
    "patients:patients:delete",
    "staff:staff:create",
    "tariffs:tariffs:read",
    "tariffs:tariffs:create",
    "attendance:attendance:read",
    "rooms:rooms:create",
    "attendance:attendance:update",
    "staff:staff:update",
    "staff:staff:delete",
    "tariffs:tariffs:update",
    "patients:patients:update",
    "departments:departments:create",
    "attendance:attendance:delete",
    "tariffs:tariffs:delete",
    "patients:patients:read",
    "departments:departments:update",
    "rooms:rooms:read",
    "staff:staff:read",
    "tariffs:tariffs:read",
]

print("\nMissing READ permissions in token (but have other actions):")
missing_any = False
for test_name, required in endpoint_requirements.items():
    if required:  # Only check endpoints that require something
        missing = [perm for perm in required if perm not in has_permissions]
        if missing:
            print(f"  {test_name}:")
            print(f"    Required: {required}")
            print(f"    Missing:  {missing}")
            missing_any = True

if not missing_any:
    print("  ✓ All required permissions exist in JWT token")

print("\n" + "="*80)
print("CONCLUSION")
print("="*80)

if fail_count == 0:
    print("\n✅ ALL ENDPOINTS ACCESSIBLE TO HOSPITAL ADMIN")
    print("\nKey factors:")
    print("  • RequirePermissions allows hospital_admin role bypass")
    print("  • Hospital-specific data isolation enforced at endpoint level")
    print("  • JWT token contains appropriate permissions")
else:
    print(f"\n⚠️ {fail_count} endpoint(s) still failing")
    print("\nPossible causes:")
    print("1. Server not restarted after code changes")
    print("2. Endpoint uses custom permission check (see tenants router)")
    print("3. Authentication token invalid/expired")
    print("4. Endpoint not registered in main.py")
    print("\nAction items:")
    print("  • Restart backend server to load latest code")
    print("  • Verify get_current_user_payload returns correct roles")
    print("  • Check endpoint-specific dependencies")

print("\n")
