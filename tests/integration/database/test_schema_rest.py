#!/usr/bin/env python3
"""Use Supabase REST API to check rooms table schema"""
import requests
import os

# From .env
SUPABASE_URL = os.getenv('SUPABASE_URL', '').rstrip('/')
SUPABASE_ANON_KEY = os.getenv('SUPABASE_ANON_KEY', '')

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    print("ERROR: SUPABASE_URL and SUPABASE_ANON_KEY must be set")
    exit(1)

# Try to get room data with parent_id explicitly
url = f"{SUPABASE_URL}/rest/v1/rooms?select=id,parent_id&limit=1"
headers = {
    "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
    "Content-Type": "application/json",
    "Accept": "application/vnd.pgrst.object+json"
}

try:
    response = requests.get(url, headers=headers)
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print("✅ parent_id column exists and is accessible")
        print(f"Response: {response.json()}")
    elif response.status_code == 400 and 'column' in response.text.lower() and 'parent_id' in response.text.lower():
        print("❌ parent_id column does NOT exist (UndefinedColumn error)")
        print(f"Error: {response.text}")
    else:
        print(f"Other error: {response.text}")
except Exception as e:
    print(f"Request failed: {e}")
