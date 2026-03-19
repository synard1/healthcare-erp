import requests
import json
import sys

# Token dari file
with open('../test_token', 'r') as f:
    token = f.read().strip()

# Test PATCH request untuk update product
url = 'http://localhost:8000/api/v1/products/fa8b14fa-a4c8-4d8f-9bcb-0638b7924cb8'
payload = {'is_active': False}
headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

try:
    print("Testing PATCH endpoint for product update...")
    print(f"URL: {url}")
    print(f"Payload: {payload}")
    
    response = requests.patch(url, json=payload, headers=headers)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code == 200:
        print("SUCCESS: Product updated successfully!")
    elif response.status_code == 401:
        print("ERROR: Authentication failed")
    elif response.status_code == 403:
        print("ERROR: Permission denied (not superadmin)")
    elif response.status_code == 404:
        print("ERROR: Product not found")
    else:
        print(f"ERROR: Unexpected status code {response.status_code}")
        print(f"Full response: {response.text}")
        
except Exception as e:
    print(f"ERROR: {e}")