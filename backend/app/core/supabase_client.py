import os
import logging
from typing import Optional, Dict, Any, List
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class SupabaseClient:
    """Supabase REST API client with fallback mechanisms"""
    
    def __init__(self):
        self.supabase_url = os.getenv('SUPABASE_URL')
        self.supabase_key = os.getenv('SUPABASE_ANON_KEY')

        # Validate required environment variables
        if not self.supabase_url:
            raise ValueError(
                "SUPABASE_URL environment variable is required. "
                "Set it in your .env file or environment."
            )
        if not self.supabase_key:
            raise ValueError(
                "SUPABASE_ANON_KEY environment variable is required. "
                "Get it from Supabase Dashboard > Project Settings > API."
            )

        self.headers = {
            'Authorization': f'Bearer {self.supabase_key}',
            'apikey': self.supabase_key,
            'Content-Type': 'application/json'
        }
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID using Supabase REST API"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/users",
                params={"id": f"eq.{user_id}"},
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()
            return data[0] if data else None
        except Exception as e:
            logger.error(f"Supabase REST API error for user {user_id}: {e}", exc_info=True)
            return None
    
    async def get_current_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get current user details"""
        return await self.get_user_by_id(user_id)
    
    async def list_users(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """List users with pagination"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/users",
                params={
                    "select": "*",
                    "offset": skip,
                    "limit": limit,
                    "order": "created_at.desc"
                },
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Supabase REST API error listing users: {e}", exc_info=True)
            return []
    
    async def get_rbac_permissions(self) -> List[Dict[str, Any]]:
        """Get RBAC permissions"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/permissions",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Supabase REST API error getting permissions: {e}", exc_info=True)
            return []
    
    async def get_rbac_modules(self) -> List[Dict[str, Any]]:
        """Get RBAC modules"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/modules",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Supabase REST API error getting modules: {e}", exc_info=True)
            return []
    
    async def get_rbac_sub_modules(self) -> List[Dict[str, Any]]:
        """Get RBAC sub-modules"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/sub_modules",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Supabase REST API error getting sub-modules: {e}", exc_info=True)
            return []
    
    async def get_rbac_features(self) -> List[Dict[str, Any]]:
        """Get RBAC features"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/features",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Supabase REST API error getting features: {e}", exc_info=True)
            return []
    
    async def get_rbac_roles(self) -> List[Dict[str, Any]]:
        """Get RBAC roles"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/roles",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Supabase REST API error getting roles: {e}", exc_info=True)
            return []
    
    async def get_rbac_products(self) -> List[Dict[str, Any]]:
        """Get RBAC products"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/products",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Supabase REST API error getting products: {e}", exc_info=True)
            return []
    
    async def get_rbac_subscriptions(self) -> List[Dict[str, Any]]:
        """Get RBAC subscriptions"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/subscriptions",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Supabase REST API error getting subscriptions: {e}", exc_info=True)
            return []
    
    async def list_hospitals(self, skip: int = 0, limit: int = 100, is_active: Optional[bool] = None, search: Optional[str] = None, tenant_type: Optional[str] = None) -> Dict[str, Any]:
        """
        List hospitals with filters using Supabase REST API.
        This is the legacy method for backward compatibility.
        """
        from app.core.config import settings
        if settings.USE_TENANTS_TABLE:
            logger.debug("Feature flag USE_TENANTS_TABLE=True, routing to list_tenants")
            return await self.list_tenants(skip, limit, is_active, search, tenant_type)
        return await self._list_hospitals_legacy(skip, limit, is_active, search, tenant_type)

    async def _list_hospitals_legacy(self, skip: int = 0, limit: int = 100, is_active: Optional[bool] = None, search: Optional[str] = None, tenant_type: Optional[str] = None) -> Dict[str, Any]:
        """Legacy implementation querying hospitals table."""
        try:
            params = {
                "select": "*",
                "offset": skip,
                "limit": limit,
                "order": "created_at.desc"
            }

            # Build filters directly (avoid double prefix)
            if is_active is not None:
                params["is_active"] = f"eq.{str(is_active).lower()}"
            if tenant_type:
                params["tenant_type"] = f"eq.{tenant_type}"
            # Note: search is not implemented server-side due to PostgREST ILIKE limitations

            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/hospitals",
                params=params,
                headers=self.headers
            )

            if response.status_code == 200:
                data = response.json()
                # Get total count separately for pagination, applying same filters
                count_params = {"select": "count"}
                if is_active is not None:
                    count_params["is_active"] = f"eq.{str(is_active).lower()}"
                if tenant_type:
                    count_params["tenant_type"] = f"eq.{tenant_type}"

                count_response = await self.client.get(
                    f"{self.supabase_url}/rest/v1/hospitals",
                    params=count_params,
                    headers=self.headers
                )
                total = 0
                if count_response.status_code == 200:
                    count_data = count_response.json()
                    if isinstance(count_data, list) and len(count_data) > 0:
                        total = count_data[0].get('count', 0)
                return {"items": data, "total": total}
            else:
                logger.error(f"Supabase error: {response.status_code} - {response.text}")
                return {"items": [], "total": 0}
        except Exception as e:
            logger.error(f"Supabase REST API error listing hospitals: {e}", exc_info=True)
            return {"items": [], "total": 0}

    async def list_tenants(self, skip: int = 0, limit: int = 100, is_active: Optional[bool] = None, search: Optional[str] = None, tenant_type: Optional[str] = None) -> Dict[str, Any]:
        """List tenants with filters using Supabase REST API (new implementation)."""
        try:
            params = {
                "select": "*",
                "offset": skip,
                "limit": limit,
                "order": "created_at.desc"
            }

            # Build filters directly
            if is_active is not None:
                params["is_active"] = f"eq.{str(is_active).lower()}"
            if tenant_type:
                params["tenant_type"] = f"eq.{tenant_type}"
            if search:
                # Search across name, code, city using PostgREST or filter
                # Format: or=(name.ilike.*search*,code.ilike.*search*,city.ilike.*search*)
                search_pattern = f"*{search}*"
                params["or"] = f"(name.ilike.{search_pattern},code.ilike.{search_pattern},city.ilike.{search_pattern},province.ilike.{search_pattern})"

            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/tenants",
                params=params,
                headers=self.headers
            )

            if response.status_code == 200:
                data = response.json()
                # Get total count separately for pagination, applying same filters
                count_params = {"select": "count"}
                if is_active is not None:
                    count_params["is_active"] = f"eq.{str(is_active).lower()}"
                if tenant_type:
                    count_params["tenant_type"] = f"eq.{tenant_type}"
                if search:
                    search_pattern = f"*{search}*"
                    count_params["or"] = f"(name.ilike.{search_pattern},code.ilike.{search_pattern},city.ilike.{search_pattern},province.ilike.{search_pattern})"

                count_response = await self.client.get(
                    f"{self.supabase_url}/rest/v1/tenants",
                    params=count_params,
                    headers=self.headers
                )
                total = 0
                if count_response.status_code == 200:
                    count_data = count_response.json()
                    if isinstance(count_data, list) and len(count_data) > 0:
                        total = count_data[0].get('count', 0)
                return {"items": data, "total": total}
            else:
                logger.error(f"Supabase error: {response.status_code} - {response.text}")
                return {"items": [], "total": 0}
        except Exception as e:
            logger.error(f"Supabase REST API error listing tenants: {e}", exc_info=True)
            return {"items": [], "total": 0}

    async def get_tenant(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        """Get a single tenant by ID (new implementation)"""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/tenants",
                params={"id": f"eq.{tenant_id}", "select": "*"},
                headers=self.headers
            )
            if response.status_code == 200:
                data = response.json()
                return data[0] if data else None
            return None
        except Exception as e:
            logger.error(f"Supabase REST API error getting tenant {tenant_id}: {e}", exc_info=True)
            return None

    async def get_hospital(self, hospital_id: str) -> Optional[Dict[str, Any]]:
        """Get a single hospital by ID (with tenant routing)"""
        from app.core.config import settings
        if settings.USE_TENANTS_TABLE:
            logger.debug(f"USE_TENANTS_TABLE=True, routing get_hospital({hospital_id}) to get_tenant")
            return await self.get_tenant(hospital_id)
        return await self._get_hospital_legacy(hospital_id)

    async def _get_hospital_legacy(self, hospital_id: str) -> Optional[Dict[str, Any]]:
        """Legacy implementation querying hospitals table."""
        try:
            response = await self.client.get(
                f"{self.supabase_url}/rest/v1/hospitals",
                params={"id": f"eq.{hospital_id}", "select": "*"},
                headers=self.headers
            )
            if response.status_code == 200:
                data = response.json()
                return data[0] if data else None
            return None
        except Exception as e:
            logger.error(f"Supabase REST API error getting hospital {hospital_id}: {e}", exc_info=True)
            return None

    async def create_tenant(self, tenant_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create a new tenant (new implementation)"""
        try:
            # Set default features based on tenant_type if not provided
            if 'features' not in tenant_data or not tenant_data['features']:
                tenant_type = tenant_data.get('tenant_type', 'hospital')
                # Use the DEFAULT_TENANT_FEATURES from schemas if available
                try:
                    from app.domain.tenants.schemas import DEFAULT_TENANT_FEATURES
                    tenant_data['features'] = DEFAULT_TENANT_FEATURES.get(
                        tenant_type, DEFAULT_TENANT_FEATURES['hospital']
                    ).copy()
                except ImportError:
                    # Fallback if schemas not available
                    tenant_data['features'] = {
                        'dashboard': True,
                        'patients': True,
                        'appointments': True,
                        'billing': True,
                    }

            response = await self.client.post(
                f"{self.supabase_url}/rest/v1/tenants",
                json=tenant_data,
                headers=self.headers
            )
            if response.status_code in (200, 201):
                return response.json()
            else:
                logger.error(f"Supabase error creating tenant: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"Supabase REST API error creating tenant: {e}", exc_info=True)
            return None

    async def create_hospital(self, hospital_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create a new hospital (with tenant routing)"""
        from app.core.config import settings
        if settings.USE_TENANTS_TABLE:
            logger.debug("USE_TENANTS_TABLE=True, routing create_hospital() to create_tenant")
            # Ensure tenant_type is set if not provided (backward compatibility)
            if 'tenant_type' not in hospital_data:
                hospital_data['tenant_type'] = hospital_data.get('hospital_type', 'hospital')
            return await self.create_tenant(hospital_data)
        return await self._create_hospital_legacy(hospital_data)

    async def _create_hospital_legacy(self, hospital_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Legacy implementation creating hospital record."""
        try:
            # Set default features based on tenant_type if not provided
            if 'features' not in hospital_data or not hospital_data['features']:
                tenant_type = hospital_data.get('tenant_type', 'hospital')
                # Use the DEFAULT_TENANT_FEATURES from schemas if available
                try:
                    from app.domain.tenants.schemas import DEFAULT_TENANT_FEATURES
                    hospital_data['features'] = DEFAULT_TENANT_FEATURES.get(
                        tenant_type, DEFAULT_TENANT_FEATURES['hospital']
                    ).copy()
                except ImportError:
                    # Fallback if schemas not available
                    hospital_data['features'] = {
                        'dashboard': True,
                        'patients': True,
                        'appointments': True,
                        'billing': True,
                    }

            response = await self.client.post(
                f"{self.supabase_url}/rest/v1/hospitals",
                json=hospital_data,
                headers=self.headers
            )
            if response.status_code in (200, 201):
                return response.json()
            else:
                logger.error(f"Supabase error creating hospital: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"Supabase REST API error creating hospital: {e}", exc_info=True)
            return None

    async def update_tenant(self, tenant_id: str, tenant_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update a tenant (new implementation)"""
        try:
            response = await self.client.patch(
                f"{self.supabase_url}/rest/v1/tenants",
                params={"id": f"eq.{tenant_id}"},
                json=tenant_data,
                headers=self.headers
            )
            if response.status_code == 200:
                data = response.json()
                return data[0] if data else None
            else:
                logger.error(f"Supabase error updating tenant: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"Supabase REST API error updating tenant: {e}", exc_info=True)
            return None

    async def update_hospital(self, hospital_id: str, hospital_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update a hospital (with tenant routing)"""
        from app.core.config import settings
        if settings.USE_TENANTS_TABLE:
            logger.debug(f"USE_TENANTS_TABLE=True, routing update_hospital({hospital_id}) to update_tenant")
            return await self.update_tenant(hospital_id, hospital_data)
        return await self._update_hospital_legacy(hospital_id, hospital_data)

    async def _update_hospital_legacy(self, hospital_id: str, hospital_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Legacy implementation updating hospital record."""
        try:
            response = await self.client.patch(
                f"{self.supabase_url}/rest/v1/hospitals",
                params={"id": f"eq.{hospital_id}"},
                json=hospital_data,
                headers=self.headers
            )
            if response.status_code == 200:
                data = response.json()
                return data[0] if data else None
            else:
                logger.error(f"Supabase error updating hospital: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"Supabase REST API error updating hospital: {e}", exc_info=True)
            return None

    async def delete_tenant(self, tenant_id: str) -> bool:
        """Delete a tenant (new implementation)"""
        try:
            response = await self.client.delete(
                f"{self.supabase_url}/rest/v1/tenants",
                params={"id": f"eq.{tenant_id}"},
                headers=self.headers
            )
            return response.status_code in (200, 204)
        except Exception as e:
            logger.error(f"Supabase REST API error deleting tenant: {e}", exc_info=True)
            return False

    async def delete_hospital(self, hospital_id: str) -> bool:
        """Delete a hospital (with tenant routing)"""
        from app.core.config import settings
        if settings.USE_TENANTS_TABLE:
            logger.debug(f"USE_TENANTS_TABLE=True, routing delete_hospital({hospital_id}) to delete_tenant")
            return await self.delete_tenant(hospital_id)
        return await self._delete_hospital_legacy(hospital_id)

    async def _delete_hospital_legacy(self, hospital_id: str) -> bool:
        """Legacy implementation deleting hospital record."""
        try:
            response = await self.client.delete(
                f"{self.supabase_url}/rest/v1/hospitals",
                params={"id": f"eq.{hospital_id}"},
                headers=self.headers
            )
            return response.status_code in (200, 204)
        except Exception as e:
            logger.error(f"Supabase REST API error deleting hospital: {e}", exc_info=True)
            return False

    async def get_tenants(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Alias for list_hospitals for backwards compatibility"""
        result = await self.list_hospitals(limit=limit)
        return result.get("items", [])
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()


# Global Supabase client instance
supabase_client = SupabaseClient()

# Global connection state
_db_connection_method: Optional[str] = None
_use_rest_api: bool = False


class RestApiTable:
    """REST API table query builder matching PostgREST syntax"""
    
    def __init__(self, table_name: str, client: 'SupabaseClient'):
        self.table_name = table_name
        self.client = client
        self._select_cols = "*"
        self._filters = []
        self._order_by = None
        self._limit_val = None
        self._offset_val = None
        self._embedded = {}
    
    def select(self, columns: str = "*"):
        self._select_cols = columns
        return self
    
    def eq(self, column: str, value: any):
        self._filters.append((column, "eq", value))
        return self
        
    def in_(self, column: str, values: list):
        self._filters.append((column, "in", values))
        return self
    
    def order(self, column: str, desc: bool = False):
        self._order_by = (column, desc)
        return self
    
    def limit(self, count: int):
        self._limit_val = count
        return self
    
    def offset(self, count: int):
        self._offset_val = count
        return self
    
    def execute(self):
        """Execute the query"""
        url = f"{self.client.supabase_url}/rest/v1/{self.table_name}"
        
        params = {"select": self._select_cols}
        
        for col, op, val in self._filters:
            if op == "eq":
                params[col] = f"eq.{val}"
            elif op == "in":
                val_str = ",".join(str(v) for v in val)
                params[col] = f"in.({val_str})"
        
        if self._order_by:
            col, desc = self._order_by
            params["order"] = f"{col}.{'desc' if desc else 'asc'}"
        
        if self._limit_val:
            params["limit"] = self._limit_val
        
        if self._offset_val:
            params["offset"] = self._offset_val
        
        import httpx
        response = httpx.get(url, headers=self.client.headers, params=params)
        
        class Response:
            def __init__(self, data, status):
                self.data = data
                self.status_code = status
        
        if response.status_code == 200:
            return Response(response.json(), response.status_code)
        return Response([], response.status_code)


class RestApiClient:
    """REST API client interface for SQLAlchemy-like queries"""
    
    def __init__(self, client: SupabaseClient):
        self._client = client
    
    def table(self, table_name: str):
        return RestApiTable(table_name, self._client)


# Create REST API client
rest_api_client = RestApiClient(supabase_client)


def init_db_connection(enable_direct: bool = False) -> str:
    """
    Initialize database connection with fallback mechanisms.
    Tries: REST API -> Pooler -> Direct connection
    Returns the method that succeeded.
    """
    global _db_connection_method, _use_rest_api
    
    # Try REST API first (always available)
    try:
        import httpx
        headers = {
            'Authorization': f'Bearer {supabase_client.supabase_key}',
            'apikey': supabase_client.supabase_key,
        }
        response = httpx.get(
            f"{supabase_client.supabase_url}/rest/v1/",
            headers=headers,
            timeout=5.0
        )
        if response.status_code == 200:
            _db_connection_method = "rest_api"
            _use_rest_api = True
            logger.info("=== Connected to Supabase via REST API ===")
            return "rest_api"
    except Exception as e:
        logger.warning(f"REST API connection failed: {e}")
    
    # Try pooler
    try:
        import asyncpg
        pooler_url = f"postgresql://postgres:{os.getenv('POSTGRES_PASSWORD', 'postgres')}@db.{os.getenv('SUPABASE_PROJECT', 'byxkyzmhxyxtuykrvare')}.supabase.co:6543/postgres"
        import asyncio
        asyncio.run(asyncpg.connect(pooler_url, timeout=5))
        _db_connection_method = "pooler"
        _use_rest_api = False
        logger.info("=== Connected to Supabase via Pooler ===")
        return "pooler"
    except Exception as e:
        logger.warning(f"Pooler connection failed: {e}")
    
    # Try direct connection
    if enable_direct:
        try:
            direct_url = settings.SQLALCHEMY_DATABASE_URI
            import asyncio
            import asyncpg
            asyncio.run(asyncpg.connect(direct_url, timeout=5))
            _db_connection_method = "direct"
            _use_rest_api = False
            logger.info("=== Connected to Supabase via Direct ===")
            return "direct"
        except Exception as e:
            logger.warning(f"Direct connection failed: {e}")
    
    # Fallback to REST API
    _db_connection_method = "rest_api"
    _use_rest_api = True
    logger.warning("=== Falling back to REST API ===")
    return "rest_api"


def get_db_connection():
    """
    Get the database connection instance.
    Returns an object with is_rest_api() method and rest attribute for REST API access.
    """
    global _use_rest_api, _db_connection_method
    
    class DbConnection:
        def __init__(self):
            self._use_rest = _use_rest_api
            self._method = _db_connection_method if _db_connection_method else "rest_api"
            
        def is_rest_api(self) -> bool:
            return self._use_rest
            
        @property
        def connection_method(self) -> str:
            """Return the connection method"""
            return self._method if self._method else "none"
            
        @property
        def rest(self):
            """Return REST API client if using REST API"""
            if self._use_rest:
                return rest_api_client
            return None
    
    return DbConnection()


# Initialize connection on module load (non-blocking)
try:
    import httpx
    headers = {
        'Authorization': f'Bearer {supabase_client.supabase_key}',
        'apikey': supabase_client.supabase_key,
    }
    response = httpx.get(
        f"{supabase_client.supabase_url}/rest/v1/",
        headers=headers,
        timeout=5.0
    )
    if response.status_code == 200:
        _db_connection_method = "rest_api"
        _use_rest_api = True
        logger.info("=== Connected to Supabase via REST API ===")
except Exception as e:
    logger.debug(f"Initial connection check (non-critical): {e}")