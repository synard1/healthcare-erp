import os
import sys
from dotenv import load_dotenv

load_dotenv()

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
from app.core.flowripple import flowripple

import time

async def main():
    print("Testing FlowRipple integration...")
    # Generate mock format
    payload = {
        "userId": "user_123",
        "email": "user@example.com",
        "name": "John Doe",
        "hospitalId": "test_hospital_id",
        "hospitalName": "Test Hospital",
        "timestamp": int(time.time() * 1000)
    }
    
    # Try to trigger the event
    print(f"Triggering user.registration event...")
    success = await flowripple.trigger("user.registration", payload)
    
    if success:
        print("✅ Event triggered successfully!")
    else:
        print("❌ Failed to trigger event. This might be becauseFLOWRIPPLE_API_KEY is not set or invalid.")

if __name__ == "__main__":
    asyncio.run(main())
