#!/usr/bin/env python3
"""Test products endpoint with detailed error logging"""

import os, sys
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from jose import jwt
from dotenv import load_dotenv
import traceback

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

print("Testing Products endpoint with is_active=true - DETAILED")
print("=" * 70)

with TestClient(app, raise_server_exceptions=False) as client:
    # Test with explicit is_active=true
    url = "/api/v1/products/"
    params = {"hospital_id": HOSPITAL_ID, "is_active": "true"}
    print(f"\nGET {url}")
    print(f"Params: {params}")

    response = client.get(url, params=params, headers=HEADERS)
    print(f"\nStatus Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")

    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success! Returned {len(data)} products")
    else:
        print(f"\n❌ FAILED")
        print(f"Response Text: {response.text}")
        # Try without hospital_id param to see if that's the issue
        print("\n--- Testing without hospital_id filter ---")
        response2 = client.get(url, params={"is_active": "true"}, headers=HEADERS)
        print(f"Status: {response2.status_code}")
        print(f"Response: {response2.text[:500]}")

print("\n" + "=" * 70)
