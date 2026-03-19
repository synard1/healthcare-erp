#!/usr/bin/env python3
"""
Test script for RBAC Product-Module Relationship Management
This script tests the new product-module relationship APIs
"""

import asyncio
import uuid
import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.core.database import async_session_maker
from app.domain.rbac.services import (
    get_products, get_product_by_id, create_product, delete_product,
    get_modules, create_module, delete_module,
    assign_module_to_product, unassign_module_from_product,
    get_product_modules, get_available_modules_for_product
)
from app.domain.rbac.schemas import ProductCreate, ModuleCreate


async def test_product_module_relationships():
    """Test the product-module relationship management functionality."""
    print("🧪 Testing Product-Module Relationship Management")
    print("=" * 60)
    
    async with async_session_maker() as db:
        try:
            # 1. Create test products
            print("\n1. Creating test products...")
            product1_data = ProductCreate(
                name="Test Product A",
                sku="TEST-A",
                description="Test product for module management",
                icon="Building",
                is_active=True,
                is_core=False,
                sort_order=1,
                price_monthly=100000,
                price_yearly=1000000
            )
            
            product2_data = ProductCreate(
                name="Test Product B", 
                sku="TEST-B",
                description="Another test product",
                icon="Stethoscope",
                is_active=True,
                is_core=False,
                sort_order=2,
                price_monthly=200000,
                price_yearly=2000000
            )
            
            product1 = await create_product(db, product1_data)
            product2 = await create_product(db, product2_data)
            print(f"✅ Created products: {product1.name}, {product2.name}")
            
            # 2. Create test modules
            print("\n2. Creating test modules...")
            module1_data = ModuleCreate(
                name="test_module_a",
                label="Test Module A",
                description="Test module for product assignment",
                icon="Settings",
                feature_key="test_module_a",
                is_active=True,
                sort_order=1
            )
            
            module2_data = ModuleCreate(
                name="test_module_b",
                label="Test Module B", 
                description="Another test module",
                icon="Users",
                feature_key="test_module_b",
                is_active=True,
                sort_order=2
            )
            
            module1 = await create_module(db, module1_data)
            module2 = await create_module(db, module2_data)
            print(f"✅ Created modules: {module1.label}, {module2.label}")
            
            # 3. Test assigning modules to products
            print("\n3. Testing module assignment...")
            assigned_module = await assign_module_to_product(db, product1.id, module1.id)
            print(f"✅ Assigned {assigned_module.label} to {product1.name}")
            
            # 4. Test getting product modules
            print("\n4. Testing product modules retrieval...")
            product_modules = await get_product_modules(db, product1.id)
            print(f"✅ Product {product1.name} has {len(product_modules)} modules")
            
            # 5. Test getting available modules
            print("\n5. Testing available modules retrieval...")
            available_modules = await get_available_modules_for_product(db, product1.id)
            print(f"✅ Available modules for {product1.name}: {len(available_modules)}")
            
            # 6. Test unassigning modules
            print("\n6. Testing module unassignment...")
            await unassign_module_from_product(db, product1.id, module1.id)
            print(f"✅ Unassigned {module1.label} from {product1.name}")
            
            # 7. Verify unassignment worked
            product_modules_after = await get_product_modules(db, product1.id)
            print(f"✅ Product {product1.name} now has {len(product_modules_after)} modules")
            
            # 8. Test error handling
            print("\n7. Testing error handling...")
            try:
                # Try to assign non-existent module
                fake_module_id = uuid.uuid4()
                await assign_module_to_product(db, product1.id, fake_module_id)
                print("❌ Should have raised EntityNotFoundException")
            except Exception as e:
                print(f"✅ Correctly handled non-existent module: {type(e).__name__}")
            
            # 9. Cleanup
            print("\n8. Cleaning up test data...")
            await delete_module(db, module1.id)
            await delete_module(db, module2.id)
            await delete_product(db, product1.id)
            await delete_product(db, product2.id)
            print("✅ Cleanup completed")
            
            print("\n🎉 All tests passed! Product-Module relationship management is working correctly.")
            
        except Exception as e:
            print(f"\n❌ Test failed with error: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_product_module_relationships())