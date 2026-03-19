import requests
import json

url = "http://localhost:8001/api/v1/rbac/features"
token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NzMxNjQxOTEsInN1YiI6IjAwMDAwMDAwLTAwMDAtMDAwMC0wMDAwLTAwMDAwMDAwMDAwMCIsImhvc3BpdGFsX2lkIjpudWxsLCJyb2xlcyI6WyJzdXBlcmFkbWluIl0sInJvbGUiOiJhdXRoZW50aWNhdGVkIn0.Nso9lvttAWd1o2F5IBM2Cmnkk3hfUGvMXJwyBrClgGo"

payload = {
    "sub_module_id": "afb4d3f1-8a8d-4081-8f34-140a27b42bee",
    "name": "test_feature_antigravity",
    "label": "Test Feature Antigravity",
    "description": "Created by Antigravity test script",
    "is_premium": False,
    "is_active": True
}

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

response = requests.post(url, json=payload, headers=headers)

print(f"Status Code: {response.status_code}")
try:
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except:
    print(f"Raw Response: {response.text}")
