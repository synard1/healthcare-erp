#!/usr/bin/env python
"""Test the /api/v1/auth/me endpoint with a valid token"""
import os
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from jose import jwt
from datetime import datetime, timezone, timedelta

load_dotenv()
from app.main import app

# Config
HOSPITAL_A_ID = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"
USER_ID = "95fa22d2-452c-47ca-9af6-cdcf30051e11"
JWT_SECRET = os.getenv('SUPABASE_JWT_SECRET')

# Generate token
now = datetime.now(timezone.utc)
payload = {
    "sub": USER_ID,
    "hospital_id": HOSPITAL_A_ID,
    "roles": ["hospital_admin"],
    "permissions": [],
    "app_metadata": {"roles": ["hospital_admin"]},
    "iat": int(now.timestamp()),
    "exp": int((now + timedelta(minutes=15)).timestamp()),
}
token = jwt.encode(payload, JWT_SECRET, algorithm='HS256')
headers = {"Authorization": f"Bearer {token}"}

print("Testing /api/v1/auth/me endpoint...")
print(f"Token: Bearer {token[:50]}...")
print()

with TestClient(app) as client:
    resp = client.get("/api/v1/auth/me", headers=headers)
    print(f"Status Code: {resp.status_code}")
    print(f"Response: {resp.json() if resp.status_code == 200 else resp.text}")
