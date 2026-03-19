import requests
import json
import sys

# Read token
try:
    with open('test_token', 'r') as f:
        token = f.read().strip()
except Exception as e:
    print(f"Failed to read test_token: {e}")
    sys.exit(1)

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

def test_endpoint(name, url):
    print(f"\nTesting {name} Endpoint: {url}")
    try:
        response = requests.get(url, headers=headers)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print("SUCCESS! Response data:")
            if isinstance(data, list):
                print(f"List with {len(data)} items")
                if len(data) > 0:
                     print(json.dumps(data[0], indent=2))
            else:
                print(json.dumps(data, indent=2))
        else:
            print(f"ERROR: Failed to get data - {response.text}")
    except Exception as e:
        print(f"EXCEPTION: {e}")

test_endpoint("Products", "http://localhost:8000/api/v1/products")
test_endpoint("Bundles", "http://localhost:8000/api/v1/bundles")
