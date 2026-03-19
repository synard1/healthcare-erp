#!/usr/bin/env python3
"""
Comprehensive 1-on-1 test for ALL hospital admin endpoints.
Categorize issues: Permission, Auth, Database, or Other.
"""
import sys
import os
from itertools import chain

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

script_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(script_dir, 'backend')
sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from app.main import app
from jose import jwt
from datetime import datetime, timezone, timedelta
from app.core.config import settings

# Read fresh admin token
token_path = os.path.join(script_dir, 'test_token_admin_fresh.txt')
if not os.path.exists(token_path):
    token_path = os.path.join(script_dir, 'test_token_admin.txt')

with open(token_path, 'r') as f:
    admin_token = f.read().strip()

admin_headers = {"Authorization": f"Bearer {admin_token}"}
HOSPITAL_ID = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"

print("="*80)
print("COMPREHENSIVE HOSPITAL ADMIN ENDPOINT TEST (1-ON-1)")
print("="*80)
print(f"\nToken: {admin_token[:50]}...")
print(f"Hospital ID: {HOSPITAL_ID}")
print(f"\nTesting ALL endpoints used by RS Admin...\n")

client = TestClient(app)

# Comprehensive endpoint list based on frontend usage and router definitions
test_cases = [
    # === AUTHENTICATION & USER ===
    ("GET /api/v1/auth/me", "GET", "/api/v1/auth/me", None, "Should return user profile"),

    # === TENANTS ===
    ("GET /api/v1/tenants/{hospital_id}", "GET", f"/api/v1/tenants/{HOSPITAL_ID}", None, "Hospital admin can view own hospital"),
    ("GET /api/v1/tenants/ (list)", "GET", "/api/v1/tenants/", None, "Should list hospitals (with filter)"),

    # === DEPARTMENTS ===
    ("GET /api/v1/departments/", "GET", "/api/v1/departments/", {"hospital_id": HOSPITAL_ID}, "List departments"),
    ("POST /api/v1/departments/ (dry)", "POST", "/api/v1/departments/", {"hospital_id": HOSPITAL_ID, "name": "Test Dept", "code": "TEST001"}, "Create department"),

    # === PATIENTS ===
    ("GET /api/v1/patients/", "GET", "/api/v1/patients/", {"hospital_id": HOSPITAL_ID}, "List patients"),

    # === STAFF ===
    ("GET /api/v1/staff/", "GET", "/api/v1/staff/", {"hospital_id": HOSPITAL_ID}, "List staff"),

    # === ROOMS ===
    ("GET /api/v1/rooms/", "GET", "/api/v1/rooms/", {"hospital_id": HOSPITAL_ID}, "List rooms"),

    # === TARIFFS ===
    ("GET /api/v1/tariffs/", "GET", "/api/v1/tariffs/", {"hospital_id": HOSPITAL_ID}, "List tariffs"),

    # === ATTENDANCE ===
    ("GET /api/v1/attendance/", "GET", "/api/v1/attendance/", {"hospital_id": HOSPITAL_ID}, "List attendance"),

    # === SHIFTS ===
    ("GET /api/v1/shifts/", "GET", "/api/v1/shifts/", None, "List shifts (global)"),

    # === PRODUCTS / INVENTORY ===
    ("GET /api/v1/products/", "GET", "/api/v1/products/", None, "List products"),
    ("GET /api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/hierarchy", "GET", "/api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/hierarchy", None, "Product hierarchy"),
    ("GET /api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/plans", "GET", "/api/v1/products/e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c/plans", None, "Product plans"),

    # === RBAC / MENU ===
    ("GET /api/v1/menu", "GET", "/api/v1/menu", None, "Dynamic menu (correct path)"),
    ("GET /api/v1/rbac/menu (wrong)", "GET", "/api/v1/rbac/menu", None, "Should be 404 if using correct routing"),

    # === SUBSCRIPTIONS ===
    ("GET /api/v1/subscriptions/", "GET", "/api/v1/subscriptions/", {"hospital_id": HOSPITAL_ID}, "List subscriptions"),
]

# Track results by category
results = {
    "success": [],
    "forbidden": [],
    "unauthorized": [],
    "not_found": [],
    "server_error": [],
    "other": []
}

print("="*80)
print("RUNNING TESTS...")
print("="*80)

for idx, (name, method, path, params, description) in enumerate(test_cases, 1):
    print(f"\n[{idx:2d}] {name}")
    print(f"  Description: {description}")
    print(f"  {method} {path}")
    if params:
        print(f"  Params: {params}")

    try:
        if method == 'GET':
            response = client.get(path, params=params, headers=admin_headers)
        elif method == 'POST':
            response = client.post(path, json=params, headers=admin_headers)
        elif method == 'PATCH':
            response = client.patch(path, json=params, headers=admin_headers)
        elif method == 'DELETE':
            response = client.delete(path, headers=admin_headers)
        else:
            print(f"  ⚠️  Skipped (method {method} not handled)")
            continue

        status = response.status_code
        print(f"  Status: {status}")

        # Categorize result
        if status == 200:
            try:
                data = response.json()
                if isinstance(data, list):
                    print(f"  ✅ Success: {len(data)} items")
                elif isinstance(data, dict):
                    if 'name' in data:
                        print(f"  ✅ Success: {data.get('name')}")
                    elif 'total' in data:
                        print(f"  ✅ Success: total={data.get('total')}")
                    else:
                        print(f"  ✅ Success")
                else:
                    print(f"  ✅ Success")
            except:
                print(f"  ✅ Success (non-JSON response)")
            results["success"].append(name)
        elif status == 403:
            try:
                detail = response.json().get('detail', 'No detail')
                print(f"  ❌ Forbidden: {detail}")
            except:
                print(f"  ❌ Forbidden")
            results["forbidden"].append(name)
        elif status == 401:
            try:
                detail = response.json().get('detail', 'No detail')
                print(f"  ❌ Unauthorized: {detail}")
            except:
                print(f"  ❌ Unauthorized")
            results["unauthorized"].append(name)
        elif status == 404:
            print(f"  ❌ Not Found")
            results["not_found"].append(name)
        elif status >= 500:
            try:
                detail = response.text[:150] if response.text else "No body"
                print(f"  ❌ Server Error ({status}): {detail}")
            except:
                print(f"  ❌ Server Error ({status})")
            results["server_error"].append(name)
        else:
            print(f"  ⚠️  Unexpected status {status}")
            try:
                print(f"     Response: {response.text[:100]}")
            except:
                pass
            results["other"].append((name, status))

    except Exception as e:
        print(f"  ❌ Exception: {str(e)[:100]}")
        results["other"].append((name, f"Exception: {str(e)[:50]}"))

# ========== SUMMARY ==========
print("\n" + "="*80)
print("TEST SUMMARY")
print("="*80)

total = len(test_cases)
success_count = len(results["success"])
forbidden_count = len(results["forbidden"])
unauthorized_count = len(results["unauthorized"])
not_found_count = len(results["not_found"])
server_error_count = len(results["server_error"])
other_count = len(results["other"])

print(f"\nTotal endpoints tested: {total}")
print(f"  ✅ Successful (200):            {success_count}")
print(f"  ❌ Forbidden (403):             {forbidden_count}")
print(f"  ❌ Unauthorized (401):          {unauthorized_count}")
print(f"  ❌ Not Found (404):             {not_found_count}")
print(f"  ❌ Server Error (5xx):          {server_error_count}")
print(f"  ⚠️  Other issues:               {other_count}")

if forbidden_count > 0:
    print("\n--- Forbidden Endpoints (Missing Permissions?) ---")
    for name in results["forbidden"]:
        print(f"  • {name}")

if unauthorized_count > 0:
    print("\n--- Unauthorized Endpoints (Auth Issues) ---")
    for name in results["unauthorized"]:
        print(f"  • {name}")

if not_found_count > 0:
    print("\n--- Not Found Endpoints (Route Missing) ---")
    for name in results["not_found"]:
        print(f"  • {name}")

if server_error_count > 0:
    print("\n--- Server Error Endpoints (DB/Config Issues) ---")
    for name in results["server_error"]:
        print(f"  • {name}")

if other_count > 0:
    print("\n--- Other Issues ---")
    for name, status in results["other"]:
        print(f"  • {name}: {status}")

print("\n" + "="*80)
print("ANALYSIS & RECOMMENDATIONS")
print("="*80)

# Analyze patterns
print("\n1. PERMISSION ISSUES (403 Forbidden)")
print("   Causes:")
print("   - RequirePermissions dependency blocks access")
print("   - hospital_admin bypass may not be active in loaded code")
print("   - Endpoint uses custom permission check (e.g., require_hospitals_permission)")
print("\n2. AUTHENTICATION ISSUES (401 Unauthorized)")
print("   Causes:")
print("   - Token expired or invalid")
print("   - JWT decode failed (signature, secret mismatch)")
print("   - get_current_user_payload failing to extract roles")
print("\n3. DATABASE/CONNECTION ISSUES (5xx Server Errors)")
print("   Causes:")
print("   - PostgreSQL not running")
print("   - SQLAlchemy mapper configuration errors (circular imports)")
print("   - Connection refused (WinError 1225)")
print("\n4. ROUTING ISSUES (404 Not Found)")
print("   Causes:")
print("   - Router not included in main.py")
print("   - Wrong path (e.g., /rbac/menu vs /menu)")
print("   - Typos in endpoint URL")

print("\n" + "="*80)
print("ACTION ITEMS TO FIX ALL ISSUES")
print("="*80)

print("""
Step 1: RESTART BACKEND SERVER
───────────────────────────────────
Kode terbaru (hospital_admin bypass, model imports) belum terload.
Restart server agar perubahan diterapkan.

Step 2: START POSTGRESQL
───────────────────────────────────
Many endpoints use direct SQLAlchemy. Start Docker container:
  docker start hospital-erp-postgres
  # atau
  docker-compose up postgres

Step 3: VERIFY HOSPITAL_ADMIN BYPASS
───────────────────────────────────
Pastikan kode di backend/app/domain/rbac/dependencies.py memiliki:

  if "hospital_admin" in user_roles:
      logger.debug(f"User {user_id} is hospital_admin, bypassing permission check")
      return True

Ini harus di-place SEBELUM database permission lookup (sudah dilakukan).

Step 4: CHECK MODEL IMPORTS
───────────────────────────────────
Pastikan semua model yang mereference Hospital sudah import Hospital explicitly:
  - departments/models.py ✓
  - rooms/models.py ✓
  - staff/models.py ✓
  - patients/models.py ✓
  - tariffs/models.py ✓
  - tenants/models.py ✓
  - products/models.py ✓
  - rbac/models.py ✓

Step 5: FRONTEND ROUTE CORRECTION
───────────────────────────────────
Ubah endpoint menu dari:
  ❌ GET /api/v1/rbac/menu
  ✅ GET /api/v1/menu

Step 6: REGENERATE FRESH TOKENS
───────────────────────────────────
Token lama mungkin sudah expired. Gunakan:
  python generate_test_tokens.py
dan gunakan test_token_admin_fresh.txt

Setelah semua step di atas, test kembali:
  python test_supabase_endpoints.py

Expected: ALL endpoints should work for hospital admin.
""")

print("="*80)
print("END OF REPORT")
print("="*80)
print()
