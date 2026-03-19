"""
Inventory Module - RBAC Seed Data

This script ensures that the inventory module, its submodules, and permissions
are properly created in the RBAC system.

Run: python -m app.domain.inventory_items.seed
"""

import asyncio
import logging
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_async_session_maker
from app.domain.rbac.models import Module, SubModule, Permission, Product

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
# Module Definition
# ─────────────────────────────────────────────────────────────

INVENTORY_MODULE = {
    "name": "inventory",
    "label": "Inventory",
    "path": "/inventory",
    "feature_key": "inventory:items:read",
    "is_active": True,
    "sort_order": 25,
    "description": "Inventory management and stock monitoring",
    "icon": "Package",
    "parent_module": None,  # Top-level module
}

# Submodules for inventory
INVENTORY_SUBMODULES = [
    {
        "name": "items",
        "label": "Items",
        "path": "/inventory/items",
        "feature_key": "inventory:items:read",
        "is_active": True,
        "sort_order": 10,
        "description": "View and manage inventory items",
        "icon": "Box",
    },
    {
        "name": "stock",
        "label": "Stock Levels",
        "path": "/inventory/stock-levels",
        "feature_key": "inventory:stock:read",
        "is_active": True,
        "sort_order": 20,
        "description": "View stock levels by location",
        "icon": "TrendingUp",
    },
    {
        "name": "categories",
        "label": "Categories",
        "path": "/inventory/categories",
        "feature_key": "inventory:categories:read",
        "is_active": True,
        "sort_order": 30,
        "description": "Item category hierarchy",
        "icon": "FolderTree",
    },
    {
        "name": "locations",
        "label": "Locations",
        "path": "/inventory/locations",
        "feature_key": "inventory:locations:read",
        "is_active": True,
        "sort_order": 40,
        "description": "Warehouse and storage locations",
        "icon": "MapPin",
    },
]

# Permissions for inventory items
INVENTORY_PERMISSIONS = [
    # Items CRUD
    ("items", "inventory:items:read", "View inventory items"),
    ("items", "inventory:items:create", "Create inventory items (if direct edit needed)"),
    ("items", "inventory:items:update", "Update inventory items (if direct edit needed)"),
    ("items", "inventory:items:delete", "Delete inventory items (if direct edit needed)"),
    ("items", "inventory:items:export", "Export items to CSV/Excel"),
    # Stock levels
    ("stock", "inventory:stock:read", "View stock levels"),
    ("stock", "inventory:stock:export", "Export stock levels"),
    # Categories
    ("categories", "inventory:categories:read", "View categories"),
    # Locations
    ("locations", "inventory:locations:read", "View locations"),
]

# Note: We intentionally do NOT create write permissions for inventory items
# because the integration is read-only. The inventory system itself manages
# item creation/updates. ERP only needs to VIEW items for reference.


# ─────────────────────────────────────────────────────────────
# Seed Functions
# ─────────────────────────────────────────────────────────────

async def get_or_create_product(db: AsyncSession) -> Product:
    """Get or create the base product for ERP system."""
    # Try to get existing product
    result = await db.execute(
        select(Product).where(Product.sku == "HOSP-ERP-BASE")
    )
    product = result.scalar_one_or_none()

    if product:
        return product

    # Create new product
    product = Product(
        sku="HOSP-ERP-BASE",
        name="Hospital ERP Base",
        description="Base ERP product with core modules",
        is_active=True,
    )
    db.add(product)
    await db.flush()
    logger.info("Created product: HOSP-ERP-BASE")
    return product


async def ensure_module(db: AsyncSession, module_data: dict, product: Product) -> Module:
    """Create or update a module."""
    result = await db.execute(
        select(Module).where(Module.name == module_data["name"])
    )
    module = result.scalar_one_or_none()

    if module:
        # Update existing
        module.label = module_data["label"]
        module.path = module_data["path"]
        module.feature_key = module_data["feature_key"]
        module.is_active = module_data["is_active"]
        module.sort_order = module_data["sort_order"]
        module.description = module_data["description"]
        module.icon = module_data.get("icon")
        module.product_id = product.id
        logger.info(f"Updated module: {module_data['name']}")
    else:
        # Create new
        module = Module(
            name=module_data["name"],
            label=module_data["label"],
            path=module_data["path"],
            feature_key=module_data["feature_key"],
            is_active=module_data["is_active"],
            sort_order=module_data["sort_order"],
            description=module_data["description"],
            icon=module_data.get("icon"),
            product_id=product.id,
        )
        db.add(module)
        logger.info(f"Created module: {module_data['name']}")

    await db.flush()
    return module


async def ensure_submodule(
    db: AsyncSession,
    submodule_data: dict,
    module: Module,
    parent_module=None,
) -> SubModule:
    """Create or update a submodule."""
    result = await db.execute(
        select(SubModule).where(
            SubModule.name == submodule_data["name"],
            SubModule.module_id == module.id,
        )
    )
    submodule = result.scalar_one_or_none()

    if submodule:
        submodule.label = submodule_data["label"]
        submodule.path = submodule_data["path"]
        submodule.feature_key = submodule_data["feature_key"]
        submodule.is_active = submodule_data["is_active"]
        submodule.sort_order = submodule_data["sort_order"]
        submodule.description = submodule_data["description"]
        submodule.icon = submodule_data.get("icon")
        submodule.parent_id = parent_module.id if parent_module else None
        logger.info(f"Updated submodule: {submodule_data['name']}")
    else:
        submodule = SubModule(
            name=submodule_data["name"],
            label=submodule_data["label"],
            path=submodule_data["path"],
            feature_key=submodule_data["feature_key"],
            is_active=submodule_data["is_active"],
            sort_order=submodule_data["sort_order"],
            description=submodule_data["description"],
            icon=submodule_data.get("icon"),
            module_id=module.id,
            parent_id=parent_module.id if parent_module else None,
        )
        db.add(submodule)
        logger.info(f"Created submodule: {submodule_data['name']}")

    await db.flush()
    return submodule


async def ensure_permission(
    db: AsyncSession,
    permission_name: str,
    description: str,
    submodule: SubModule,
) -> Permission:
    """Create or update a permission."""
    result = await db.execute(
        select(Permission).where(Permission.name == permission_name)
    )
    permission = result.scalar_one_or_none()

    if permission:
        permission.description = description
        permission.submodule_id = submodule.id
        logger.info(f"Updated permission: {permission_name}")
    else:
        permission = Permission(
            name=permission_name,
            description=description,
            submodule_id=submodule.id,
        )
        db.add(permission)
        logger.info(f"Created permission: {permission_name}")

    await db.flush()
    return permission


# ─────────────────────────────────────────────────────────────
# Main Seed Function
# ─────────────────────────────────────────────────────────────

async def seed_inventory_module():
    """Create inventory module, submodules, and permissions."""
    async_session = get_async_session_maker()

    async with async_session() as db:
        try:
            # 1. Get or create product
            product = await get_or_create_product(db)

            # 2. Create module
            module = await ensure_module(db, INVENTORY_MODULE, product)

            # 3. Create submodules and their permissions
            for submodule_data in INVENTORY_SUBMODULES:
                submodule = await ensure_submodule(db, submodule_data, module)

                # Add permissions for this submodule
                submodule_permissions = [
                    p for p in INVENTORY_PERMISSIONS if p[0] == submodule_data["name"]
                ]
                for _, perm_name, perm_desc in submodule_permissions:
                    await ensure_permission(db, perm_name, perm_desc, submodule)

            await db.commit()
            logger.info("✅ Inventory module seeding completed successfully")

        except Exception as e:
            await db.rollback()
            logger.error(f"❌ Inventory module seeding failed: {e}")
            raise


# ─────────────────────────────────────────────────────────────
# CLI Entry Point
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(seed_inventory_module())
