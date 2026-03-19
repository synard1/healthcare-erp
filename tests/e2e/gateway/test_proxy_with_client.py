#!/usr/bin/env python
"""Test ERP inventory proxy using FastAPI TestClient."""
import sys
import os
sys.path.insert(0, '.')

from app.core.config import settings
from app.core.security import create_access_token
from datetime import timedelta, timezone
from uuid import UUID
from fastapi.testclient import TestClient
import traceback

# Initialize test client
from app.main import app
client = TestClient(app)

# Generate token
token = create_access_token(
    subject='test-admin@hospital.local',
    hospital_id=UUID('a1b2c3d4-e5f6-7890-abcd-ef1234567890'),
    roles=['hospital_admin'],
    permissions=['inventory:items:read'],
    expires_delta=timedelta(minutes=15)
)
headers = {"Authorization": f"Bearer {token}"}

print("Test 1: Health check")
try:
    resp = client.get("/api/v1/inventory/health")
    print(f"  Status: {resp.status_code}")
    if resp.status_code < 300:
        print(f"  Body: {resp.json()}")
    else:
        print(f"  Error: {resp.text}")
except Exception as e:
    print(f"  Exception: {e}")
    traceback.print_exc()

print("\nTest 2: Items list")
try:
    params = {
        "hospital_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "limit": 5,
        "skip": 0
    }
    resp = client.get("/api/v1/inventory/items", params=params, headers=headers)
    print(f"  Status: {resp.status_code}")
    if resp.status_code < 300:
        data = resp.json()
        print(f"  Got {len(data)} items")
    else:
        print(f"  Error: {resp.text}")
except Exception as e:
    print(f"  Exception: {e}")
    traceback.print_exc()
