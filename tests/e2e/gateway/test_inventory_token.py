#!/usr/bin/env python
"""Generate a valid test JWT token for inventory integration testing."""
from datetime import datetime, timedelta, timezone
from jose import jwt
import json
import sys

# Shared JWT secret - must match both ERP and inventory .env files
JWT_SECRET = "gc+Ys8OtbVdBccbPvKLW8t8LxaRasTxW5UdVjWFDtg9LUsYkc3PDhEy60M+qDX+rDWA/UrXCxRCLey0cMxdZgg=="
ALGORITHM = "HS256"

def create_test_token():
    """Create a JWT token that inventory API will accept."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=15)

    payload = {
        "exp": expire,
        "iat": now,
        "sub": "test-hospital-admin@erp.local",
        "hospital_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "roles": ["hospital_admin"],
        "permissions": ["inventory:items:read"],
        "hospital_features": {}
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)
    return token, payload

if __name__ == "__main__":
    token, payload = create_test_token()
    result = {
        "token": token,
        "hospital_id": payload["hospital_id"],
        "roles": payload["roles"]
    }
    print(json.dumps(result, indent=2))
