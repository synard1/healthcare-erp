#!/usr/bin/env python
"""Generate a test JWT token for inventory integration testing."""
import sys
from datetime import datetime, timedelta, timezone
from jose import jwt

# Read JWT secret from .env
with open('.env', 'r') as f:
    for line in f:
        if line.startswith('SUPABASE_JWT_SECRET='):
            JWT_SECRET = line.strip().split('=', 1)[1]
            break
    else:
        print("ERROR: SUPABASE_JWT_SECRET not found in .env", file=sys.stderr)
        sys.exit(1)

ALGORITHM = "HS256"

def create_test_token():
    """Create a JWT token with hospital_admin role."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=15)

    payload = {
        "exp": expire,
        "iat": now,
        "sub": "test-admin@hospital.com",
        "hospital_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "roles": ["hospital_admin"],
        "permissions": ["tenants:tenants:read", "inventory:items:read"],
        "hospital_features": {}
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)
    return token

if __name__ == "__main__":
    token = create_test_token()
    print(token)
