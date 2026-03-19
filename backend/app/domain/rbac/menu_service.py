import uuid
from typing import List, Dict, Any, Optional, Set
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.domain.rbac.models import Module, SubModule, Feature
from app.domain.rbac.services import RBACService
from app.domain.licenses.services import LicenseService

class MenuService:
    def __init__(self):
        self.rbac_service = RBACService()

    @staticmethod
    def _get_module_access(module_name: str) -> str:
        """Return module access permission string."""
        return f"{module_name}:access"

    @staticmethod
    def _get_action_permission(module_name: str, action: str) -> str:
        """Return action permission string."""
        return f"{module_name}:{action}"

    @staticmethod
    def _expand_wildcard(module_name: str) -> List[str]:
        """Expand wildcard to all CRUD actions."""
        actions = ["read", "create", "update", "delete"]
        return [f"{module_name}:{action}" for action in actions]

    async def build_menu_tree(self, db: AsyncSession) -> List[Dict[str, Any]]:
        """
        Build hierarchical menu tree from modules, sub-modules, and features.
        Each node includes required_permissions based on its type and required_product for licensing.
        """
        # Fetch all active modules with their sub-modules, features, and product relationship
        query = (
            select(Module)
            .options(
                selectinload(Module.sub_modules)
                .selectinload(SubModule.features),
                selectinload(Module.product)
            )
            .filter(Module.is_active == True)
            .order_by(Module.sort_order)
        )

        result = await db.execute(query)
        modules = result.scalars().all()

        menu_tree = []

        for module in modules:
            # Determine required_product from module's product code
            product_code = module.product.sku if module.product else None

            # Module-level required permission: {module.name}:access
            module_node = {
                "id": str(module.id),
                "title": module.label,
                "icon": module.icon,
                "path": module.path,
                "featureKey": module.feature_key,
                "required_permissions": [self._get_module_access(module.name)],
                "required_product": product_code,
                "children": []
            }

            # Process sub-modules
            sorted_sub_modules = sorted([sm for sm in module.sub_modules if sm.is_active], key=lambda x: x.sort_order)

            for sub_module in sorted_sub_modules:
                # Sub-module permission: inherit module access + potential action
                sub_module_perms = [self._get_module_access(module.name)]

                sub_module_node = {
                    "id": str(sub_module.id),
                    "title": sub_module.label,
                    "icon": sub_module.icon,
                    "path": sub_module.path,
                    "required_permissions": sub_module_perms,
                    "required_product": product_code,  # Inherit from parent module
                    "children": []
                }

                # Process features
                sorted_features = sorted([f for f in sub_module.features if f.is_active], key=lambda x: x.sort_order)

                for feature in sorted_features:
                    action = "read"
                    if "_" in feature.name:
                        possible_action = feature.name.split("_")[0]
                        if possible_action in ["read", "create", "update", "delete"]:
                            action = possible_action

                    feature_perms = [self._get_action_permission(module.name, action)]

                    feature_node = {
                        "id": str(feature.id),
                        "title": feature.label,
                        "icon": feature.icon,
                        "path": feature.path,
                        "isPremium": feature.is_premium,
                        "required_permissions": feature_perms,
                        "required_product": product_code,  # Inherit from parent module
                    }
                    sub_module_node["children"].append(feature_node)

                if not sub_module_node["children"] and sub_module.path:
                    pass
                else:
                    module_node["children"].append(sub_module_node)

            if module_node["children"] or module.path:
                menu_tree.append(module_node)

        return menu_tree

    async def filter_menu_by_permissions(self, menu_tree: List[Dict[str, Any]], user_permissions: List[str]) -> List[Dict[str, Any]]:
        """
        Filter menu tree to only include nodes user has required permissions for.
        Permissions can be explicit or wildcard (e.g., "patients:*").
        """
        # Convert user_permissions to set for fast lookup
        perm_set = set(user_permissions)

        def has_permission(required_perms: List[str]) -> bool:
            """Check if user has any of the required permissions (OR logic within node)."""
            for perm in required_perms:
                # Exact match
                if perm in perm_set:
                    return True
                # Wildcard check: user has {module}:*
                if ":" in perm:
                    module, action = perm.split(":", 1)
                    if f"{module}:*" in perm_set:
                        return True
            return False

        def filter_node(node: Dict[str, Any]) -> bool:
            """Recursively filter node and its children. Returns True if node should be kept."""
            # Check children first
            if "children" in node and node["children"]:
                filtered_children = []
                for child in node["children"]:
                    if filter_node(child):
                        filtered_children.append(child)
                node["children"] = filtered_children
                # Keep parent if it has any children after filtering
                if filtered_children:
                    return True
                else:
                    # No children left, check if node itself is directly accessible
                    pass

            # Check current node's required permissions
            if "required_permissions" in node:
                return has_permission(node["required_permissions"])

            # If no required_permissions specified, keep it (e.g., modules with just path)
            return True

        # Filter top-level nodes
        filtered_tree = []
        for node in menu_tree:
            if filter_node(node):
                filtered_tree.append(node)

        return filtered_tree

    async def filter_by_licensed_products(
        self,
        menu_tree: List[Dict[str, Any]],
        licensed_product_codes: Set[str]
    ) -> List[Dict[str, Any]]:
        """
        Filter menu tree to only include nodes whose required_product is in licensed_product_codes.
        Nodes without required_product (None) are always included.

        Args:
            menu_tree: Full menu tree with required_product fields
            licensed_product_codes: Set of product codes the user has licenses for

        Returns:
            Filtered menu tree with only licensed product nodes
        """
        def filter_node(node: Dict[str, Any]) -> Optional[Dict[str, Any]]:
            # Check if this node requires a product
            required_product = node.get("required_product")

            # Recurse children first
            if "children" in node and node["children"]:
                filtered_children = []
                for child in node["children"]:
                    filtered_child = filter_node(child)
                    if filtered_child:
                        filtered_children.append(filtered_child)
                node["children"] = filtered_children

            # Determine if node should be kept
            if required_product is not None and required_product not in licensed_product_codes:
                # Node requires a product the user doesn't have license for
                # Keep it only if it has filtered children (parent may be kept due to children)
                if node.get("children"):
                    # Keep as a container node without itself being clickable
                    # Optionally can mark it as non-clickable by removing path
                    return node
                else:
                    # Leaf node with unlicensed product - exclude entirely
                    return None

            # Node is either product-agnostic or product is licensed
            return node

        # Filter top level
        filtered_tree = []
        for node in menu_tree:
            filtered = filter_node(node)
            if filtered:
                filtered_tree.append(filtered)

        return filtered_tree

    async def get_user_menu(self, db: AsyncSession, user_id: str, user_hospital_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get filtered menu for a specific user.
        Combines: build_menu_tree() + filter_menu_by_permissions() + filter_by_licensed_products().
        """
        from app.domain.users.models import User

        # Build full menu tree
        full_menu = await self.build_menu_tree(db)

        # Get user's effective permissions (including wildcards)
        # Use provided hospital_id or fall back to fetching user's hospital
        hospital_id = user_hospital_id or (user.hospital_id if 'user' in locals() else None)
        if not hospital_id:
            # Fetch user to get hospital_id
            from app.domain.users.models import User
            user_result = await db.execute(select(User).where(User.id == user_id))
            user_obj = user_result.scalar_one_or_none()
            hospital_id = str(user_obj.hospital_id) if user_obj and user_obj.hospital_id else "global"

        user_permissions = await self.rbac_service.get_user_permissions(user_id, hospital_id, db)

        # Convert Permission objects to string names
        perm_strings = []
        for perm in user_permissions:
            if isinstance(perm, dict):
                perm_strings.append(perm.get("name", str(perm)))
            else:
                perm_strings.append(perm.name)

        # Filter menu by permissions
        filtered_menu = await self.filter_menu_by_permissions(full_menu, perm_strings)

        # Filter by licensed products (skip for superadmin)
        if user_hospital_id is None:
            # Fetch user to check roles if needed
            user_result = await db.execute(select(User).where(User.id == user_id))
            user = user_result.scalar_one_or_none()
            if user:
                user_hospital_id = user.hospital_id
                role_names = [r.name for r in user.roles] if hasattr(user, 'roles') else []
                is_superadmin = "superadmin" in role_names
                if is_superadmin:
                    # Superadmin sees all products
                    return filtered_menu

        if user_hospital_id:
            # Get user's licensed product codes
            licensed_products = await LicenseService.get_user_licensed_products(db, user.hospital_id)
            licensed_product_codes = set(licensed_products)

            # Filter menu by licensed products
            filtered_menu = await self.filter_by_licensed_products(filtered_menu, licensed_product_codes)

        return filtered_menu

    async def get_hospital_menu(self, db: AsyncSession, hospital_id: uuid.UUID) -> List[Dict[str, Any]]:
        """
        Generates a hierarchical menu for a specific hospital based on its active subscriptions.
        Structure: Product -> Module -> SubModule -> Feature
        """
        # 1. Fetch active products for the hospital
        query = (
            select(Product)
            .join(HospitalSubscription, Product.id == HospitalSubscription.product_id)
            .filter(HospitalSubscription.hospital_id == hospital_id)
            .filter(HospitalSubscription.status == "active")
            .options(
                selectinload(Product.modules)
                .selectinload(Module.sub_modules)
                .selectinload(SubModule.features)
            )
            .order_by(Product.sort_order)
        )
        
        result = await db.execute(query)
        products = result.scalars().all()
        
        menu = []
        
        for product in products:
            product_nodes = []
            
            # Sort modules by sort_order
            sorted_modules = sorted(product.modules, key=lambda x: x.sort_order)
            
            for module in sorted_modules:
                if not module.is_active:
                    continue
                
                module_node = {
                    "id": str(module.id),
                    "title": module.label,
                    "icon": module.icon,
                    "path": module.path,
                    "featureKey": module.feature_key,
                    "children": []
                }
                
                # Sort sub-modules by sort_order
                sorted_sub_modules = sorted(module.sub_modules, key=lambda x: x.sort_order)
                
                for sub_module in sorted_sub_modules:
                    if not sub_module.is_active:
                        continue
                        
                    sub_module_node = {
                        "id": str(sub_module.id),
                        "title": sub_module.label,
                        "icon": sub_module.icon,
                        "path": sub_module.path,
                        "children": []
                    }
                    
                    # Sort features by sort_order
                    sorted_features = sorted(sub_module.features, key=lambda x: x.sort_order)
                    
                    for feature in sorted_features:
                        if not feature.is_active:
                            continue
                            
                        feature_node = {
                            "id": str(feature.id),
                            "title": feature.label,
                            "icon": feature.icon,
                            "path": feature.path,
                            "isPremium": feature.is_premium
                        }
                        sub_module_node["children"].append(feature_node)
                    
                    # If sub_module has no features, it might still be a menu item if it has a path
                    module_node["children"].append(sub_module_node)
                
                product_nodes.append(module_node)
                
            # Flatten or group by product? 
            # Usually, the sidebar is a flat list of modules, but grouped by "Product" section.
            # For now, let's keep it as a nested structure.
            menu.extend(product_nodes)
            
        return menu
