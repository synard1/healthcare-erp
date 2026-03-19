#!/usr/bin/env python3
import os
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

print("Testing subscriptions endpoint:")
with TestClient(app, raise_server_exceptions=False) as client:
    # Test correct path: /api/v1/subscriptions
    r = client.get('/api/v1/subscriptions', params={'hospital_id': HOSPITAL_ID}, headers={'Authorization': TOKEN})
    print(f"GET /api/v1/subscriptions -> Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"  Returned {len(data)} subscriptions")
    else:
        print(f"  Error: {r.text[:200]}")

    # Test incorrect path: /api/v1/rbac/subscriptions
    r2 = client.get('/api/v1/rbac/subscriptions', params={'hospital_id': HOSPITAL_ID}, headers={'Authorization': TOKEN})
    print(f"\nGET /api/v1/rbac/subscriptions -> Status: {r2.status_code}")
