#!/usr/bin/env python3
"""
Comprehensive test for all Hospital Admin endpoints
Tests each endpoint systematically and generates a detailed report
"""

import os
import sys
import time
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from jose import jwt
from dotenv import load_dotenv

# Load environment
os.chdir(os.path.dirname(os.path.abspath(__file__)))
load_dotenv()

from app.main import app

# Configuration
HOSPITAL_ID = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"
USER_ID = "95fa22d2-452c-47ca-9af6-cdcf30051e11"
JWT_SECRET = os.getenv('SUPABASE_JWT_SECRET')

if not JWT_SECRET:
    print("ERROR: SUPABASE_JWT_SECRET not found in environment")
    sys.exit(1)

# Generate fresh token with hospital_admin role
now = datetime.now(timezone.utc)
payload = {
    "sub": USER_ID,
    "email": "admin@rsharapankita.id",
    "hospital_id": HOSPITAL_ID,
    "roles": ["hospital_admin"],
    "permissions": [],  # hospital_admin bypasses permission checks
    "iat": int(now.timestamp()),
    "exp": int((now + timedelta(hours=24)).timestamp()),
}
TOKEN = f"Bearer {jwt.encode(payload, JWT_SECRET, algorithm='HS256')}"
HEADERS = {"Authorization": TOKEN, "Content-Type": "application/json"}

# All endpoints used by Hospital Admin based on frontend code analysis
test_cases = [
    # === AUTHENTICATION ===
    {
        "category": "Authentication",
        "endpoint": "/api/v1/auth/me",
        "method": "GET",
        "description": "Get current user profile",
        "expected_status": 200,
    },

    # === TENANTS / HOSPITALS ===
    {
        "category": "Tenants",
        "endpoint": "/api/v1/tenants/",
        "method": "GET",
        "description": "List hospitals (all tenants)",
        "expected_status": 200,
    },
    {
        "category": "Tenants",
        "endpoint": f"/api/v1/tenants/{HOSPITAL_ID}",
        "method": "GET",
        "description": "Get specific hospital details",
        "expected_status": 200,
    },

    # === DEPARTMENTS ===
    {
        "category": "Departments",
        "endpoint": "/api/v1/departments/",
        "method": "GET",
        "description": "List all departments (filtered by hospital_id)",
        "params": {"hospital_id": HOSPITAL_ID},
        "expected_status": 200,
    },

    # === PATIENTS ===
    {
        "category": "Patients",
        "endpoint": "/api/v1/patients/",
        "method": "GET",
        "description": "List all patients (filtered by hospital_id)",
        "params": {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 100},
        "expected_status": 200,
    },

    # === STAFF ===
    {
        "category": "Staff",
        "endpoint": "/api/v1/staff/",
        "method": "GET",
        "description": "List all staff (filtered by hospital_id)",
        "params": {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 100},
        "expected_status": 200,
    },

    # === ROOMS ===
    {
        "category": "Rooms",
        "endpoint": "/api/v1/rooms/",
        "method": "GET",
        "description": "List all rooms (filtered by hospital_id)",
        "params": {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 100},
        "expected_status": 200,
    },

    # === TARIFFS ===
    {
        "category": "Tariffs",
        "endpoint": "/api/v1/tariffs/",
        "method": "GET",
        "description": "List all tariffs (filtered by hospital_id)",
        "params": {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 100},
        "expected_status": 200,
    },

    # === ATTENDANCE ===
    {
        "category": "Attendance",
        "endpoint": "/api/v1/attendance/staff/{staff_id}/attendance",
        "method": "GET",
        "description": "Get staff attendance (requires staff_id, test with placeholder)",
        "expected_status": 200,  # May be 404 if no data, but shouldn't be 403
        "note": "Needs actual staff_id from staff list",
    },

    # === SHIFTS ===
    {
        "category": "Shifts",
        "endpoint": "/api/v1/shifts/",
        "method": "GET",
        "description": "List all shifts",
        "expected_status": 200,
    },

    # === PRODUCTS & MODULES (RBAC/Master Data) ===
    {
        "category": "Products",
        "endpoint": "/api/v1/products/",
        "method": "GET",
        "description": "List all products/modules",
        "expected_status": 200,
    },
    {
        "category": "Products",
        "endpoint": "/api/v1/hierarchy/",
        "method": "GET",
        "description": "Get full hierarchy (products/modules/submodules/features)",
        "params": {"hospital_id": HOSPITAL_ID},
        "expected_status": 200,
    },
    {
        "category": "Products",
        "endpoint": "/api/v1/plans/",
        "method": "GET",
        "description": "List product plans/tiers",
        "expected_status": 200,
    },

    # === MENU (Dynamic Menu System) ===
    {
        "category": "Menu",
        "endpoint": "/api/v1/menu/",
        "method": "GET",
        "description": "Get dynamic menu based on user permissions",
        "expected_status": 200,
    },

    # === RBAC ENDPOINTS (Hospital Admin may need these for management) ===
    {
        "category": "RBAC",
        "endpoint": "/api/v1/rbac/permissions",
        "method": "GET",
        "description": "List all permissions (if hospital admin can view)",
        "expected_status": 200,  # Should work with hospital_admin bypass
    },

    # === AI ENDPOINTS ===
    {
        "category": "AI",
        "endpoint": "/api/v1/ai/health",
        "method": "GET",
        "description": "AI service health check",
        "expected_status": 200,
    },
]


def test_endpoint(client, test_case):
    """Test a single endpoint and return result dict"""
    endpoint = test_case["endpoint"]
    method = test_case["method"]
    params = test_case.get("params", {})

    # Build full URL with query params if any
    url = endpoint
    if params:
        param_str = "&".join([f"{k}={v}" for k, v in params.items()])
        url = f"{endpoint}?{param_str}"

    try:
        if method == "GET":
            response = client.get(endpoint, params=params, headers=HEADERS)
        elif method == "POST":
            response = client.post(endpoint, json=test_case.get("data", {}), headers=HEADERS)
        elif method == "PUT":
            response = client.put(endpoint, json=test_case.get("data", {}), headers=HEADERS)
        elif method == "PATCH":
            response = client.patch(endpoint, json=test_case.get("data", {}), headers=HEADERS)
        elif method == "DELETE":
            response = client.delete(endpoint, headers=HEADERS)
        else:
            return {
                "endpoint": endpoint,
                "method": method,
                "status": "ERROR",
                "status_code": None,
                "error": f"Unknown method {method}",
                "response": None,
            }

        status_code = response.status_code
        success = status_code == test_case["expected_status"]

        # Try to parse JSON response
        try:
            response_data = response.json()
            response_preview = str(response_data)[:200] if response_data else ""
        except:
            response_preview = response.text[:200] if response.text else ""

        return {
            "endpoint": endpoint,
            "method": method,
            "status": "SUCCESS" if success else "FAILED",
            "status_code": status_code,
            "expected_status": test_case["expected_status"],
            "response": response_preview,
            "error": None if success else f"Expected {test_case['expected_status']}, got {status_code}",
        }

    except Exception as e:
        return {
            "endpoint": endpoint,
            "method": method,
            "status": "ERROR",
            "status_code": None,
            "error": str(e),
            "response": None,
        }


def main():
    print("=" * 80)
    print("COMPREHENSIVE HOSPITAL ADMIN ENDPOINT TEST")
    print("=" * 80)
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print(f"Token roles: hospital_admin")
    print(f"Token hospital_id: {HOSPITAL_ID}")
    print("=" * 80)
    print()

    client = TestClient(app, raise_server_exceptions=False)

    results = []
    category_results = {}

    for i, test_case in enumerate(test_cases, 1):
        category = test_case["category"]
        endpoint = test_case["endpoint"]
        method = test_case["method"]

        print(f"[{i:02d}/{len(test_cases):02d}] {category} | {method} {endpoint}")
        if "note" in test_case:
            print(f"       Note: {test_case['note']}")

        result = test_endpoint(client, test_case)

        # Store by category
        if category not in category_results:
            category_results[category] = {"success": 0, "failed": 0, "errors": 0}

        if result["status"] == "SUCCESS":
            category_results[category]["success"] += 1
            print(f"       [OK] SUCCESS (status {result['status_code']})")
        elif result["status"] == "FAILED":
            category_results[category]["failed"] += 1
            print(f"       [FAIL] FAILED: {result['error']}")
            if result.get("response"):
                print(f"         Response: {result['response'][:100]}...")
        else:  # ERROR
            category_results[category]["errors"] += 1
            print(f"       [ERROR] ERROR: {result['error']}")

        results.append({**test_case, **result})
        print()

    # ==================== SUMMARY ====================
    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)

    total_tests = len(results)
    success_count = sum(1 for r in results if r["status"] == "SUCCESS")
    failed_count = sum(1 for r in results if r["status"] == "FAILED")
    error_count = sum(1 for r in results if r["status"] == "ERROR")

    print(f"\nTotal endpoints tested: {total_tests}")
    print(f"  [OK] SUCCESSFUL: {success_count}")
    print(f"  [FAIL] FAILED:     {failed_count}")
    print(f"  [ERROR] ERRORS:     {error_count}")
    print(f"  Success rate: {success_count/total_tests*100:.1f}%")
    print()

    # By category
    print("-" * 80)
    print("BY CATEGORY:")
    print("-" * 80)
    for category, counts in category_results.items():
        total = counts["success"] + counts["failed"] + counts["errors"]
        pct = (counts["success"] / total * 100) if total > 0 else 0
        print(f"  {category:20s} | [OK] {counts['success']:2d} | [FAIL] {counts['failed']:2d} | [?] {counts['errors']:2d} | {pct:5.1f}%")

    # Failed endpoints details
    if failed_count > 0 or error_count > 0:
        print()
        print("-" * 80)
        print("FAILED/ERROR ENDPOINTS:")
        print("-" * 80)
        for r in results:
            if r["status"] in ("FAILED", "ERROR"):
                print(f"\n{r['method']} {r['endpoint']}")
                print(f"  Category: {r['category']}")
                print(f"  Status: {r['status']} (code: {r.get('status_code', 'N/A')})")
                print(f"  Expected: {r.get('expected_status', 'N/A')}")
                if r.get("error"):
                    print(f"  Error: {r['error']}")
                if r.get("response"):
                    print(f"  Response: {r['response'][:150]}...")

    # ==================== ANALYSIS ====================
    print()
    print("=" * 80)
    print("ANALYSIS & RECOMMENDATIONS")
    print("=" * 80)

    # Check patterns
    all_success = success_count == total_tests

    if all_success:
        print("\n[SUCCESS] ALL ENDPOINTS WORKING CORRECTLY!")
        print("   Hospital admin can access all required endpoints.")
    else:
        # Identify infrastructure vs code issues
        db_connection_errors = sum(1 for r in results if r.get("status_code") == 500 and "connection" in r.get("response", "").lower())
        sqlalchemy_mapper_errors = sum(1 for r in results if r.get("status_code") == 500 and "mapper" in r.get("response", "").lower())
        auth_errors = sum(1 for r in results if r.get("status_code") == 401 or r.get("status_code") == 403)

        print(f"\n[ANALYSIS] ROOT CAUSE ANALYSIS:")

        if db_connection_errors > 0:
            print(f"   [ISSUE] PostgreSQL database not running or connection refused")
            print(f"   [AFFECTED] {db_connection_errors} endpoint(s)")
            print(f"   [SOLUTION] Start PostgreSQL container")
            print(f"      Command: docker start hospital-erp-postgres")
            print(f"                 OR docker-compose up postgres")
            print()

        if sqlalchemy_mapper_errors > 0:
            print(f"   [ISSUE] SQLAlchemy mapper configuration error (circular imports)")
            print(f"   [AFFECTED] {sqlalchemy_mapper_errors} endpoint(s)")
            print(f"   [SOLUTION] Ensure all models use string-based relationships")
            print(f"                and imports are centralized in app/database.py")
            print()

        if auth_errors > 0:
            print(f"   [ISSUE] Authorization/permission failures")
            print(f"   [AFFECTED] {auth_errors} endpoint(s)")
            print(f"   [SOLUTION] Verify hospital_admin bypass in RequirePermissions")
            print()

        # Check specific endpoints
        print("\n[ISSUES] ENDPOINT-SPECIFIC ISSUES:")
        for r in results:
            if r["status"] != "SUCCESS":
                endpoint_short = r["endpoint"].split("/")[-2:]  # Last two parts
                print(f"   • {'/'.join(endpoint_short)}: {r['status']} (HTTP {r.get('status_code', 'ERR')})")

    print()
    print("=" * 80)
    print("RECOMMENDATIONS:")
    print("=" * 80)
    print()
    print("1. Start PostgreSQL container if not running")
    print("   $ docker start hospital-erp-postgres")
    print()
    print("2. Verify database migrations are up-to-date")
    print("   $ alembic upgrade head")
    print()
    print("3. Check that hospital_admin bypass is active in:")
    print("   - backend/app/domain/rbac/dependencies.py (RequirePermissions)")
    print()
    print("4. Update frontend menu endpoint if needed:")
    print("   - Change from /api/v1/rbac/menu to /api/v1/menu/")
    print()
    print("5. For attendance endpoint: Needs actual staff_id parameter")
    print("   - Fetch staff list first, then test with valid staff_id")
    print()
    print("=" * 80)
    print(f"Test completed at: {datetime.now(timezone.utc).isoformat()}")
    print("=" * 80)


if __name__ == "__main__":
    main()
