"""
Enhanced Product-Module-SubModule Management Services
Mendukung hierarchical management dengan granular control
"""

import uuid
from typing import List, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.domain.rbac.models import Product, Module, SubModule, Feature
from app.domain.rbac.schemas import (
    ProductResponse, ModuleResponse, SubModuleResponse, FeatureResponse
)
from app.core.exceptions import EntityNotFoundException




class ProductHierarchyService:
    """Service untuk hierarchical product-module-submodule management"""
    
    @staticmethod
    async def get_all_products_hierarchy(db: AsyncSession) -> List[Dict]:
        """Get all products with hierarchical data"""
        from app.core.supabase_client import get_db_connection, init_db_connection
        
        client = get_db_connection()
        
        # Ensure client is initialized
        if client.connection_method == "none":
            try:
                init_db_connection(enable_direct=False)
            except Exception:
                pass  # Continue with SQLAlchemy fallback
        
        # Try REST API first
        if client.is_rest_api() and client.rest:
            try:
                # Get all products
                products_response = client.rest.table('products').select('*').execute()
                products = products_response.data or []
                
                result = []
                for product in products:
                    # Get modules for this product
                    modules_response = client.rest.table('modules').select('*, sub_modules(*, features(*))').eq('product_id', str(product['id'])).execute()
                    modules = modules_response.data or []
                    
                    # Calculate totals
                    total_sub_modules = sum(len(module.get('sub_modules', [])) for module in modules)
                    total_features = sum(
                        len(sub_module.get('features', [])) 
                        for module in modules 
                        for sub_module in module.get('sub_modules', [])
                    )
                    
                    result.append({
                        "product": product,
                        "modules": modules,
                        "total_modules": len(modules),
                        "total_sub_modules": total_sub_modules,
                        "total_features": total_features
                    })
                
                print("Using: REST API for get_all_products_hierarchy")
                return result
            except Exception as e:
                print(f"REST API failed for get_all_products_hierarchy: {e}")
        
        # Fallback to SQLAlchemy
        query = select(Product).options(
            selectinload(Product.modules).selectinload(Module.sub_modules)
            .selectinload(SubModule.features)
        )
        
        result = await db.execute(query)
        products = list(result.scalars().all())
        
        return [
            {
                "product": product,
                "modules": product.modules,
                "total_modules": len(product.modules),
                "total_sub_modules": sum(len(module.sub_modules) for module in product.modules),
                "total_features": sum(
                    len(sub_module.features) 
                    for module in product.modules 
                    for sub_module in module.sub_modules
                )
            }
            for product in products
        ]
    
    @staticmethod
    async def get_product_hierarchy(db: AsyncSession, product_id: uuid.UUID) -> Dict:
        """
        Get complete product hierarchy dengan semua relationships
        Returns: Product dengan modules, sub-modules, dan features
        """
        from app.core.supabase_client import get_db_connection, init_db_connection
        
        client = get_db_connection()
        
        # Ensure client is initialized
        if client.connection_method == "none":
            try:
                init_db_connection(enable_direct=False)
            except Exception:
                pass  # Continue with SQLAlchemy fallback
        
        # Try REST API first
        if client.is_rest_api() and client.rest:
            try:
                # Get product
                product_response = client.rest.table('products').select('*').eq('id', str(product_id)).execute()
                if not product_response.data:
                    raise EntityNotFoundException(entity_name="Product", entity_id=product_id)
                
                product = product_response.data[0]
                
                # Get modules for this product
                modules_response = client.rest.table('modules').select('*, sub_modules(*, features(*))').eq('product_id', str(product_id)).execute()
                modules = modules_response.data or []
                
                # Calculate totals
                total_sub_modules = sum(len(module.get('sub_modules', [])) for module in modules)
                total_features = sum(
                    len(sub_module.get('features', [])) 
                    for module in modules 
                    for sub_module in module.get('sub_modules', [])
                )
                
                print("Using: REST API for get_product_hierarchy")
                return {
                    "product": product,
                    "modules": modules,
                    "total_modules": len(modules),
                    "total_sub_modules": total_sub_modules,
                    "total_features": total_features
                }
            except Exception as e:
                print(f"REST API failed for get_product_hierarchy: {e}")
                # Continue to SQLAlchemy fallback only if REST API actually failed
                # If REST API succeeded but returned no data, don't fallback
        
        # Fallback to SQLAlchemy
        try:
            query = select(Product).options(
                selectinload(Product.modules).selectinload(Module.sub_modules)
                .selectinload(SubModule.features)
            ).filter(Product.id == product_id)
            
            result = await db.execute(query)
            product = result.scalar_one_or_none()
            
            if not product:
                raise EntityNotFoundException(entity_name="Product", entity_id=product_id)
            
            return {
                "product": product,
                "modules": product.modules,
                "total_modules": len(product.modules),
                "total_sub_modules": sum(len(module.sub_modules) for module in product.modules),
                "total_features": sum(
                    len(sub_module.features) 
                    for module in product.modules 
                    for sub_module in module.sub_modules
                )
            }
        except Exception as e:
            print(f"ERROR: Database connection failed for get_product_hierarchy: {e}")
            raise Exception(f"Database unavailable: {e}")
    
    @staticmethod
    async def get_available_submodules_for_product(
        db: AsyncSession, product_id: uuid.UUID
    ) -> List[SubModule]:
        """
        Get sub-modules yang belum di-assign ke product ini
        tapi tersedia di modules yang sudah di-assign
        """
        # Get product dengan modules
        product_hierarchy = await ProductHierarchyService.get_product_hierarchy(db, product_id)
        
        # Get semua sub-modules dari modules yang sudah di-assign
        assigned_submodule_ids = {
            sub_module.id 
            for module in product_hierarchy["modules"] 
            for sub_module in module.sub_modules
        }
        
        # Get semua sub-modules yang tersedia
        query = select(SubModule).options(
            selectinload(SubModule.features),
            selectinload(SubModule.module)
        ).filter(
            SubModule.module_id.in_([module.id for module in product_hierarchy["modules"]])
        )
        
        result = await db.execute(query)
        all_submodules = list(result.scalars().all())
        
        # Filter sub-modules yang belum di-assign
        available_submodules = [
            submodule for submodule in all_submodules 
            if submodule.id not in assigned_submodule_ids
        ]
        
        return available_submodules
    
    @staticmethod
    async def assign_submodule_to_product(
        db: AsyncSession, product_id: uuid.UUID, submodule_id: uuid.UUID
    ) -> SubModule:
        """
        Assign sub-module ke product (granular control)
        Note: Ini akan mengubah struktur untuk mendukung product-submodule relationships
        """
        # Verify product exists
        product_hierarchy = await ProductHierarchyService.get_product_hierarchy(db, product_id)
        
        # Verify submodule exists dan berada di module yang sudah di-assign ke product
        query = select(SubModule).options(
            selectinload(SubModule.module)
        ).filter(SubModule.id == submodule_id)
        
        result = await db.execute(query)
        submodule = result.scalar_one_or_none()
        
        if not submodule:
            raise EntityNotFoundException(entity_name="SubModule", entity_id=submodule_id)
        
        # Check jika submodule sudah di-assign ke product ini
        # (akan diimplementasikan setelah ada junction table)
        
        # Untuk sekarang, return submodule dengan info assignment
        return submodule
    
    @staticmethod
    async def calculate_product_uniqueness(db: AsyncSession, product_id: uuid.UUID) -> Dict:
        """
        Calculate uniqueness score berdasarkan kombinasi sub-modules
        """
        product_hierarchy = await ProductHierarchyService.get_product_hierarchy(db, product_id)
        
        # Collect semua sub-module IDs
        submodule_ids = {
            sub_module.id 
            for module in product_hierarchy["modules"] 
            for sub_module in module.sub_modules
        }
        
        # Get semua products untuk comparison
        all_products_query = select(Product).options(
            selectinload(Product.modules).selectinload(Module.sub_modules)
        )
        
        result = await db.execute(all_products_query)
        all_products = list(result.scalars().all())
        
        # Hitung similarity dengan products lain
        similarity_scores = []
        for other_product in all_products:
            if other_product.id == product_id:
                continue
                
            other_submodule_ids = {
                sub_module.id 
                for module in other_product.modules 
                for sub_module in module.sub_modules
            }
            
            # Calculate Jaccard similarity
            intersection = len(submodule_ids.intersection(other_submodule_ids))
            union = len(submodule_ids.union(other_submodule_ids))
            similarity = intersection / union if union > 0 else 0
            
            similarity_scores.append({
                "product_id": other_product.id,
                "product_name": other_product.name,
                "similarity": similarity
            })
        
        # Calculate uniqueness score (1 - average similarity)
        avg_similarity = sum(score["similarity"] for score in similarity_scores) / len(similarity_scores) if similarity_scores else 0
        uniqueness_score = 1 - avg_similarity
        
        return {
            "product_id": product_id,
            "product_name": product_hierarchy["product"].name,
            "total_submodules": len(submodule_ids),
            "uniqueness_score": uniqueness_score,
            "similarity_with_others": similarity_scores,
            "recommendations": ProductHierarchyService._generate_recommendations(uniqueness_score, submodule_ids)
        }
    
    @staticmethod
    def _generate_recommendations(uniqueness_score: float, submodule_ids: set) -> List[str]:
        """Generate recommendations berdasarkan uniqueness score"""
        recommendations = []
        
        if uniqueness_score < 0.3:
            recommendations.append("Product sangat mirip dengan produk lain. Pertimbangkan untuk menambah fitur unik.")
        elif uniqueness_score < 0.6:
            recommendations.append("Product memiliki diferensiasi sedang. Pertimbangkan untuk mengoptimalkan kombinasi fitur.")
        else:
            recommendations.append("Product sangat unik! Pertahankan kombinasi fitur ini.")
        
        return recommendations


class ProductDifferentiationService:
    """Service untuk advanced product differentiation berdasarkan sub-modules"""
    
    @staticmethod
    async def suggest_product_bundles(db: AsyncSession, target_market: str) -> List[Dict]:
        """
        Suggest product bundles berdasarkan target market dan feature combinations
        """
        # Get semua products dengan hierarchy
        query = select(Product).options(
            selectinload(Product.modules).selectinload(Module.sub_modules)
            .selectinload(SubModule.features)
        )
        
        result = await db.execute(query)
        all_products = list(result.scalars().all())
        
        # Define market segments dan preferred features
        market_segments = {
            "small_clinic": ["patients", "appointments", "billing"],
            "medium_hospital": ["patients", "pharmacy", "lab", "radiology", "hr"],
            "large_hospital": ["patients", "pharmacy", "lab", "radiology", "hr", "inventory", "analytics"],
            "specialized_clinic": ["patients", "specialized_features"]
        }
        
        preferred_features = market_segments.get(target_market, [])
        
        # Score setiap product berdasarkan feature match
        scored_products = []
        for product in all_products:
            # Extract feature keys dari product
            product_features = set()
            for module in product.modules:
                for sub_module in module.sub_modules:
                    for feature in sub_module.features:
                        product_features.add(feature.name)
            
            # Calculate match score
            match_count = len(set(preferred_features).intersection(product_features))
            match_score = match_count / len(preferred_features) if preferred_features else 0
            
            scored_products.append({
                "product": product,
                "match_score": match_score,
                "matched_features": list(set(preferred_features).intersection(product_features)),
                "missing_features": list(set(preferred_features).difference(product_features))
            })
        
        # Sort by match score dan return top suggestions
        scored_products.sort(key=lambda x: x["match_score"], reverse=True)
        
        return scored_products[:5]  # Return top 5 suggestions
    
    @staticmethod
    async def create_custom_product_bundle(
        db: AsyncSession, 
        base_product_id: uuid.UUID,
        additional_submodule_ids: List[uuid.UUID]
    ) -> Dict:
        """
        Create custom product bundle dengan menambahkan sub-modules ke base product
        """
        # Get base product hierarchy
        base_hierarchy = await ProductHierarchyService.get_product_hierarchy(db, base_product_id)
        
        # Get additional submodules
        query = select(SubModule).options(
            selectinload(SubModule.features),
            selectinload(SubModule.module)
        ).filter(SubModule.id.in_(additional_submodule_ids))
        
        result = await db.execute(query)
        additional_submodules = list(result.scalars().all())
        
        # Calculate custom pricing (placeholder logic)
        base_price = base_hierarchy["product"].price_monthly or 0
        additional_price = sum(100000 for _ in additional_submodules)  # Placeholder
        total_price = base_price + additional_price
        
        return {
            "base_product": base_hierarchy["product"],
            "additional_submodules": additional_submodules,
            "custom_pricing": {
                "base_price": base_price,
                "additional_price": additional_price,
                "total_price": total_price,
                "price_per_feature": additional_price / len(additional_submodules) if additional_submodules else 0
            },
            "feature_summary": {
                "base_features": sum(len(sub_module.features) for module in base_hierarchy["modules"] for sub_module in module.sub_modules),
                "additional_features": sum(len(sub_module.features) for sub_module in additional_submodules),
                "total_features": sum(len(sub_module.features) for module in base_hierarchy["modules"] for sub_module in module.sub_modules) + sum(len(sub_module.features) for sub_module in additional_submodules)
            }
        }