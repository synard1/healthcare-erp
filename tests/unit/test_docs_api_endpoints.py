#!/usr/bin/env python3
"""
Comprehensive API Endpoint Tester for Healthcare ERP
Based on docs/API_ENDPOINTS.md

Requirements: Requests is installed in the container
Run this script inside the healthcare_erp_api container:
docker exec -it healthcare_erp_api python /app/tests/test_docs_api_endpoints.py
"""

import os
import requests
from jose import jwt
import time
import uuid
import sys

# Configuration
# Since this should run inside the api container, it connects to its own localhost.
# The container runs uvicorn on 0.0.0.0:8000
BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000/api/v1")
SUPABASE_JWT_SECRET = os.environ.get(
    "SUPABASE_JWT_SECRET",
    "gc+Ys8OtbVdBccbPvKLW8t8LxaRasTxW5UdVjWFDtg9LUsYkc3PDhEy60M+qDX+rDWA/UrXCxRCLey0cMxdZgg==",
)


def generate_token(role, email, hospital_id=None, permissions=None, user_id=None):
    if permissions is None:
        permissions = []

    payload = {
        "sub": str(user_id) if user_id else str(uuid.uuid4()),
        "email": email,
        "iat": int(time.time()),
        "exp": int(time.time()) + 3600,
        "hospital_id": str(hospital_id) if hospital_id else None,
        "roles": [role],
        "permissions": permissions,
        "tenant_id": str(hospital_id) if hospital_id else None,
    }
    return jwt.encode(payload, SUPABASE_JWT_SECRET, algorithm="HS256")


def get_headers(token):
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def run_test(name, endpoint, headers, expected_status=[200, 201, 204, 404, 422]):
    # 404/422 is also somewhat acceptable here because we are fetching with dummy params/ids
    # and testing if the endpoint handles it (not a 500 crashes and not 401/403 block).
    full_url = f"{BASE_URL}{endpoint}"
    try:
        response = requests.get(full_url, headers=headers, timeout=10)
        status = response.status_code
        if status in expected_status:
            return {"status": "SUCCESS", "code": status, "url": endpoint, "name": name}
        elif status == 401:
            return {
                "status": "UNAUTHORIZED",
                "code": status,
                "url": endpoint,
                "name": name,
            }
        elif status == 403:
            return {
                "status": "FORBIDDEN",
                "code": status,
                "url": endpoint,
                "name": name,
            }
        elif status == 500:
            error_detail = response.text[:100]
            return {
                "status": f"SERVER ERROR ({error_detail})",
                "code": status,
                "url": endpoint,
                "name": name,
            }
        else:
            return {"status": "FAILED", "code": status, "url": endpoint, "name": name}
    except requests.exceptions.ConnectionError:
        return {"status": "CONNECTION ERROR", "code": 0, "url": endpoint, "name": name}
    except requests.exceptions.Timeout:
        return {"status": "TIMEOUT", "code": 0, "url": endpoint, "name": name}
    except Exception as e:
        return {"status": f"ERROR: {str(e)}", "code": 0, "url": endpoint, "name": name}


def main():
    print("=" * 75)
    print("🏥 HEALTHCARE ERP API COMPREHENSIVE TEST (docs/API_ENDPOINTS.md)")
    print("=" * 75)

    # Generate mock UUID for hospital demo (used for endpoints with dummy params)
    demo_hospital_id = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"  # Superadmin's hospital
    other_hospital_id = (
        "060b7c3d-f9d7-403a-ac7e-75c56a382e1f"  # Different hospital (for RS_ADMIN)
    )
    dummy_item_id = str(uuid.uuid4())

    # Real user IDs from Supabase
    # Superadmin: user_id 6337cbf4-dbac-45bf-8d64-9005ae7010e8, hospital_id 209b7ef8-8ede-43ce-8a9d-ae503ccc20ac
    # Hospital Admin: user_id 95fa22d2-452c-47ca-9af6-cdcf30051e11, hospital_id 060b7c3d-f9d7-403a-ac7e-75c56a382e1f
    superadmin_user_id = "6337cbf4-dbac-45bf-8d64-9005ae7010e8"
    superadmin_hospital_id = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"
    rs_admin_user_id = "95fa22d2-452c-47ca-9af6-cdcf30051e11"
    rs_admin_hospital_id = "060b7c3d-f9d7-403a-ac7e-75c56a382e1f"

    # Wildcard perms to simulate a fully privileged superadmin and hospital_admin
    superadmin_token = generate_token(
        "superadmin",
        "superadmin@test.com",
        hospital_id=superadmin_hospital_id,
        permissions=["*"],
        user_id=superadmin_user_id,
    )
    rs_admin_token = generate_token(
        "hospital_admin",
        "admin@rsharapankita.id",
        hospital_id=rs_admin_hospital_id,
        permissions=["*"],
        user_id=rs_admin_user_id,
    )

    superadmin_headers = get_headers(superadmin_token)
    rs_admin_headers = get_headers(rs_admin_token)

    # List of endpoints based off the Table of Contents in docs/API_ENDPOINTS.md
    endpoints = [
        # Domain: Health, Monitoring, DB & Public Auth
        {
            "name": "Auth SSO Credentials",
            "url": "/auth/sso-credentials/google",
            "role": "all",
        },
        {"name": "Health Basic", "url": "/monitoring/health", "role": "all"},
        {"name": "Health DB Connections", "url": "/database/health", "role": "all"},
        # Domain: Tenants
        {"name": "List Hospitals", "url": "/tenants", "role": "all"},
        {
            "name": "Specific Hospital",
            "url": f"/tenants/{other_hospital_id}",
            "role": "rs_admin",
        },
        # Domain: Users
        {"name": "List Users", "url": "/users", "role": "all"},
        {"name": "Current Profile", "url": "/users/me", "role": "all"},
        {"name": "Export Users", "url": "/users/export", "role": "all"},
        # Domain: RBAC
        {"name": "List Modules", "url": "/rbac/modules", "role": "all"},
        {"name": "List Roles", "url": "/rbac/roles", "role": "all"},
        {"name": "List Permissions", "url": "/rbac/permissions", "role": "all"},
        {"name": "User Menu", "url": "/rbac/menu", "role": "all"},
        {"name": "Product Bundles", "url": "/bundles/bundles", "role": "all"},
        # Domain: Products & Categories
        {"name": "Product Categories", "url": "/products/categories", "role": "all"},
        {"name": "Products", "url": "/products", "role": "all"},
        {"name": "Product Plans", "url": "/products/plans", "role": "all"},
        # Domain: Licenses
        {"name": "Licenses", "url": "/licenses", "role": "all"},
        # Domain: Vendors
        {"name": "Vendors", "url": "/vendors", "role": "all"},
        # Domain: Orders & Carts
        {"name": "Orders", "url": "/orders", "role": "all"},
        {"name": "Shopping Cart", "url": "/carts", "role": "all"},
        # Domain: Invoices & Payments
        {"name": "Invoices", "url": "/invoices", "role": "all"},
        {"name": "Overdue Invoices", "url": "/invoices/overdue", "role": "all"},
        {"name": "Payments", "url": "/payments", "role": "all"},
        # Domain: Patients
        {"name": "Patients", "url": "/patients", "role": "all"},
        {
            "name": "Patient Med History",
            "url": f"/patients/{dummy_item_id}/medical-history",
            "role": "all",
        },
        # Domain: Staff & Departments
        {"name": "Staff", "url": "/staff", "role": "all"},
        {"name": "Departments", "url": "/departments", "role": "all"},
        # Domain: Rooms & Tariffs
        {"name": "Rooms", "url": "/rooms", "role": "all"},
        {"name": "Tariffs", "url": "/tariffs", "role": "all"},
        # Domain: Attendance & Shifts
        {"name": "Attendance", "url": "/attendance", "role": "all"},
        {"name": "Shifts", "url": "/shifts", "role": "all"},
        # Domain: Integration
        {"name": "API Keys", "url": "/integration/api-keys", "role": "all"},
        {
            "name": "Webhook Configs",
            "url": "/integration/webhook/configs",
            "role": "all",
        },
        # Domain: Inventory Proxy
        {"name": "Inventory Proxy Health", "url": "/inventory/health", "role": "all"},
        {"name": "Inventory Models", "url": "/inventory/items", "role": "all"},
        # Domain: Admin / Dashboard (Roles Specifics)
        {
            "name": "Superadmin KPI",
            "url": "/admin/dashboard/metrics",
            "role": "superadmin",
        },
        {"name": "Activity Logs", "url": "/admin/activity-logs", "role": "superadmin"},
        {
            "name": "RS Admin KPI",
            "url": "/admin/hospital-admin/dashboard/metrics",
            "role": "rs_admin",
        },
    ]

    results = []

    print("\n[1] Testing with SUPERADMIN Token (Global Context)")
    print("-" * 75)
    for ep in endpoints:
        if ep["role"] in ["all", "superadmin"]:
            res = run_test(ep["name"], ep["url"], superadmin_headers)
            print(
                f"[{res['code']:>3}] {res['status']:<22} | {ep['name']:<25} | {ep['url']}"
            )
            results.append({"role": "superadmin", **res})

    print("\n[2] Testing with DEMO RS ADMIN Token (Scoped to Tenant UUID)")
    print("-" * 75)
    for ep in endpoints:
        if ep["role"] in ["all", "rs_admin"]:
            res = run_test(ep["name"], ep["url"], rs_admin_headers)
            print(
                f"[{res['code']:>3}] {res['status']:<22} | {ep['name']:<25} | {ep['url']}"
            )
            results.append({"role": "rs_admin", **res})

    print("\n" + "=" * 75)
    print("📊 TEST SUMMARY")
    print("=" * 75)

    success_count = sum(1 for r in results if r["status"] == "SUCCESS")
    warning_count = sum(
        1 for r in results if r["status"] in ["UNAUTHORIZED", "FORBIDDEN"]
    )
    error_count = sum(
        1
        for r in results
        if r["status"] not in ["SUCCESS", "UNAUTHORIZED", "FORBIDDEN"]
    )

    print(f"Total endpoints verified : {len(results)}")
    print(
        f"✅ SUCCESS & ALLOWED     : {success_count} (200 OK, 404/422 Data Not Found)"
    )
    print(f"⚠️  WARNING (Auth/Perms)  : {warning_count}")
    print(f"❌ FAILURES (50x/Conn)   : {error_count}")

    if warning_count > 0 or error_count > 0:
        print("\n🔍 ISSUES FOUND:")
        for r in results:
            if r["status"] != "SUCCESS":
                print(
                    f" [{r['role'].upper():<11}] {r['name']:<25} : HTTP {r['code']:>3} - {r['status']}"
                )

    if error_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
