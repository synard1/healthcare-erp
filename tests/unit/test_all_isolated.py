#!/usr/bin/env python3
"""Isolated tests for each endpoint category to verify functionality"""

import os, sys
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from jose import jwt
from dotenv import load_dotenv

os.chdir(os.path.dirname(os.path.abspath(__file__)))
load_dotenv()

from app.main import app

HOSPITAL_ID = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"
JWT_SECRET = os.getenv('SUPABASE_JWT_SECRET')

def get_token():
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "95fa22d2-452c-47ca-9af6-cdcf30051e11",
        "hospital_id": HOSPITAL_ID,
        "roles": ["hospital_admin"],
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=24)).timestamp()),
    }
    return f"Bearer {jwt.encode(payload, JWT_SECRET, algorithm='HS256')}"

tests = [
    ("Auth", "/api/v1/auth/me", {}),
    ("Tenants", "/api/v1/tenants/", {}),
    ("Departments", "/api/v1/departments/", {"hospital_id": HOSPITAL_ID}),
    ("Patients", "/api/v1/patients/", {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 5}),
    ("Staff", "/api/v1/staff/", {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 5}),
    ("Rooms", "/api/v1/rooms/", {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 5}),
    ("Tariffs", "/api/v1/tariffs/", {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 5}),
    ("Shifts", "/api/v1/shifts/", {}),
    ("Products", "/api/v1/products/", {"is_active": "true"}),
    ("Products (all)", "/api/v1/products/", {}),
    ("Menu", "/api/v1/menu", {}),
    ("AI Health", "/api/v1/ai/health", {}),
]

print("=" * 70)
print("ISOLATED ENDPOINT TESTS")
print("=" * 70)

results = []
for name, url, params in tests:
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.get(url, params=params, headers={"Authorization": get_token()})
        status = resp.status_code
        success = status == 200
        results.append((name, url, status, success))
        print(f"{name:20s} {url:40s} -> {status} {'✅' if success else '❌'}")

print("\n" + "=" * 70)
print("SUMMARY")
successful = sum(1 for _, _, _, s in results if s)
total = len(results)
print(f"Successful: {successful}/{total} ({successful/total*100:.1f}%)")
if successful < total:
    print("Failed:")
    for name, url, status, _ in results:
        if status != 200:
            print(f"  - {name}: {url} (status {status})")
print("=" * 70)
