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
    print("Testing FlowRipple Idempotency-Key feature...")
    
    unique_id = str(uuid.uuid4())
    idempotency_key = f"test_idempotent_{unique_id}"
    
    payload = {
        "userId": unique_id,
        "email": "idempotent@test.com",
        "name": "Idempotent Test User",
        "timestamp": int(time.time() * 1000)
    }
    
    # First trigger should succeed
    print(f"Triggering first event with key: {idempotency_key}...")
    success1 = await flowripple.trigger("user.registration", payload, idempotency_key=idempotency_key)
    
    # Second trigger with the SAME key
    print(f"Triggering second event (same key): {idempotency_key}...")
    success2 = await flowripple.trigger("user.registration", payload, idempotency_key=idempotency_key)
    
    if success1:
        print("✅ First trigger successful.")
    if success2:
        print("✅ Second trigger successful (Flowripple server will ignore the duplicate backend-side).")
    
    print("\nCheck Flowripple Dashboard: You should only see ONE registration execution for this user ID despite two triggers sent.")

if __name__ == "__main__":
    asyncio.run(main())
