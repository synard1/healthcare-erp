import os
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
from pydantic import BaseModel

from app.domain.ai.gemini_service import GeminiAIService, ProductRecommendation
from app.core.dependencies import get_current_user_payload

class RecommendationRequest(BaseModel):
    target_market: str
    hospital_size: str
    budget_range: str
    existing_modules: List[str] = []

class SuggestProductModulesRequest(BaseModel):
    product_name: str
    product_description: str
    existing_modules: List[Dict[str, Any]]
    available_modules: List[Dict[str, Any]]

class BundleSuggestionRequest(BaseModel):
    base_product_id: str
    target_features: List[str]
    budget_constraint: float

class UniquenessAnalysisRequest(BaseModel):
    product_configuration: Dict[str, Any]
    competitor_products: List[Dict[str, Any]] = []

class PricingOptimizationRequest(BaseModel):
    product_features: List[str]
    market_data: Dict[str, Any]
    cost_structure: Dict[str, float]

router = APIRouter(tags=["AI"])

# Initialize Gemini AI service lazily - only when first accessed
gemini_service = None
_service_initialized = False

def get_gemini_service():
    global gemini_service, _service_initialized
    if _service_initialized:
        return gemini_service
    
    _service_initialized = True
    # Import settings to ensure .env is loaded
    from app.core.config import settings
    try:
        # Try to get API key from settings
        api_key = settings.GEMINI_API_KEY
        if api_key:
            gemini_service = GeminiAIService(api_key=api_key)
            print(f"Gemini AI service initialized successfully")
        else:
            print(f"Warning: Gemini AI service unavailable: GEMINI_API_KEY not found in environment")
            gemini_service = None
    except ValueError as e:
        # If no API key is available, create a mock service
        print(f"Warning: Gemini AI service unavailable: {e}")
        gemini_service = None
    except Exception as e:
        print(f"Warning: Gemini AI service unavailable: {e}")
        gemini_service = None
    
    return gemini_service

@router.post("/recommend-products", response_model=List[ProductRecommendation])
async def recommend_products(
    request: RecommendationRequest,
    current_user: dict = Depends(get_current_user_payload)
):
    """
    Generate AI-powered product recommendations
    """
    service = get_gemini_service()
    if not service:
        raise HTTPException(status_code=503, detail="AI service unavailable. Please set GEMINI_API_KEY environment variable.")
    
    try:
        recommendations = await service.generate_product_recommendations(
            target_market=request.target_market,
            hospital_size=request.hospital_size,
            budget_range=request.budget_range,
            existing_modules=request.existing_modules
        )
        return recommendations
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI recommendation failed: {str(e)}")

@router.post("/suggest-bundles")
async def suggest_bundles(
    request: BundleSuggestionRequest,
    current_user: dict = Depends(get_current_user_payload)
):
    """
    Suggest optimal product bundles based on target features
    """
    service = get_gemini_service()
    if not service:
        raise HTTPException(status_code=503, detail="AI service unavailable. Please set GEMINI_API_KEY environment variable.")
    
    try:
        bundle_suggestion = await service.suggest_product_bundles(
            base_product_id=request.base_product_id,
            target_features=request.target_features,
            budget_constraint=request.budget_constraint
        )
        return bundle_suggestion
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Bundle suggestion failed: {str(e)}")

@router.post("/analyze-uniqueness")
async def analyze_uniqueness(
    request: UniquenessAnalysisRequest,
    current_user: dict = Depends(get_current_user_payload)
):
    """
    Analyze product uniqueness compared to competitors
    """
    service = get_gemini_service()
    if not service:
        raise HTTPException(status_code=503, detail="AI service unavailable. Please set GEMINI_API_KEY environment variable.")
    
    try:
        analysis = await service.analyze_product_uniqueness(
            product_configuration=request.product_configuration,
            competitor_products=request.competitor_products
        )
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Uniqueness analysis failed: {str(e)}")

@router.post("/optimize-pricing")
async def optimize_pricing(
    request: PricingOptimizationRequest,
    current_user: dict = Depends(get_current_user_payload)
):
    """
    Optimize pricing strategy using AI
    """
    service = get_gemini_service()
    if not service:
        raise HTTPException(status_code=503, detail="AI service unavailable. Please set GEMINI_API_KEY environment variable.")
    
    try:
        pricing_optimization = await service.optimize_pricing_strategy(
            product_features=request.product_features,
            market_data=request.market_data,
            cost_structure=request.cost_structure
        )
        return pricing_optimization
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pricing optimization failed: {str(e)}")

@router.post("/suggest-product-modules")
async def suggest_product_modules(
    request: SuggestProductModulesRequest,
    current_user: dict = Depends(get_current_user_payload)
):
    """
    Suggest missing modules for a product based on its context
    """
    service = get_gemini_service()
    if not service:
        raise HTTPException(status_code=503, detail="AI service unavailable. Please set GEMINI_API_KEY environment variable.")
    
    try:
        suggestion = await service.suggest_modules_for_product(
            product_name=request.product_name,
            product_description=request.product_description,
            existing_modules=request.existing_modules,
            available_modules=request.available_modules
        )
        return suggestion
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Module suggestion failed: {str(e)}")

@router.get("/health")
async def health_check(
    current_user: dict = Depends(get_current_user_payload)
):
    """
    Check if AI service is healthy
    """
    service = get_gemini_service()
    if not service:
        return {
            "status": "unavailable",
            "service": "Gemini AI",
            "message": "GEMINI_API_KEY environment variable not set"
        }
    
    try:
        # Simple test to verify AI service connectivity
        test_response = await service.generate_product_recommendations(
            target_market="general",
            hospital_size="small",
            budget_range="low"
        )
        return {
            "status": "healthy",
            "service": "Gemini AI",
            "model": service.model_name,
            "test_recommendations_count": len(test_response)
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"AI service unhealthy: {str(e)}")