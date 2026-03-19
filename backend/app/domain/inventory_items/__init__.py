"""
Inventory Items Domain

Provides read-only access to inventory system data via API proxy.
This domain acts as a lightweight proxy to the external Inventory Management System API.
No local database tables - all data resides in the inventory service.

Key features:
- API proxy to external inventory service
- JWT token forwarding for authentication and audit
- Tenant isolation via JWT hospital_id claim
- Response transformation to ERP schemas
- Caching support via existing cache service
"""

from .schemas import (
    InventoryItemResponse,
    InventoryItemListResponse,
    InventoryStockResponse,
    LowStockAlert,
    InventoryCategoryResponse,
    InventoryLocationResponse,
    InventoryVendorResponse,
)
from .router import router as inventory_items_router

__all__ = [
    "router",
    "schemas",
]
