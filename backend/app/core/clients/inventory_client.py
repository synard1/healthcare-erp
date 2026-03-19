"""
Inventory API Client

Provides async HTTP client for communicating with the external Inventory Management System.
Uses JWT token forwarding for authentication and audit trail.
"""

import logging
from typing import Optional, Dict, Any, List
from uuid import UUID
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.config import settings

logger = logging.getLogger(__name__)


class InventoryAPIError(Exception):
    """Base exception for inventory API errors"""
    pass


class InventoryAPIConnectionError(InventoryAPIError):
    """Connection error to inventory API"""
    pass


class InventoryAPIAuthenticationError(InventoryAPIError):
    """Authentication/authorization error"""
    pass


class InventoryAPIResponseError(InventoryAPIError):
    """Invalid response from inventory API"""
    pass


class InventoryClient:
    """
    Async HTTP client for Inventory Management System API.

    Authentication: Forwards user's JWT token via Authorization header.
    The inventory system validates the JWT and extracts hospital_id for tenant isolation.

    Base URL: Configured via INVENTORY_API_URL environment variable
    Timeout: Configurable (default 30 seconds)
    Retries: Exponential backoff with 3 max attempts on connection errors
    """

    def __init__(self, base_url: Optional[str] = None, timeout: int = 30):
        """
        Initialize inventory client.

        Args:
            base_url: Inventory API base URL (e.g., http://localhost:8001)
                     If None, reads from INVENTORY_API_URL config
            timeout: Request timeout in seconds
        """
        self.base_url = base_url or settings.INVENTORY_API_URL
        if not self.base_url:
            raise ValueError(
                "INVENTORY_API_URL must be configured in environment variables"
            )

        self.timeout = timeout or settings.INVENTORY_API_TIMEOUT
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
        )
        logger.info(f"InventoryClient initialized with base_url: {self.base_url}")

    async def close(self):
        """Close HTTP client connections"""
        await self.client.aclose()

    def _get_auth_headers(self, jwt_token: str) -> Dict[str, str]:
        """
        Build authorization headers with user's JWT token.

        The inventory system will validate this token and extract hospital_id.
        """
        return {
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.RequestError, InventoryAPIConnectionError)),
        reraise=True
    )
    async def _request(
        self,
        method: str,
        endpoint: str,
        *,
        jwt_token: str,
        params: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Internal request handler with retry logic.

        Retries on connection errors (timeouts, network failures) with exponential backoff.
        Does NOT retry on 4xx/5xx responses - those are propagated to caller.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path (e.g., "/api/v1/items")
            jwt_token: User's JWT token to forward
            params: Query parameters
            json: Request body

        Returns:
            Response JSON as dict

        Raises:
            InventoryAPIAuthenticationError: 401/403 responses
            InventoryAPIResponseError: 4xx/5xx responses (except auth)
            InventoryAPIConnectionError: Connection failures after retries
        """
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        headers = self._get_auth_headers(jwt_token)

        try:
            logger.debug(f"Inventory API {method} {url} params={params}")
            response = await self.client.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=json
            )

            if response.status_code in (401, 403):
                error_detail = response.text
                logger.error(f"Inventory API auth error {response.status_code}: {error_detail}")
                raise InventoryAPIAuthenticationError(
                    f"Authentication failed: {response.status_code} - {error_detail}"
                )

            if response.status_code >= 400:
                error_detail = response.text
                logger.error(f"Inventory API error {response.status_code}: {error_detail}")
                raise InventoryAPIResponseError(
                    f"Inventory API returned {response.status_code}: {error_detail}"
                )

            response.raise_for_status()

            # Handle empty responses (204 No Content)
            if response.status_code == 204:
                return {}

            return response.json()

        except httpx.RequestError as e:
            logger.error(f"Connection error to inventory API: {e}")
            raise InventoryAPIConnectionError(f"Failed to connect: {e}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code in (401, 403):
                raise InventoryAPIAuthenticationError(f"Auth error: {e}")
            logger.error(f"HTTP error from inventory API: {e}")
            raise InventoryAPIResponseError(f"API error: {e}")

    # ─────────────────────────────────────────────────────────────
    # Items Endpoints
    # ─────────────────────────────────────────────────────────────

    async def get_items(
        self,
        hospital_id: UUID,
        jwt_token: str,
        *,
        category_id: Optional[UUID] = None,
        search: Optional[str] = None,
        is_active: bool = True,
        page: int = 1,
        page_size: int = 20,
    ) -> List[Dict[str, Any]]:
        """
        Get list of inventory items with aggregated stock levels.

        Args:
            hospital_id: User's hospital ID (for reference; inventory extracts from JWT)
            jwt_token: User's JWT token to forward
            category_id: Optional category filter
            search: Optional text search in name/SKU/description
            is_active: Filter by active status (default True)
            page: Page number (1-indexed)
            page_size: Items per page (max 100)

        Returns:
            List of item dicts with stock totals

        Raises:
            InventoryAPIError: On API failure
        """
        params = {
            "page": page,
            "page_size": min(page_size, 100),
        }
        if category_id:
            params["category_id"] = str(category_id)
        if search:
            params["search"] = search
        if is_active is not None:
            params["is_active"] = str(is_active).lower()

        response = await self._request(
            "GET",
            "/api/v1/items",
            jwt_token=jwt_token,
            params=params
        )
        return response if isinstance(response, list) else response.get("items", [])

    async def get_item(
        self,
        item_id: UUID,
        hospital_id: UUID,
        jwt_token: str
    ) -> Dict[str, Any]:
        """
        Get detailed item information including stock by location.

        Args:
            item_id: Item UUID
            hospital_id: User's hospital ID (for reference)
            jwt_token: User's JWT token

        Returns:
            Item dict with expanded details

        Raises:
            InventoryAPIError: On API failure
        """
        response = await self._request(
            "GET",
            f"/api/v1/items/{item_id}",
            jwt_token=jwt_token
        )
        return response

    # ─────────────────────────────────────────────────────────────
    # Stock Levels Endpoints
    # ─────────────────────────────────────────────────────────────

    async def get_stock_levels(
        self,
        hospital_id: UUID,
        jwt_token: str,
        *,
        item_id: Optional[UUID] = None,
        location_id: Optional[UUID] = None,
        page: int = 1,
        page_size: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Query stock levels with optional filters.

        Args:
            hospital_id: User's hospital ID
            jwt_token: User's JWT token
            item_id: Filter by specific item
            location_id: Filter by specific location
            page: Page number
            page_size: Items per page

        Returns:
            List of stock records with item and location expand
        """
        params = {
            "page": page,
            "page_size": min(page_size, 100),
        }
        if item_id:
            params["item_id"] = str(item_id)
        if location_id:
            params["location_id"] = str(location_id)

        response = await self._request(
            "GET",
            "/api/v1/inventory",
            jwt_token=jwt_token,
            params=params
        )
        return response if isinstance(response, list) else response.get("items", [])

    async def get_low_stock_alerts(
        self,
        hospital_id: UUID,
        jwt_token: str
    ) -> List[Dict[str, Any]]:
        """
        Get items where available quantity is below minimum threshold.

        Args:
            hospital_id: User's hospital ID
            jwt_token: User's JWT token

        Returns:
            List of low stock alert dicts with item and location context
        """
        response = await self._request(
            "GET",
            "/api/v1/inventory/low-stock",
            jwt_token=jwt_token,
            params={}
        )
        return response if isinstance(response, list) else response.get("alerts", [])

    # ─────────────────────────────────────────────────────────────
    # Reference Data Endpoints
    # ─────────────────────────────────────────────────────────────

    async def get_categories(
        self,
        hospital_id: UUID,
        jwt_token: str
    ) -> List[Dict[str, Any]]:
        """
        Get all item categories for the hospital.

        Returns hierarchical categories with path field for tree structure.
        """
        response = await self._request(
            "GET",
            "/api/v1/categories",
            jwt_token=jwt_token,
            params={}
        )
        return response if isinstance(response, list) else response.get("categories", [])

    async def get_locations(
        self,
        hospital_id: UUID,
        jwt_token: str
    ) -> List[Dict[str, Any]]:
        """
        Get all storage locations for the hospital.

        Returns hierarchical locations with path and location_type fields.
        """
        response = await self._request(
            "GET",
            "/api/v1/locations",
            jwt_token=jwt_token,
            params={}
        )
        return response if isinstance(response, list) else response.get("locations", [])

    async def health_check(self) -> Dict[str, Any]:
        """
        Check if inventory API is healthy.

        Returns:
            Dict with status info
        """
        try:
            response = await self.client.get(f"{self.base_url}/health")
            return {
                "status": "healthy" if response.status_code == 200 else "unhealthy",
                "code": response.status_code,
                "response": response.json() if response.status_code == 200 else response.text
            }
        except Exception as e:
            logger.error(f"Inventory health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }


# ─────────────────────────────────────────────────────────────
# Dependency Injection
# ─────────────────────────────────────────────────────────────

_inventory_client: Optional[InventoryClient] = None


def get_inventory_client() -> InventoryClient:
    """
    Get or create singleton inventory client instance.

    Used as FastAPI dependency: Depends(get_inventory_client)
    """
    global _inventory_client
    if _inventory_client is None:
        _inventory_client = InventoryClient()
    return _inventory_client


async def close_inventory_client():
    """Close inventory client on shutdown"""
    global _inventory_client
    if _inventory_client:
        await _inventory_client.close()
        _inventory_client = None
