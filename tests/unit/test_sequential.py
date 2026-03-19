#!/usr/bin/env python3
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

now = datetime.now(timezone.utc)
payload = {
    "sub": "95fa22d2-452c-47ca-9af6-cdcf30051e11",
    "hospital_id": HOSPITAL_ID,
    "roles": ["hospital_admin"],
    "iat": int(now.timestamp()),
    "exp": int((now + timedelta(hours=24)).timestamp()),
}
TOKEN = f"Bearer {jwt.encode(payload, JWT_SECRET, algorithm='HS256')}"

endpoints = [
    "auth/me",
    "tenants/",
    "departments/",
    "patients/",
    "staff/",
    "rooms/",
    "tariffs/",
    "shifts/",
    "products/",
    "menu",
    "ai/health",
]

print("Testing all endpoints individually:")
print("-" * 50)
for ep in endpoints:
    with TestClient(app, raise_server_exceptions=False) as client:
        r = client.get(f"/api/v1/{ep}", headers={"Authorization": TOKEN})
        status = r.status_code
        ok = "OK" if status == 200 else f"FAIL ({status})"
        print(f"{ep:25s} -> {ok}")

print("-" * 50)
print("All tests completed!")
