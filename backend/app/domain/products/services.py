"""
Products Services - Product Suite management using Supabase REST API.
Provides product catalog with pricing, features, and multi-tenancy.
"""

import uuid
import logging
from typing import List, Optional, Dict, Any
from app.core.supabase_client import supabase_client
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.core.cache.cache_keys import CacheKeys, CacheTTL
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException, ConflictException

logger = logging.getLogger(__name__)


def _product_from_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Convert Supabase product dict to response format matching frontend ProductResponse"""
    return {
        "id": data.get("id"),
        "name": data.get("name"),
        "sku": data.get("sku"),
        "description": data.get("description"),
        "icon": data.get("icon"),
        "is_active": data.get("is_active", True),
        "is_core": data.get("is_core", False),
        "sort_order": data.get("sort_order", 0),
        "price_monthly": data.get("price_monthly"),
        "price_yearly": data.get("price_yearly"),
        "created_at": data.get("created_at"),
        "updated_at": data.get("updated_at"),
        # Modules would be joined separately if needed
        "modules": [],
    }


def _category_from_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Convert Supabase category dict to response format"""
    return {
        "id": data.get("id"),
        "name": data.get("name"),
        "code": data.get("code"),
        "description": data.get("description"),
        "is_active": data.get("is_active", True),
        "hospital_id": data.get("hospital_id"),
        "created_at": data.get("created_at"),
        "updated_at": data.get("updated_at"),
    }


class ProductsService:
    """Service for product suite operations using Supabase REST API."""

    def __init__(self):
        self.cache_service = hybrid_cache_service
        self.supabase = supabase_client

    def _get_headers_with_auth(self, user_jwt: Optional[str] = None) -> Dict[str, str]:
        """Get Supabase headers, optionally adding user JWT for RLS."""
        headers = dict(self.supabase.headers)
        if user_jwt:
            headers['Authorization'] = f'Bearer {user_jwt}'
        return headers

    async def create_product(self, product_in: Dict[str, Any], hospital_id: uuid.UUID, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Create a new product suite."""
        create_data = dict(product_in)
        create_data['hospital_id'] = str(hospital_id)

        try:
            response = await self.supabase.client.post(
                f"{self.supabase.supabase_url}/rest/v1/products",
                json=create_data,
                headers=self._get_headers_with_auth(user_jwt)
            )
            response.raise_for_status()
            return _product_from_dict(response.json())
        except Exception as e:
            if 'code' in str(e).lower() and 'duplicate' in str(e).lower():
                raise EntityAlreadyExistsException(entity_name="Product", conflict_field="sku")
            raise

    async def get_product(self, product_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Get a product by ID, optionally filtering by hospital_id."""
        params = {"id": f"eq.{product_id}"}
        if hospital_id:
            params["hospital_id"] = f"eq.{hospital_id}"

        response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/products",
            params=params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        products = response.json()
        if not products:
            raise EntityNotFoundException(entity_name="Product", entity_id=product_id)
        return _product_from_dict(products[0])

    async def list_categories(
        self,
        skip: int = 0,
        limit: int = 100,
        hospital_id: Optional[uuid.UUID] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        user_jwt: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List categories with pagination and filters."""
        params = {
            "select": "*",
            "offset": skip,
            "limit": limit,
            "order": "created_at.desc"
        }

        if hospital_id:
            params["hospital_id"] = f"eq.{hospital_id}"
        if is_active is not None:
            params["is_active"] = f"eq.{str(is_active).lower()}"
        if search:
            params["or"] = f"(name.ilike.%{search}%,code.ilike.%{search}%,description.ilike.%{search}%)"

        # Get total count
        count_params = {"select": "count(*)"}
        if hospital_id:
            count_params["hospital_id"] = f"eq.{hospital_id}"
        if is_active is not None:
            count_params["is_active"] = f"eq.{str(is_active).lower()}"
        if search:
            count_params["or"] = f"(name.ilike.%{search}%,code.ilike.%{search}%,description.ilike.%{search}%)"

        count_response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/categories",
            params=count_params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        total = 0
        if count_response.status_code == 200:
            count_data = count_response.json()
            if isinstance(count_data, list) and len(count_data) > 0:
                total = count_data[0].get('count', 0)

        response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/categories",
            params=params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        categories = [_category_from_dict(c) for c in response.json()]

        return categories

    async def update_category(self, category_id: uuid.UUID, update_data: Dict[str, Any], hospital_id: Optional[uuid.UUID] = None, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Update a category."""
        # First check if exists
        await self.get_category(category_id, hospital_id, user_jwt)

        response = await self.supabase.client.patch(
            f"{self.supabase.supabase_url}/rest/v1/categories?id=eq.{category_id}",
            json=update_data,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        updated = response.json()
        if not updated:
            raise EntityNotFoundException(entity_name="Category", entity_id=category_id)
        return _category_from_dict(updated[0])

    async def soft_delete_category(self, category_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Soft delete a category (set is_active=False)."""
        return await self.update_category(category_id, {"is_active": False}, hospital_id, user_jwt)

    async def create_category(self, category_in: Dict[str, Any], hospital_id: uuid.UUID, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Create a new category."""
        create_data = dict(category_in)
        create_data['hospital_id'] = str(hospital_id)

        try:
            response = await self.supabase.client.post(
                f"{self.supabase.supabase_url}/rest/v1/categories",
                json=create_data,
                headers=self._get_headers_with_auth(user_jwt)
            )
            response.raise_for_status()
            return _category_from_dict(response.json())
        except Exception as e:
            if 'code' in str(e).lower() and 'duplicate' in str(e).lower():
                raise EntityAlreadyExistsException(entity_name="Category", conflict_field="code")
            raise

    async def get_category(self, category_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Get a category by ID, optionally filtering by hospital_id."""
        params = {"id": f"eq.{category_id}"}
        if hospital_id:
            params["hospital_id"] = f"eq.{hospital_id}"

        response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/categories",
            params=params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        categories = response.json()
        if not categories:
            raise EntityNotFoundException(entity_name="Category", entity_id=category_id)
        return _category_from_dict(categories[0])

    async def list_categories(
        self,
        skip: int = 0,
        limit: int = 100,
        hospital_id: Optional[uuid.UUID] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        user_jwt: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List categories with pagination and filters."""
        params = {
            "select": "*",
            "offset": skip,
            "limit": limit,
            "order": "created_at.desc"
        }

        if hospital_id:
            params["hospital_id"] = f"eq.{hospital_id}"
        if is_active is not None:
            params["is_active"] = f"eq.{str(is_active).lower()}"
        if search:
            params["or"] = f"(name.ilike.%{search}%,code.ilike.%{search}%,description.ilike.%{search}%)"

        response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/categories",
            params=params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        categories = [_category_from_dict(c) for c in response.json()]

        return categories

    async def update_category(self, category_id: uuid.UUID, update_data: Dict[str, Any], hospital_id: Optional[uuid.UUID] = None, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Update a category."""
        # First check if exists
        await self.get_category(category_id, hospital_id, user_jwt)

        response = await self.supabase.client.patch(
            f"{self.supabase.supabase_url}/rest/v1/categories?id=eq.{category_id}",
            json=update_data,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        updated = response.json()
        if not updated:
            raise EntityNotFoundException(entity_name="Category", entity_id=category_id)
        return _category_from_dict(updated[0])

    async def list_products(
        self,
        skip: int = 0,
        limit: int = 100,
        hospital_id: Optional[uuid.UUID] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        user_jwt: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List products with pagination and filters."""
        params = {
            "select": "*",
            "offset": skip,
            "limit": limit,
            "order": "created_at.desc"
        }

        if hospital_id:
            params["hospital_id"] = f"eq.{hospital_id}"
        if is_active is not None:
            params["is_active"] = f"eq.{str(is_active).lower()}"
        if search:
            params["or"] = f"(name.ilike.%{search}%,sku.ilike.%{search}%,description.ilike.%{search}%)"

        response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/products",
            params=params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        products = [_product_from_dict(p) for p in response.json()]

        return products

    async def update_product(self, product_id: uuid.UUID, update_data: Dict[str, Any], hospital_id: Optional[uuid.UUID] = None, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Update a product."""
        # Get existing product first
        product = await self.get_product(product_id, hospital_id, user_jwt)

        response = await self.supabase.client.patch(
            f"{self.supabase.supabase_url}/rest/v1/products?id=eq.{product_id}",
            json=update_data,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        updated = response.json()
        if not updated:
            raise EntityNotFoundException(entity_name="Product", entity_id=product_id)
        return _product_from_dict(updated[0])

    async def soft_delete_product(self, product_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Soft delete a product (set is_active=False)."""
        product = await self.get_product(product_id, hospital_id, user_jwt)
        return await self.update_product(product_id, {"is_active": False}, hospital_id, user_jwt)

    async def search_products(
        self,
        filters: Dict[str, Any],
        skip: int = 0,
        limit: int = 100,
        hospital_id: Optional[uuid.UUID] = None,
        page: int = 1,
        user_jwt: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Search products with complex filter criteria via POST body."""
        params = {
            "select": "*",
            "offset": skip,
            "limit": limit,
            "order": "created_at.desc"
        }

        # Add filters from the request body
        for field, value in filters.items():
            if value is not None:
                # Convert boolean to lowercase for PostgREST compatibility
                if isinstance(value, bool):
                    params[field] = f"eq.{str(value).lower()}"
                else:
                    params[field] = f"eq.{value}"

        if hospital_id:
            params["hospital_id"] = f"eq.{hospital_id}"

        response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/products",
            params=params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        products = [_product_from_dict(p) for p in response.json()]

        return products

    async def get_product_hierarchy(self, product_id: uuid.UUID, hospital_id: Optional[uuid.UUID] = None, user_jwt: Optional[str] = None) -> Dict[str, Any]:
        """Get hierarchical structure of modules, submodules, and features for a product.

        Returns:
            Dict with product info and nested hierarchy:
            {
                "product": {...},
                "modules": [
                    {
                        "id": "...",
                        "name": "...",
                        "label": "...",
                        "sub_modules": [
                            {
                                "id": "...",
                                "name": "...",
                                "features": [...]
                            }
                        ]
                    }
                ]
            }
        """
        import asyncio

        # Build cache key
        cache_key = CacheKeys.product_hierarchy(product_id)

        # Try cache first
        cached = await hybrid_cache_service.get(cache_key)
        if cached is not None:
            logger.info(f"Cache hit for product hierarchy: {product_id}")
            return cached

        logger.info(f"Cache miss for product hierarchy: {product_id}. Fetching from database...")

        # Verify product exists and belongs to hospital (if specified)
        product = await self.get_product(product_id, hospital_id, user_jwt)

        # Get product-module associations
        product_modules_params = {"product_id": f"eq.{product_id}"}
        product_modules_response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/product_modules",
            params=product_modules_params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        product_modules_response.raise_for_status()
        product_modules = product_modules_response.json()

        if not product_modules:
            result = {"product": product, "modules": []}
            await hybrid_cache_service.set(cache_key, result, ttl=CacheTTL.PRODUCT_DATA)
            return result

        # Extract module IDs
        module_ids = [pm['module_id'] for pm in product_modules if pm.get('module_id')]

        if not module_ids:
            result = {"product": product, "modules": []}
            await hybrid_cache_service.set(cache_key, result, ttl=CacheTTL.PRODUCT_DATA)
            return result

        # Fetch all data in parallel using asyncio.gather
        # 1. Fetch all modules
        # 2. Fetch all submodules for all modules
        # 3. Fetch all features for all submodules
        async def fetch_modules():
            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/modules",
                params={"id": f"in.({','.join(module_ids)})"},
                headers=self._get_headers_with_auth(user_jwt)
            )
            response.raise_for_status()
            return response.json()

        async def fetch_submodules():
            response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/sub_modules",
                params={"module_id": f"in.({','.join(module_ids)})"},
                headers=self._get_headers_with_auth(user_jwt)
            )
            response.raise_for_status()
            return response.json()

        # Execute first two queries in parallel
        modules_data, all_submodules = await asyncio.gather(
            fetch_modules(),
            fetch_submodules()
        )

        # Build module map
        module_map = {m['id']: m for m in modules_data if m.get('id')}

        # Group submodules by module_id
        submodules_by_module = {}
        for sub in all_submodules:
            module_id = sub.get('module_id')
            if module_id:
                if module_id not in submodules_by_module:
                    submodules_by_module[module_id] = []
                submodules_by_module[module_id].append(sub)

        # Collect all submodule IDs
        all_submodule_ids = [sub['id'] for sub in all_submodules if sub.get('id')]

        # Fetch all features in one query if we have submodules
        features_by_submodule = {}
        if all_submodule_ids:
            features_response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/features",
                params={"sub_module_id": f"in.({','.join(all_submodule_ids)})"},
                headers=self._get_headers_with_auth(user_jwt)
            )
            features_response.raise_for_status()
            all_features = features_response.json()

            # Group features by submodule_id
            for feat in all_features:
                submodule_id = feat.get('sub_module_id')
                if submodule_id:
                    if submodule_id not in features_by_submodule:
                        features_by_submodule[submodule_id] = []
                    features_by_submodule[submodule_id].append(feat)

        # Build the final modules list with nested structure
        modules_list = []
        for module_id in module_ids:
            if module_id not in module_map:
                continue

            module = dict(module_map[module_id])

            # Get submodules for this module from the pre-fetched batch
            submodules_list = []
            if module_id in submodules_by_module:
                for sub in submodules_by_module[module_id]:
                    submodule_id = sub.get('id')
                    if not submodule_id:
                        continue

                    sub_copy = dict(sub)
                    sub_copy['features'] = features_by_submodule.get(submodule_id, [])
                    submodules_list.append(sub_copy)

            module['sub_modules'] = submodules_list
            modules_list.append(module)

        result = {
            "product": product,
            "modules": modules_list
        }

        # Cache the result
        await hybrid_cache_service.set(cache_key, result, ttl=CacheTTL.PRODUCT_DATA)

        return result

    async def list_product_plans(
        self,
        product_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        user_jwt: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List product plans for a specific product."""
        # Try cache first (only if default pagination)
        cache_key = None
        if skip == 0 and limit == 100 and is_active is None:
            cache_key = CacheKeys.product_plans_by_product(product_id)
            cached = await hybrid_cache_service.get(cache_key)
            if cached is not None:
                logger.info(f"Cache hit for product plans: {product_id}")
                return cached

        params = {
            "select": "*",
            "offset": skip,
            "limit": limit,
            "order": "tier_level.asc,sort_order.asc,name.asc"
        }
        params["product_id"] = f"eq.{product_id}"
        if is_active is not None:
            params["is_active"] = f"eq.{str(is_active).lower()}"

        response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/product_plans",
            params=params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        plans = response.json()

        # Fetch plan_modules for each plan
        plan_ids = [p['id'] for p in plans if p.get('id')]
        if plan_ids:
            plan_modules_response = await self.supabase.client.get(
                f"{self.supabase.supabase_url}/rest/v1/product_plan_modules",
                params={"plan_id": f"in.({','.join(plan_ids)})"},
                headers=self._get_headers_with_auth(user_jwt)
            )
            plan_modules_response.raise_for_status()
            plan_modules = plan_modules_response.json()

            # Group by plan_id
            modules_by_plan = {}
            for pm in plan_modules:
                pid = pm.get('plan_id')
                if pid not in modules_by_plan:
                    modules_by_plan[pid] = []
                modules_by_plan[pid].append(pm)

            # Attach to plans
            for plan in plans:
                plan['plan_modules'] = modules_by_plan.get(plan['id'], [])
        else:
            for plan in plans:
                plan['plan_modules'] = []

        # Cache result if using default pagination
        if cache_key:
            await hybrid_cache_service.set(cache_key, plans, ttl=CacheTTL.PRODUCT_DATA)

        return plans

    async def get_product_plan(
        self,
        product_id: uuid.UUID,
        plan_id: uuid.UUID,
        user_jwt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get a specific product plan with its module assignments."""
        cache_key = CacheKeys.product_plan(plan_id)
        cached = await hybrid_cache_service.get(cache_key)
        if cached is not None:
            logger.info(f"Cache hit for product plan: {plan_id}")
            return cached

        params = {
            "id": f"eq.{plan_id}",
            "product_id": f"eq.{product_id}"
        }
        response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/product_plans",
            params=params,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        plans = response.json()
        if not plans:
            raise EntityNotFoundException(entity_name="ProductPlan", entity_id=plan_id)

        plan = plans[0]

        # Fetch plan_modules
        plan_modules_response = await self.supabase.client.get(
            f"{self.supabase.supabase_url}/rest/v1/product_plan_modules",
            params={"plan_id": f"eq.{plan_id}"},
            headers=self._get_headers_with_auth(user_jwt)
        )
        plan_modules_response.raise_for_status()
        plan_modules = plan_modules_response.json()
        plan['plan_modules'] = plan_modules

        # Cache result
        await hybrid_cache_service.set(cache_key, plan, ttl=CacheTTL.PRODUCT_DATA)

        return plan

    async def create_product_plan(
        self,
        product_id: uuid.UUID,
        plan_data: Dict[str, Any],
        user_jwt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new product plan."""
        create_data = dict(plan_data)
        create_data['product_id'] = str(product_id)

        response = await self.supabase.client.post(
            f"{self.supabase.supabase_url}/rest/v1/product_plans",
            json=create_data,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        created_plan = response.json()

        # Handle plan_modules if provided
        plan_modules = create_data.pop('plan_modules', [])
        if plan_modules:
            for pm in plan_modules:
                pm['plan_id'] = created_plan['id']
                pm['module_id'] = pm.pop('module_id', None)
                if pm.get('module_id'):
                    try:
                        await self.supabase.client.post(
                            f"{self.supabase.supabase_url}/rest/v1/product_plan_modules",
                            json=pm,
                            headers=self._get_headers_with_auth(user_jwt)
                        )
                    except Exception as e:
                        logger.warning(f"Failed to create plan module: {e}")

        # Invalidate caches
        await hybrid_cache_service.delete(CacheKeys.product_plans_by_product(product_id))
        if isinstance(created_plan, dict) and 'id' in created_plan:
            await hybrid_cache_service.delete(CacheKeys.product_plan(created_plan['id']))

        return created_plan

    async def update_product_plan(
        self,
        product_id: uuid.UUID,
        plan_id: uuid.UUID,
        update_data: Dict[str, Any],
        user_jwt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update a product plan."""
        # Verify plan exists and belongs to product
        await self.get_product_plan(product_id, plan_id, user_jwt)

        response = await self.supabase.client.patch(
            f"{self.supabase.supabase_url}/rest/v1/product_plans?id=eq.{plan_id}",
            json=update_data,
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()
        updated = response.json()
        if not updated:
            raise EntityNotFoundException(entity_name="ProductPlan", entity_id=plan_id)

        # Invalidate caches
        await hybrid_cache_service.delete(CacheKeys.product_plans_by_product(product_id))
        await hybrid_cache_service.delete(CacheKeys.product_plan(plan_id))

        return updated[0]

    async def delete_product_plan(
        self,
        product_id: uuid.UUID,
        plan_id: uuid.UUID,
        user_jwt: Optional[str] = None
    ) -> bool:
        """Delete a product plan."""
        # Verify plan exists and belongs to product
        await self.get_product_plan(product_id, plan_id, user_jwt)

        response = await self.supabase.client.delete(
            f"{self.supabase.supabase_url}/rest/v1/product_plans?id=eq.{plan_id}",
            headers=self._get_headers_with_auth(user_jwt)
        )
        response.raise_for_status()

        # Invalidate caches
        await hybrid_cache_service.delete(CacheKeys.product_plans_by_product(product_id))
        await hybrid_cache_service.delete(CacheKeys.product_plan(plan_id))

        return True


# Global service instance
products_service = ProductsService()
