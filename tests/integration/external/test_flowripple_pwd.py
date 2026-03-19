import os
import sys
from dotenv import load_dotenv
import time

load_dotenv()

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
from app.core.flowripple import flowripple

async def main():
    print("Testing FlowRipple API for user.password_reset...")
    
    payload = {
        "email": "doctor@hospital-erp.com",
        "name": "Dr. Andini Kusuma",
        "resetUrl": "https://erp.hospital.com/reset-password?token=sample_token_12345",
        "timestamp": int(time.time() * 1000)
    }
    
    print(f"Triggering user.password_reset event...")
    success = await flowripple.trigger("user.password_reset", payload)
    
    if success:
        print("✅ Event 'user.password_reset' triggered successfully!")
    else:
        print("❌ Failed to trigger event.")

if __name__ == "__main__":
    asyncio.run(main())
