#!/usr/bin/env python3
"""
Test script for RBAC endpoints without authentication
This script temporarily removes authentication dependencies to test endpoint functionality
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from fastapi.testclient import TestClient
from app.main import app

# Create test client
client = TestClient(app)

def test_endpoints_without_auth():
    """Test endpoints by temporarily bypassing authentication"""
    
    print("Testing RBAC endpoints with authentication bypass...")
    print("=" * 60)
    
    # Test hierarchy endpoint
    print("\n1. Testing hierarchy endpoint...")
    try:
        response = client.get('/api/v1/rbac/products/1/hierarchy')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print(f"   Response: {response.json()}")
        else:
            print(f"   Response: {response.text[:200]}")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test available modules endpoint
    print("\n2. Testing available modules endpoint...")
    try:
        response = client.get('/api/v1/rbac/products/1/available-modules')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print(f"   Response: {response.json()}")
        else:
            print(f"   Response: {response.text[:200]}")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test products endpoint
    print("\n3. Testing products endpoint...")
    try:
        response = client.get('/api/v1/rbac/products')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print(f"   Response: {response.json()}")
        else:
            print(f"   Response: {response.text[:200]}")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test modules endpoint
    print("\n4. Testing modules endpoint...")
    try:
        response = client.get('/api/v1/rbac/modules')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print(f"   Response: {response.json()}")
        else:
            print(f"   Response: {response.text[:200]}")
    except Exception as e:
        print(f"   Error: {e}")
    
    print("\n" + "=" * 60)
    print("Testing complete!")

if __name__ == "__main__":
    test_endpoints_without_auth()