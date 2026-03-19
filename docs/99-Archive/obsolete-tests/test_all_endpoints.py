#!/usr/bin/env python3
"""
Script untuk menguji semua endpoint API yang digunakan di frontend
"""

import requests
import json
import jwt
import time

# Konfigurasi
BASE_URL = "http://localhost:8000/api/v1"

# Generate a valid JWT token
SUPABASE_JWT_SECRET = 'gc+Ys8OtbVdBccbPvKLW8t8LxaRasTxW5UdVjWFDtg9LUsYkc3PDhEy60M+qDX+rDWA/UrXCxRCLey0cMxdZgg=='

payload = {
    'sub': '95fa22d2-452c-47ca-9af6-cdcf30051e11',
    'email': 'admin@rsharapankita.id',
    'iat': int(time.time()),
    'exp': int(time.time()) + 3600,  # 1 hour from now
    'hospital_id': None,
    'roles': ['superadmin'],
    'permissions': ['users:users:read', 'users:users:create', 'users:users:update', 'users:users:delete', 'rbac:permissions:read', 'rbac:roles:read'],
    'tenant_id': None
}

TOKEN = jwt.encode(payload, SUPABASE_JWT_SECRET, algorithm='HS256')

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

# Daftar endpoint untuk diuji
endpoints = [
    # Users endpoints
    {"method": "GET", "url": "/users?skip=0&limit=100"},
    {"method": "GET", "url": "/users/me"},
    {"method": "GET", "url": "/users/export"},
    
    # RBAC endpoints
    {"method": "GET", "url": "/rbac/permissions"},
    {"method": "POST", "url": "/rbac/sync-permissions", "data": {}},
    {"method": "GET", "url": "/rbac/modules"},
    {"method": "GET", "url": "/rbac/sub-modules"},
    {"method": "GET", "url": "/rbac/features"},
    {"method": "GET", "url": "/rbac/roles"},
    {"method": "GET", "url": "/rbac/products"},
    {"method": "GET", "url": "/rbac/subscriptions"},
    
    # Tenants endpoints
    {"method": "GET", "url": "/tenants?limit=100"},
    
    # AI endpoints (GET only)
    {"method": "GET", "url": "/ai/health"},
]

def test_endpoint(method, url, data=None):
    """Test satu endpoint"""
    full_url = BASE_URL + url
    
    try:
        if method == "GET":
            response = requests.get(full_url, headers=headers)
        elif method == "POST":
            response = requests.post(full_url, headers=headers, json=data if data else {})
        elif method == "PUT":
            response = requests.put(full_url, headers=headers, json=data if data else {})
        elif method == "PATCH":
            response = requests.patch(full_url, headers=headers, json=data if data else {})
        elif method == "DELETE":
            response = requests.delete(full_url, headers=headers)
        else:
            return "UNKNOWN_METHOD"
        
        status = response.status_code
        
        # Check response
        if status == 200 or status == 201:
            return "SUCCESS"
        elif status == 204:
            return "SUCCESS (No Content)"
        elif status == 401:
            return "UNAUTHORIZED"
        elif status == 403:
            return "FORBIDDEN"
        elif status == 404:
            return "NOT FOUND"
        elif status == 500:
            # Try to get error details
            try:
                error_detail = response.text[:200]  # Get first 200 chars of response
                return f"SERVER ERROR: {error_detail}"
            except:
                return "SERVER ERROR"
        else:
            return f"HTTP {status}"
            
    except requests.exceptions.ConnectionError:
        return "❌ CONNECTION ERROR"
    except requests.exceptions.Timeout:
        return "❌ TIMEOUT"
    except Exception as e:
        return f"❌ ERROR: {str(e)}"

def main():
    print("Testing All Frontend API Endpoints")
    print("=" * 60)
    
    results = []
    
    for endpoint in endpoints:
        method = endpoint["method"]
        url = endpoint["url"]
        data = endpoint.get("data")
        
        print(f"Testing {method} {url}")
        result = test_endpoint(method, url, data)
        results.append({"method": method, "url": url, "result": result})
        print(f"Result: {result}\n")
    
    # Summary
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    success_count = sum(1 for r in results if "SUCCESS" in r["result"])
    error_count = sum(1 for r in results if "UNAUTHORIZED" in r["result"] or "FORBIDDEN" in r["result"] or "ERROR" in r["result"])
    warning_count = sum(1 for r in results if "NOT FOUND" in r["result"] or "HTTP" in r["result"])
    
    print(f"Total endpoints tested: {len(results)}")
    print(f"SUCCESSFUL: {success_count}")
    print(f"WARNINGS: {warning_count}")
    print(f"ERRORS: {error_count}")
    
    # Show failed endpoints
    if error_count > 0:
        print("\nFAILED ENDPOINTS:")
        for r in results:
            if "UNAUTHORIZED" in r["result"] or "FORBIDDEN" in r["result"] or "ERROR" in r["result"]:
                print(f"  {r['method']} {r['url']}: {r['result']}")
    
    if warning_count > 0:
        print("\nWARNING ENDPOINTS:")
        for r in results:
            if "NOT FOUND" in r["result"] or "HTTP" in r["result"]:
                print(f"  {r['method']} {r['url']}: {r['result']}")

if __name__ == "__main__":
    main()