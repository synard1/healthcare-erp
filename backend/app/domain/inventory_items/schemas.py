"""
Inventory Items Domain - Pydantic Schemas

These schemas define the API contract for inventory integration endpoints.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


# ─────────────────────────────────────────────────────────────
# Hospital (Inventory system's hospital reference)
# ─────────────────────────────────────────────────────────────

class InventoryHospitalResponse(BaseModel):
    """Read-only hospital reference from inventory system."""
    hospital_id: UUID = Field(..., description="Inventory system's hospital UUID")
    name: str = Field(..., description="Hospital name")
    code: str = Field(..., description="Hospital code")
    address: Optional[str] = Field(None, description="Physical address")
    phone: Optional[str] = Field(None, description="Contact phone")
    email: Optional[str] = Field(None, description="Contact email")
    is_active: bool = Field(..., description="Whether hospital is active")
    created_at: datetime = Field(..., description="Record creation timestamp")

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────────────────────────────────────────
# Category (Item Classification)
# ─────────────────────────────────────────────────────────────

class InventoryCategoryResponse(BaseModel):
    """Category with hierarchical support."""
    category_id: UUID = Field(..., description="Category UUID")
    hospital_id: UUID = Field(..., description="Hospital this category belongs to")
    parent_id: Optional[UUID] = Field(None, description="Parent category ID for hierarchy")
    path: Optional[str] = Field(None, description="Materialized path (e.g., '/medical/ppe')")
    code: str = Field(..., description="Category code (unique per hospital)")
    name: str = Field(..., description="Category display name")
    description: Optional[str] = Field(None, description="Category description")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────────────────────────────────────────
# Location (Warehouse / Ward / Storage)
# ─────────────────────────────────────────────────────────────

class InventoryLocationResponse(BaseModel):
    """Location with hierarchical tree support."""
    location_id: UUID = Field(..., description="Location UUID")
    hospital_id: UUID = Field(..., description="Hospital this location belongs to")
    parent_location_id: Optional[UUID] = Field(None, description="Parent location for hierarchy")
    path: Optional[str] = Field(None, description="Materialized path (e.g., '/main/floor3/room305')")
    location_type: str = Field(..., description="Type: warehouse, ward, department, storage")
    code: str = Field(..., description="Location code (unique per hospital)")
    name: str = Field(..., description="Location display name")
    description: Optional[str] = Field(None, description="Location notes")
    room: Optional[str] = Field(None, description="Room number")
    floor: Optional[int] = Field(None, description="Floor level")
    is_active: bool = Field(..., description="Whether location is active")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────────────────────────────────────────
# Vendor (Supplier)
# ─────────────────────────────────────────────────────────────

class InventoryVendorResponse(BaseModel):
    """Vendor/supplier reference."""
    vendor_id: UUID = Field(..., description="Vendor UUID")
    hospital_id: UUID = Field(..., description="Hospital this vendor belongs to")
    code: str = Field(..., description="Vendor code (unique per hospital)")
    name: str = Field(..., description="Company name")
    contact_name: Optional[str] = Field(None, description="Primary contact person")
    contact_email: Optional[str] = Field(None, description="Contact email")
    phone: Optional[str] = Field(None, description="Contact phone")
    tax_id: Optional[str] = Field(None, description="Tax identification number")
    payment_terms: Optional[str] = Field(None, description="Payment conditions")
    lead_time_days: int = Field(0, description="Average delivery time in days")
    address: Optional[str] = Field(None, description="Full address")
    notes: Optional[str] = Field(None, description="Internal notes")
    is_active: bool = Field(..., description="Whether vendor is active")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────────────────────────────────────────
# Item (Medical Supplies / Equipment)
# ─────────────────────────────────────────────────────────────

class InventoryItemResponse(BaseModel):
    """Detailed item view with stock information."""
    item_id: UUID = Field(..., description="Item UUID")
    hospital_id: UUID = Field(..., description="Hospital this item belongs to")
    category_id: UUID = Field(..., description="Category reference")
    sku: str = Field(..., description="Stock Keeping Unit (unique per hospital)")
    name: str = Field(..., description="Item display name")
    description: Optional[str] = Field(None, description="Detailed description")
    base_uom: str = Field(..., description="Base unit of measure (e.g., 'piece', 'box')")
    default_vendor_id: Optional[UUID] = Field(None, description="Preferred vendor")
    min_stock_level: float = Field(0.0, description="Reorder threshold")
    max_stock_level: Optional[float] = Field(None, description="Maximum capacity")
    safety_stock: float = Field(0.0, description="Buffer stock level")
    reorder_quantity: Optional[float] = Field(None, description="Suggested order quantity")
    cost_price: Optional[float] = Field(None, description="Unit cost for valuation")
    is_critical: bool = Field(False, description="High-priority item flag")
    department_type: Optional[str] = Field(None, description="'general', 'it', or 'both'")
    lead_time_days: int = Field(0, description="Procurement lead time")
    traceability_level: Optional[str] = Field(None, description="'none', 'batch', 'expiry', 'both'")
    purchase_uom: Optional[str] = Field(None, description="UOM for purchasing (if different)")
    purchase_uom_qty: float = Field(1.0, description="Conversion factor for purchase UOM")
    issue_uom: Optional[str] = Field(None, description="UOM for consumption")
    issue_uom_qty: float = Field(1.0, description="Conversion factor for issue UOM")
    item_attributes: dict = Field(default_factory=dict, description="Flexible custom fields")
    is_active: bool = Field(..., description="Soft delete / active status")
    total_stock: float = Field(0.0, description="Aggregated stock across all locations (computed)")
    category: Optional[InventoryCategoryResponse] = Field(None, description="Category details (expanded)")
    default_vendor: Optional[InventoryVendorResponse] = Field(None, description="Vendor details (expanded)")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class InventoryItemListResponse(BaseModel):
    """Condensed item for list views."""
    item_id: UUID = Field(..., description="Item UUID")
    sku: str = Field(..., description="Stock Keeping Unit")
    name: str = Field(..., description="Item display name")
    category_code: Optional[str] = Field(None, description="Category code")
    category_name: Optional[str] = Field(None, description="Category name (expanded)")
    base_uom: str = Field(..., description="Base unit of measure")
    cost_price: Optional[float] = Field(None, description="Unit cost")
    min_stock_level: float = Field(0.0, description="Reorder threshold")
    total_stock: float = Field(0.0, description="Total quantity across locations")
    is_critical: bool = Field(False, description="High-priority flag")
    is_active: bool = Field(..., description="Active status")

    model_config = ConfigDict(from_attributes=True)


class InventoryItemCreate(BaseModel):
    """Not used for read-only integration - kept for completeness."""
    pass


class InventoryItemUpdate(BaseModel):
    """Not used for read-only integration - kept for completeness."""
    pass


# ─────────────────────────────────────────────────────────────
# Stock Levels
# ─────────────────────────────────────────────────────────────

class InventoryStockResponse(BaseModel):
    """Stock level for a specific item at a specific location."""
    inventory_id: UUID = Field(..., description="Inventory record UUID")
    hospital_id: UUID = Field(..., description="Hospital")
    item_id: UUID = Field(..., description="Item reference")
    location_id: UUID = Field(..., description="Location where stock resides")
    quantity: float = Field(..., description="Current quantity on hand")
    reserved_quantity: float = Field(..., description="Allocated to open requisitions")
    available_quantity: float = Field(..., description="Available for new requests")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    # Expanded references (optional)
    item: Optional[InventoryItemResponse] = Field(None, description="Item details")
    location: Optional[InventoryLocationResponse] = Field(None, description="Location details")

    model_config = ConfigDict(from_attributes=True)


class LowStockAlert(BaseModel):
    """Item with low stock requiring attention."""
    item_id: UUID = Field(..., description="Item UUID")
    name: str = Field(..., description="Item name")
    sku: str = Field(..., description="Item SKU")
    location_id: Optional[UUID] = Field(None, description="Location (if specific)")
    location_name: Optional[str] = Field(None, description="Location name (expanded)")
    current_stock: float = Field(..., description="Current available quantity")
    min_stock_level: float = Field(..., description="Reorder threshold")
    deficit: float = Field(..., description="How much below threshold")
    category_name: Optional[str] = Field(None, description="Category for grouping")

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────────────────────────────────────────
# Query Parameters
# ─────────────────────────────────────────────────────────────

class ItemListQuery(BaseModel):
    """Query parameters for listing items."""
    hospital_id: UUID = Field(..., description="Hospital to query (auto-injected from JWT)")
    category_id: Optional[UUID] = Field(None, description="Filter by category")
    search: Optional[str] = Field(None, description="Search in name, SKU, description")
    is_active: bool = Field(True, description="Filter by active status")
    skip: int = Field(0, description="Pagination offset")
    limit: int = Field(100, description="Page size", le=500)

    model_config = ConfigDict(from_attributes=False)


class StockQuery(BaseModel):
    """Query parameters for stock levels."""
    hospital_id: UUID = Field(..., description="Hospital to query")
    item_id: Optional[UUID] = Field(None, description="Filter by specific item")
    location_id: Optional[UUID] = Field(None, description="Filter by specific location")
    low_stock_only: bool = Field(False, description="Only show items below min_stock_level")
    skip: int = Field(0, description="Pagination offset")
    limit: int = Field(100, description="Page size", le=500)

    model_config = ConfigDict(from_attributes=False)
