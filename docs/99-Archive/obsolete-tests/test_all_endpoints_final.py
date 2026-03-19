#!/usr/bin/env python3
"""Final comprehensive test after all fixes"""

import os
import sys
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from jose import jwt
from dotenv import load_dotenv

os.chdir(os.path.dirname(os.path.abspath(__file__)))
load_dotenv()

from app.main import app

HOSPITAL_ID = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"
USER_ID = "95fa22d2-452c-47ca-9af6-cdcf30051e11"
JWT_SECRET = os.getenv('SUPABASE_JWT_SECRET')

if not JWT_SECRET:
    print("ERROR: SUPABASE_JWT_SECRET not set")
    sys.exit(1)

now = datetime.now(timezone.utc)
payload = {
    "sub": USER_ID,
    "email": "admin@rsharapankita.id",
    "hospital_id": HOSPITAL_ID,
    "roles": ["hospital_admin"],
    "permissions": [],
    "iat": int(now.timestamp()),
    "exp": int((now + timedelta(hours=24)).timestamp()),
}
TOKEN = f"Bearer {jwt.encode(payload, JWT_SECRET, algorithm='HS256')}"
HEADERS = {"Authorization": TOKEN}

endpoints_to_test = [
    ("Authentication", "/api/v1/auth/me", "GET", {}),
    ("Tenants List", "/api/v1/tenants/", "GET", {}),
    ("Tenants Detail", f"/api/v1/tenants/{HOSPITAL_ID}", "GET", {}),
    ("Departments", "/api/v1/departments/", "GET", {"hospital_id": HOSPITAL_ID}),
    ("Patients", "/api/v1/patients/", "GET", {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 10}),
    ("Staff", "/api/v1/staff/", "GET", {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 10}),
    ("Rooms", "/api/v1/rooms/", "GET", {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 10}),
    ("Tariffs", "/api/v1/tariffs/", "GET", {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 10}),
    ("Shifts", "/api/v1/shifts/", "GET", {}),
    ("Products", "/api/v1/products/", "GET", {}),
    ("Hierarchy", "/api/v1/hierarchy/", "GET", {"hospital_id": HOSPITAL_ID}),
    ("Plans", "/api/v1/plans/", "GET", {}),
    ("Menu", "/api/v1/menu/", "GET", {}),
    ("RBAC Permissions", "/api/v1/rbac/permissions", "GET", {}),
    ("AI Health", "/api/v1/ai/health", "GET", {}),
]

print("=" * 80)
print("FINAL HOSPITAL ADMIN ENDPOINT TEST")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print(f"Token: hospital_admin")
print(f"Hospital ID: {HOSPITAL_ID}")
print("=" * 80)
print()

client = TestClient(app, raise_server_exceptions=False)

results = []

for category, endpoint, method, params in endpoints_to_test:
    print(f"[{category:20s}] {method} {endpoint}")
    if params:
        print(f"                      Params: {params}")

    try:
        if method == "GET":
            resp = client.get(endpoint, params=params, headers=HEADERS)
        else:
            resp = None  # Not implemented

        status = resp.status_code if resp else None
        success = status == 200

        if success:
            print(f"                      [OK] SUCCESS (status {status})")
        else:
            print(f"                      [FAIL] FAILED (status {status})")
            if resp:
                print(f"                      Response: {resp.text[:150]}")

        results.append({
            "category": category,
            "endpoint": endpoint,
            "status_code": status,
            "success": success
        })

    except Exception as e:
        print(f"                      [ERROR] ERROR: {e}")
        results.append({
            "category": category,
            "endpoint": endpoint,
            "status_code": None,
            "success": False,
            "error": str(e)
        })

    print()

# Summary
print("=" * 80)
print("SUMMARY")
print("=" * 80)

total = len(results)
successful = sum(1 for r in results if r["success"])
failed = total - successful

print(f"\nTotal endpoints tested: {total}")
print(f"Successful: {successful}")
print(f"Failed: {failed}")
print(f"Success rate: {successful/total*100:.1f}%")

if failed > 0:
    print("\nFailed endpoints:")
    for r in results:
        if not r["success"]:
            print(f"  - {r['category']}: {r['endpoint']}")
            if r.get("error"):
                print(f"      Error: {r['error']}")

print("\n" + "=" * 80)
if successful == total:
    print("🎉 ALL ENDPOINTS WORKING! Hospital admin can access all features.")
else:
    print("⚠️  Some endpoints failed. Check above for details.")
print("=" * 80)
