#!/usr/bin/env python3
"""Test rooms endpoint after parent_id migration"""

import os
import sys
import uuid

# Add backend directory (parent of tests) to path for imports
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from app.main import app
from app.core.config import Settings
from app.core.security import create_access_token

HOSPITAL_ID = "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"
USER_ID = "95fa22d2-452c-47ca-9af6-cdcf30051e11"

settings = Settings()
# Generate fresh token using create_access_token
token_str = create_access_token(
    subject=USER_ID,
    hospital_id=HOSPITAL_ID,
    roles=["hospital_admin"],
    permissions=[]
)
HEADERS = {"Authorization": f"Bearer {token_str}"}

print("=" * 60)
print("Testing Rooms Endpoint")
print("=" * 60)

with TestClient(app) as client:
    url = "/api/v1/rooms/"
    params = {"hospital_id": HOSPITAL_ID, "skip": 0, "limit": 100}
    print(f"\nGET {url}")
    print(f"Params: {params}")

    response = client.get(url, params=params, headers=HEADERS)
    print(f"\nStatus Code: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        print(f"Success! Returned {len(data)} rooms")
        if data:
            print("\nFirst few rooms:")
            for room in data[:3]:
                print(f"  - {room.get('name')} (code: {room.get('code')}, type: {room.get('room_type')})")
                if 'parent_id' in room:
                    print(f"    parent_id: {room['parent_id']}")
        print("\n✅ Rooms endpoint is working!")
    else:
        print(f"\n❌ FAILED")
        print(f"Response: {response.text[:500]}")
        sys.exit(1)

print("\n" + "=" * 60)
print("Test completed successfully!")
print("=" * 60)
