#!/usr/bin/env python
"""Test departments endpoint with provided token"""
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

client = TestClient(app, raise_server_exceptions=False)

# Generate a fresh token
settings = Settings()
token = "Bearer " + create_access_token(
    subject=str(uuid.uuid4()),
    hospital_id="209b7ef8-8ede-43ce-8a9d-ae503ccc20ac",
    roles=["superadmin"],
    permissions=["*:*"]
)

url = "/api/v1/departments/"
params = {"hospital_id": "209b7ef8-8ede-43ce-8a9d-ae503ccc20ac"}

print("Testing GET", url)
print("Params:", params)
print("Headers: Authorization: Bearer eyJ... (freshly generated)")
print()

response = client.get(url, params=params, headers={"Authorization": token})

print("="*60)
print(f"Status Code: {response.status_code}")
print("="*60)
print("Response Body:")
print(response.text)
print("="*60)

if response.status_code >= 400:
    print("\nError encountered. Check server logs for full traceback.")
    sys.exit(1)
else:
    print("\nSuccess! Response contains data.")
    sys.exit(0)
