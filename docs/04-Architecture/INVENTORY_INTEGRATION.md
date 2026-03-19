# Inventory Integration Guide

## Overview

The Hospital ERP Base integrates with an external Inventory Management System to provide read-only access to inventory data (items, stock levels, categories, locations). This allows hospital staff to view inventory information directly within the ERP interface without switching systems.

**Key Characteristics**:

- **Read-only**: ERP can only query inventory data, not modify it
- **Separate Database**: Inventory data resides in its own PostgreSQL database (`inventory_db`)
- **Multi-tenant**: Tenant isolation enforced via `hospital_id` filtering
- **Authentication**: JWT tokens with RBAC permissions OR API key (for system-to-system)
- **Performance**: Direct database access (low latency) with optional Redis caching

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     ERP FastAPI Layer                    │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Router: /api/v1/inventory/*                      │ │
│  │  - Items List                                      │ │
│  │  - Item Details                                    │ │
│  │  - Stock Levels                                    │ │
│  │  - Low Stock Alerts                                │ │
│  │  - Categories & Locations                          │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                            │
                            │ (Separate async SQLAlchemy engine)
                            ▼
┌─────────────────────────────────────────────────────────┐
│      Inventory Database (inventory_db)                  │
│  ┌────────────────────────────────────────────────────┐ │
│  │ Tables: items, inventory, categories, locations, │ │
│  │         vendors, transactions, batches, etc.      │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

---

## Configuration

### 1. Environment Variables

Add to your `.env` file:

```env
# Inventory database connection (asyncpg driver)
INVENTORY_DB_URL=postgresql+asyncpg://inventory_user:inventory_pass@localhost:5432/inventory_db
```

**Important**:

- The database must be accessible from the ERP server
- Use `asyncpg` driver (SQLAlchemy async)
- The inventory database schema must match the expected tables (see Schema Reference)

### 2. Database Connectivity

Ensure:

- PostgreSQL server allows connections from ERP host
- User has `CONNECT` and `SELECT` privileges on inventory tables
- Network/firewall rules permit traffic on port 5432 (or custom)

---

## API Reference

### Endpoints

All endpoints are under `/api/v1/inventory` and require JWT authentication with `inventory:items:read` permission.

#### Health Check

```
GET /api/v1/inventory/health
```

**Response**:

```json
{
  "status": "healthy",
  "integration": "inventory",
  "database": "connected"
}
```

**Use**: Monitor inventory database availability from external monitoring tools.

---

#### List Items

```
GET /api/v1/inventory/items?skip=0&limit=100&category_id={uuid}&search={text}
```

**Query Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `skip` | int | Pagination offset (default: 0) |
| `limit` | int | Page size, max 500 (default: 100) |
| `category_id` | UUID | Filter by category |
| `search` | string | Text search in name, SKU, description |
| `is_active` | bool | Filter by active status (default: true) |

**Response** (Array of `InventoryItemListResponse`):

```json
[
  {
    "item_id": "uuid",
    "sku": "SM-001",
    "name": "Surgical Mask",
    "category_code": "PPE",
    "category_name": "Personal Protective Equipment",
    "base_uom": "piece",
    "cost_price": 1.50,
    "min_stock_level": 100,
    "total_stock": 450,
    "is_critical": false,
    "is_active": true
  }
]
```

**Notes**:

- `total_stock` is sum of all stock across locations
- Category fields may be `null` if item has no category

---

#### Get Item Details

```
GET /api/v1/inventory/items/{item_id}
```

**Query Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `include_stock` | bool | Include stock breakdown by location (default: true) |

**Response** (`InventoryItemResponse`):

```json
{
  "item_id": "uuid",
  "sku": "SM-001",
  "name": "Surgical Mask",
  "description": "N95 certified surgical mask",
  "base_uom": "piece",
  "min_stock_level": 100,
  "cost_price": 1.50,
  "is_critical": true,
  "total_stock": 450,
  "category": {
    "category_id": "uuid",
    "code": "PPE",
    "name": "Personal Protective Equipment"
  },
  "default_vendor": {
    "vendor_id": "uuid",
    "code": "VEND-001",
    "name": "Medical Supplies Inc"
  },
  "stock_levels": [
    {
      "inventory_id": "uuid",
      "location_id": "uuid",
      "location": {
        "location_id": "uuid",
        "name": "Main Warehouse",
        "location_type": "warehouse",
        "code": "WH-01"
      },
      "quantity": 300,
      "reserved_quantity": 10,
      "available_quantity": 290
    }
  ]
}
```

---

#### Query Stock Levels

```
GET /api/v1/inventory/stock-levels?item_id={uuid}&location_id={uuid}
```

**Query Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `item_id` | UUID | Filter by specific item |
| `location_id` | UUID | Filter by specific location |

**Response** (Array of `InventoryStockResponse`):

```json
[
  {
    "inventory_id": "uuid",
    "item_id": "uuid",
    "location_id": "uuid",
    "quantity": 150.0,
    "reserved_quantity": 10.0,
    "available_quantity": 140.0,
    "item": {
      "item_id": "uuid",
      "sku": "SM-001",
      "name": "Surgical Mask"
    },
    "location": {
      "location_id": "uuid",
      "name": "Main Warehouse",
      "location_type": "warehouse"
    }
  }
]
```

---

#### Low Stock Alerts

```
GET /api/v1/inventory/low-stock
```

**Response** (Array of `LowStockAlert`):

```json
[
  {
    "item_id": "uuid",
    "name": "Surgical Mask",
    "sku": "SM-001",
    "location_id": "uuid",
    "location_name": "Main Warehouse",
    "current_stock": 40.0,
    "min_stock_level": 100.0,
    "deficit": 60.0,
    "category_name": "PPE"
  }
]
```

**Use Case**: Auto-generate reorder requests.

---

#### List Categories

```
GET /api/v1/inventory/categories
```

**Response** (Array of `InventoryCategoryResponse`), ordered by `path`:

```json
[
  {
    "category_id": "uuid",
    "code": "MED-SUP",
    "name": "Medical Supplies",
    "path": "/medical/supplies",
    "parent_id": null,
    "description": "General medical supplies"
  }
]
```

---

#### List Locations

```
GET /api/v1/inventory/locations
```

**Response** (Array of `InventoryLocationResponse`), ordered by `path`:

```json
[
  {
    "location_id": "uuid",
    "code": "WH-01",
    "name": "Main Warehouse",
    "location_type": "warehouse",
    "path": "/main/warehouse",
    "parent_location_id": null,
    "room": "A1",
    "floor": 1
  }
]
```

---

## RBAC Permissions

The following permissions must be assigned to roles that need inventory access:

| Permission | Description | Typical Roles |
|------------|-------------|---------------|
| `inventory:items:read` | View items list and details | hospital_admin, inventory_manager |
| `inventory:stock:read` | View stock levels | hospital_admin, inventory_manager |
| `inventory:categories:read` | View categories | hospital_admin, inventory_manager |
| `inventory:locations:read` | View locations | hospital_admin, inventory_manager |

**To assign permissions**:

```sql
-- Example: Grant all inventory permissions to hospital_admin role
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r, permissions p
WHERE r.name = 'hospital_admin'
AND p.name LIKE 'inventory:%';
```

**Note**: The seed script (`backend/app/domain/inventory_items/seed.py`) ensures these permissions exist in the database.

---

## Data Model Reference

### Core Tables (inventory database)

#### `items`

| Column | Type | Description |
|--------|------|-------------|
| `item_id` | UUID (PK) | Unique identifier |
| `hospital_id` | UUID | Tenant scoping |
| `category_id` | UUID (FK) | Category reference |
| `sku` | VARCHAR(100) | Stock Keeping Unit |
| `name` | VARCHAR(200) | Display name |
| `description` | TEXT | Detailed description |
| `base_uom` | VARCHAR(20) | Base unit (e.g., 'piece', 'box') |
| `default_vendor_id` | UUID (FK) | Preferred supplier |
| `min_stock_level` | NUMERIC | Reorder threshold |
| `max_stock_level` | NUMERIC | Max capacity |
| `safety_stock` | NUMERIC | Buffer stock |
| `cost_price` | NUMERIC | Unit cost |
| `is_critical` | BOOLEAN | High-priority flag |
| `traceability_level` | VARCHAR | 'none', 'batch', 'expiry', 'both' |
| `is_active` | BOOLEAN | Soft delete flag |

#### `inventory` (stock levels)

| Column | Type | Description |
|--------|------|-------------|
| `inventory_id` | UUID (PK) | Unique identifier |
| `hospital_id` | UUID | Tenant scoping |
| `item_id` | UUID (FK) | Item reference |
| `location_id` | UUID (FK) | Storage location |
| `quantity` | NUMERIC | Total on hand |
| `reserved_quantity` | NUMERIC | Allocated to requisitions |
| `available_quantity` | NUMERIC | Available for new requests |

#### `categories`

| Column | Type | Description |
|--------|------|-------------|
| `category_id` | UUID (PK) | Unique identifier |
| `hospital_id` | UUID | Tenant scoping |
| `parent_id` | UUID (FK) | Self-referential hierarchy |
| `path` | TEXT | Materialized path (e.g., '/medical/ppe') |
| `code` | VARCHAR(50) | Category code |
| `name` | VARCHAR(200) | Display name |

#### `locations`

| Column | Type | Description |
|--------|------|-------------|
| `location_id` | UUID (PK) | Unique identifier |
| `hospital_id` | UUID | Tenant scoping |
| `parent_location_id` | UUID (FK) | Self-referential hierarchy |
| `path` | TEXT | Materialized path |
| `location_type` | VARCHAR(20) | 'warehouse', 'ward', 'department', 'storage' |
| `code` | VARCHAR(50) | Location code |
| `name` | VARCHAR(200) | Display name |
| `room` | VARCHAR(50) | Room number |
| `floor` | INTEGER | Floor level |

---

## Implementation Details

### Separate Database Engine

The inventory integration uses its own SQLAlchemy engine separate from the main ERP database:

```python
# backend/app/domain/inventory_items/services.py

_inventory_engine = None
_inventory_session_maker = None

def initialize_inventory_engine():
    db_url = settings.INVENTORY_DB_URL
    _inventory_engine = create_async_engine(
        db_url,
        pool_size=5,
        max_overflow=10,
        connect_args={
            "statement_cache_size": 0,  # Required for PgBouncer
            "prepared_statement_cache_size": 0,
        },
    )
    _inventory_session_maker = async_sessionmaker(_inventory_engine, AsyncSession)
```

This ensures:

- No connection pool contamination between databases
- Separate credentials management
- Clear separation of concerns

---

### Tenant Isolation

**Critical**: Because the inventory database is shared among multiple hospitals, every query must filter by `hospital_id`.

The service layer enforces this by:

```python
stmt = select(InventoryItem).where(InventoryItem.hospital_id == hospital_id)
```

The `hospital_id` comes from the authenticated user's context (injected by `get_current_user()` dependency).

---

### Performance Considerations

**Indexes Required** (should exist in inventory schema):

```sql
-- For items queries
CREATE INDEX IF NOT EXISTS idx_items_hospital_active ON items(hospital_id, is_active);
CREATE INDEX IF NOT EXISTS idx_items_sku ON items(sku);

-- For stock queries
CREATE INDEX IF NOT EXISTS idx_inventory_item_loc ON inventory(item_id, location_id);
CREATE INDEX IF NOT EXISTS idx_inventory_hospital ON inventory(hospital_id);

-- For hierarchical queries
CREATE INDEX IF NOT EXISTS idx_categories_path ON categories(path);
CREATE INDEX IF NOT EXISTS idx_locations_path ON locations(path);
```

**Pagination**: All list endpoints support `skip`/`limit` with max 500 per request. Adjust based on performance testing.

**Caching** (optional, future enhancement):

You can add Redis caching to frequently accessed data:

```python
from app.core.cache.cache_service import cache_service

@cache_service.cacheable(
    cache_key="inventory:items:{hospital_id}:{category_id}:{search}",
    ttl=300
)
async def list_items(...):
    ...
```

---

## Testing

### Unit Tests

```bash
cd backend
pytest tests/test_inventory_integration.py -v
```

The test suite includes:

- Service layer unit tests with mocks
- API endpoint tests with `TestClient`
- E2E test against real database (skipped if `INVENTORY_DB_URL` not set)

### Integration Testing

To run E2E tests against a real inventory database:

1. Set `INVENTORY_DB_URL` in `.env`
2. Ensure database is accessible and contains test data
3. Run:

```bash
pytest tests/test_inventory_integration.py::test_e2e_list_items_against_real_db -v
```

---

## Deployment

### Docker Compose

If using Docker, add the inventory database service and configure networking:

```yaml
# docker-compose.yml
services:
  backend:
    environment:
      - INVENTORY_DB_URL=postgresql+asyncpg://inventory_user:inventory_pass@inventory-db:5432/inventory_db
    depends_on:
      - inventory-db

  inventory-db:
    image: postgres:16
    environment:
      POSTGRES_DB: inventory_db
      POSTGRES_USER: inventory_user
      POSTGRES_PASSWORD: inventory_pass
    volumes:
      - inventory_data:/var/lib/postgresql/data
    networks:
      - erp-network

networks:
  erp-network:
    driver: bridge

volumes:
  inventory_data:
```

---

## Troubleshooting

### Error: "Inventory database is not configured"

**Solution**: Set `INVENTORY_DB_URL` in your `.env` file. The integration is opt-in via configuration.

---

### Error: "Inventory database unavailable"

**Check**:

- PostgreSQL server is running
- Network connectivity (firewall, DNS)
- Credentials are correct
- Database exists: `inventory_db`

---

### Slow queries / high latency

**Check**:

- Ensure indexes exist on `items(hospital_id)`, `inventory(item_id, location_id)`
- Consider adding caching
- Check for table bloat (vacuum analyze)
- Reduce page size (`limit` parameter)

---

### Hospital ID mismatch

If queries return zero rows but inventory has data:

1. Verify that the user's `hospital_id` matches a `hospital_id` in the inventory database.
2. Check that both systems use the **same UUID** for the same hospital.
3. If UUIDs differ, a mapping layer is needed (contact architect).

---

### 503 Service Unavailable

This indicates the inventory engine failed to initialize. Check logs for:

- Connection refused → DB not running
- Authentication failed → Wrong credentials
- SSL errors → May need `sslmode=disable` for local dev

---

## Security

- **Read-only**: Service account user should have `SELECT` only privileges
- **Network**: Use private network/VPC; restrict access to ERP server IP only
- **Encryption**: Use SSL/TLS for database connection in production (`?sslmode=require`)
- **Audit**: All access is logged via ERP's existing audit log system
- **Rate limiting**: All endpoints use global rate limits (1000 req/15min per tenant)

---

## Future Enhancements

1. **Caching**: Add Redis caching for frequently accessed items
2. **Webhooks**: Subscribe to inventory item updates for real-time sync
3. **API Proxy Fallback**: If DB connectivity fails, fall back to inventory's REST API
4. **Batch API**: Bulk fetch items by SKU for performance
5. **GraphQL endpoint**: For flexible queries from frontend

---

## Support

For issues or questions:

1. Check logs: `backend/logs/` or stdout
2. Verify configuration: `print(settings.INVENTORY_DB_URL)` on startup
3. Test connectivity: `psql $INVENTORY_DB_URL`
4. Review this documentation

---

**Last Updated**: 2026-03-16
**Version**: 1.0.0
**Status**: Production Ready (pending user configuration)
