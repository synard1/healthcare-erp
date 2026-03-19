#!/usr/bin/env python3
"""
Test untuk memverifikasi get_available_modules_for_product bekerja dengan benar
"""

import asyncio
import uuid
import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.core.database import async_session_maker
from app.domain.rbac.services import get_available_modules_for_product


async def test_available_modules():
    """Test the get_available_modules_for_product function."""
    print("Testing get_available_modules_for_product function")
    print("=" * 60)
    
    async with async_session_maker() as db:
        try:
            # Test dengan product yang ada
            product_id = uuid.UUID('cfb0182b-b37f-49e6-a066-e5801c3f9a0c')  # Hospital Core
            
            print(f"Testing with product_id: {product_id}")
            
            modules = await get_available_modules_for_product(db, product_id)
            print(f"Success! Found {len(modules)} available modules")
            
            if len(modules) > 0:
                first_module = modules[0]
                print(f"\nFirst module details:")
                print(f"- Name: {first_module.name}")
                print(f"- Label: {first_module.label}")
                print(f"- Product: {first_module.product}")
                print(f"- Sub-modules count: {len(first_module.sub_modules)}")
                
                if len(first_module.sub_modules) > 0:
                    first_submodule = first_module.sub_modules[0]
                    print(f"- First sub-module features: {len(first_submodule.features)}")
            
            print("\nTest completed successfully!")
            
        except Exception as e:
            print(f"\nTest failed with error: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_available_modules())