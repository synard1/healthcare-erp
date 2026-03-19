#!/usr/bin/env python3
"""Simple test that captures response status before cleanup errors"""

import os, sys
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

now = datetime.now(timezone.utc)
payload = {
    "sub": USER_ID,
    "hospital_id": HOSPITAL_ID,
    "roles": ["hospital_admin"],
    "permissions": [],
    "iat": int(now.timestamp()),
    "exp": int((now + timedelta(hours=24)).timestamp()),
}
TOKEN = f"Bearer {jwt.encode(payload, JWT_SECRET, algorithm='HS256')}"
HEADERS = {"Authorization": TOKEN}

tests = [
    ("Shifts", "/api/v1/shifts/"),
    ("Products", "/api/v1/products/"),
    ("Hierarchy", "/api/v1/hierarchy/", {"hospital_id": HOSPITAL_ID}),
    ("Plans", "/api/v1/plans/"),
    ("RBAC Permissions", "/api/v1/rbac/permissions"),
]

print("Testing potentially problematic endpoints:\n")
client = TestClient(app, raise_server_exceptions=False)

for name, url, *rest in tests:
    params = rest[0] if rest else None
    try:
        resp = client.get(url, params=params, headers=HEADERS)
        print(f"{name:25s} {url:40s} -> Status: {resp.status_code}")
        if resp.status_code == 200:
            try:
                data = resp.json()
                if isinstance(data, list):
                    print(f"{'':25s} Returned {len(data)} items")
                elif isinstance(data, dict):
                    print(f"{'':25s} Returned dict with keys: {list(data.keys())[:5]}")
            except:
                pass
        else:
            print(f"{'':25s} Response: {resp.text[:100]}")
    except Exception as e:
        print(f"{name:25s} ERROR: {e}")
    print()
