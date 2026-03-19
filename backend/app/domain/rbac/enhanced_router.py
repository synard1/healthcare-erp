"""
Enhanced Router untuk Product-Module-SubModule Hierarchical Management
"""

import uuid
from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user_payload
from app.domain.rbac.enhanced_services import ProductHierarchyService, ProductDifferentiationService

router = APIRouter()


@router.get("/products", response_model=List[dict])
async def list_enhanced_products(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload)
):
    """List all products with enhanced hierarchical data"""
    return await ProductHierarchyService.get_all_products_hierarchy(db)

@router.get("/products/{product_id}/hierarchy", response_model=dict)
async def get_product_hierarchy(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload)
):
    """Get complete product hierarchy dengan semua relationships"""
    return await ProductHierarchyService.get_product_hierarchy(db, product_id)


@router.get("/products/{product_id}/available-submodules", response_model=List[dict])
async def get_available_submodules_for_product(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload)
):
    """Get sub-modules yang tersedia untuk product (granular control)"""
    submodules = await ProductHierarchyService.get_available_submodules_for_product(db, product_id)
    return [
        {
            "id": submodule.id,
            "name": submodule.name,
            "label": submodule.label,
            "description": submodule.description,
            "module_id": submodule.module_id,
            "module_name": submodule.module.name if submodule.module else None,
            "features": [
                {
                    "id": feature.id,
                    "name": feature.name,
                    "label": feature.label,
                    "description": feature.description,
                    "is_premium": feature.is_premium
                }
                for feature in submodule.features
            ]
        }
        for submodule in submodules
    ]


@router.get("/products/{product_id}/uniqueness", response_model=dict)
async def calculate_product_uniqueness(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload)
):
    """Calculate product uniqueness berdasarkan kombinasi sub-modules"""
    return await ProductHierarchyService.calculate_product_uniqueness(db, product_id)


@router.get("/products/suggest-bundles/{target_market}", response_model=List[dict])
async def suggest_product_bundles(
    target_market: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload)
):
    """Suggest product bundles berdasarkan target market"""
    return await ProductDifferentiationService.suggest_product_bundles(db, target_market)


@router.post("/products/{base_product_id}/create-bundle", response_model=dict)
async def create_custom_product_bundle(
    base_product_id: uuid.UUID,
    additional_submodule_ids: List[uuid.UUID],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload)
):
    """Create custom product bundle dengan sub-modules tambahan"""
    return await ProductDifferentiationService.create_custom_product_bundle(
        db, base_product_id, additional_submodule_ids
    )


@router.get("/products/{product_id}/granular-details", response_model=dict)
async def get_product_granular_details(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_payload)
):
    """Get granular details untuk product dengan breakdown per feature"""
    hierarchy = await ProductHierarchyService.get_product_hierarchy(db, product_id)
    
    # Build detailed feature breakdown
    feature_breakdown = []
    for module in hierarchy["modules"]:
        for sub_module in module.sub_modules:
            for feature in sub_module.features:
                feature_breakdown.append({
                    "module": {
                        "id": module.id,
                        "name": module.name,
                        "label": module.label
                    },
                    "sub_module": {
                        "id": sub_module.id,
                        "name": sub_module.name,
                        "label": sub_module.label
                    },
                    "feature": {
                        "id": feature.id,
                        "name": feature.name,
                        "label": feature.label,
                        "description": feature.description,
                        "is_premium": feature.is_premium
                    }
                })
    
    return {
        "product": hierarchy["product"],
        "feature_breakdown": feature_breakdown,
        "summary": {
            "total_modules": hierarchy["total_modules"],
            "total_sub_modules": hierarchy["total_sub_modules"],
            "total_features": hierarchy["total_features"],
            "premium_features_count": sum(1 for item in feature_breakdown if item["feature"]["is_premium"])
        }
    }