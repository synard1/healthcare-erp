import requests
import json

# Token dari file
with open('test_token', 'r') as f:
    token = f.read().strip()

url = 'http://localhost:8000/api/v1/products/fa8b14fa-a4c8-4d8f-9bcb-0638b7924cb8'
headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

print("Testing GET endpoint...")
try:
    response = requests.get(url, headers=headers)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        product = response.json()
        print("SUCCESS! Product found")
        print(f"Product ID: {product.get('id')}")
        print(f"Product Name: {product.get('name')}")
        print(f"Is Active: {product.get('is_active')}")
    else:
        print(f"ERROR: Failed to get product - {response.text}")
        
except Exception as e:
    print(f"EXCEPTION: {e}")
    import traceback
    traceback.print_exc()