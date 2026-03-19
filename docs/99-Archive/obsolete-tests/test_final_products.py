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
USER_ID = "95fa22d2-452c-47ca-9af6-cdcf30051e11"
JWT_SECRET = os.getenv('SUPABASE_JWT_SECRET')

now = datetime.now(timezone.utc)
payload = {
    "sub": USER_ID,
    "hospital_id": HOSPITAL_ID,
    "roles": ["hospital_admin"],
    "iat": int(now.timestamp()),
    "exp": int((now + timedelta(hours=24)).timestamp()),
}
TOKEN = f"Bearer {jwt.encode(payload, JWT_SECRET, algorithm='HS256')}"

with TestClient(app) as client:
    # Test is_active=true
    r = client.get('/api/v1/products/', params={'is_active': 'true'}, headers={'Authorization': TOKEN})
    print(f"is_active=true -> Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"  Returned {len(data)} products")
    else:
        print(f"  Error: {r.text[:200]}")

    # Test with order parameter (from original URL)
    r2 = client.get('/api/v1/products/', params={'is_active': 'true', 'include_modules': 'true', 'order': 'sort_order.asc,name.asc'}, headers={'Authorization': TOKEN})
    print(f"with order params -> Status: {r2.status_code}")
    if r2.status_code == 200:
        data2 = r2.json()
        print(f"  Returned {len(data2)} products")
    else:
        print(f"  Error: {r2.text[:200]}")
