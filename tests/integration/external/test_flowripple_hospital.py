import os
import sys
from dotenv import load_dotenv
import time
import uuid

load_dotenv()

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
from app.core.flowripple import flowripple

async def main():
    print("Testing FlowRipple integration for hospital.created...")
    
    # Generate mock format for hospital
    payload = {
        "hospitalId": str(uuid.uuid4()),
        "name": "RS Harapan Bunda (Flowripple Test)",
        "code": "RSHB",
        "email": "admin@rshapapanbunda.com",
        "city": "Jakarta Pusat",
        "timestamp": int(time.time() * 1000)
    }
    
    print(f"Triggering hospital.created event...")
    success = await flowripple.trigger("hospital.created", payload)
    
    if success:
        print("✅ Event 'hospital.created' triggered successfully!")
    else:
        print("❌ Failed to trigger event.")

if __name__ == "__main__":
    asyncio.run(main())
