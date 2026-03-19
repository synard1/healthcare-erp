import os
import json
import re
import traceback
import warnings
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

# Suppress all warnings for this module
warnings.filterwarnings("ignore")

import google.generativeai as genai

class ProductRecommendation(BaseModel):
    """Model for AI-generated product recommendations"""
    product_id: str
    product_name: str
    recommendation_score: float
    reasoning: str
    suggested_modules: List[str]
    pricing_suggestion: Dict[str, float]

class GeminiAIService:
    """Service for Gemini AI integration for product recommendations"""
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        self.base_url = base_url or os.getenv('GEMINI_BASE_URL')
        self.model_name = os.getenv('GEMINI_MODEL', 'gemma-3-27b-it')
        
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required")
        
        # Configure Gemini AI
        genai.configure(api_key=self.api_key)
        
        if self.base_url:
            # Custom base URL support
            genai.configure(base_url=self.base_url)
        
        self.model = genai.GenerativeModel(self.model_name)
    
    async def generate_product_recommendations(
        self, 
        target_market: str,
        hospital_size: str,
        budget_range: str,
        existing_modules: List[str] = None
    ) -> List[ProductRecommendation]:
        """Generate AI-powered product recommendations"""
        
        prompt = f"""
        You are a hospital ERP product recommendation expert. Based on the following criteria:
        
        Target Market: {target_market}
        Hospital Size: {hospital_size}
        Budget Range: {budget_range}
        Existing Modules: {existing_modules or 'None'}
        
        Please recommend the most suitable product packages from our hospital ERP system.
        Consider factors like:
        - Feature requirements for {target_market} hospitals
        - Scalability for {hospital_size} hospital
        - Budget constraints ({budget_range})
        - Integration with existing modules
        
        Provide recommendations with:
        1. Product name and ID
        2. Recommendation score (0-1)
        3. Reasoning for the recommendation
        4. Suggested modules to include
        5. Pricing suggestions
        
        Format your response as a JSON array of recommendations.
        """
        
        try:
            response = self.model.generate_content(prompt)
            
            # Parse the response and convert to ProductRecommendation objects
            recommendations = self._parse_recommendations(response.text)
            return recommendations
            
        except Exception as e:
            print(f"Error generating recommendations: {e}")
            # Fallback to rule-based recommendations
            return self._get_fallback_recommendations(target_market, hospital_size, budget_range)
    
    async def suggest_product_bundles(
        self,
        base_product_id: str,
        target_features: List[str],
        budget_constraint: float
    ) -> Dict[str, Any]:
        """Suggest optimal product bundles based on target features"""
        
        prompt = f"""
        You are a hospital ERP bundle optimization expert. Given:
        
        Base Product ID: {base_product_id}
        Target Features: {target_features}
        Budget Constraint: {budget_constraint}
        
        Suggest the most cost-effective bundle of modules and sub-modules that:
        - Includes all target features
        - Stays within budget
        - Maximizes value for money
        - Considers feature dependencies
        
        Provide:
        1. Recommended bundle configuration
        2. Total cost
        3. Cost savings compared to individual purchases
        4. Justification for the bundle
        
        Format as JSON.
        """
        
        try:
            response = self.model.generate_content(prompt)
            return self._parse_bundle_suggestion(response.text)
            
        except Exception as e:
            print(f"Error suggesting bundles: {e}")
            return self._get_fallback_bundle(base_product_id, target_features, budget_constraint)
    
    async def suggest_modules_for_product(
        self,
        product_name: str,
        product_description: str,
        existing_modules: List[Dict[str, Any]],
        available_modules: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Suggest missing modules, sub-modules, and features for a product based on its context"""
        try:
            # existing_modules is now a hierarchical tree (modules -> sub-modules -> features)
            existing_data_json = json.dumps(existing_modules, indent=2)
            
            available_data = []
            for m in available_modules:
                if isinstance(m, dict):
                    available_data.append({
                        'id': str(m.get('id', '')),
                        'name': str(m.get('name', '')),
                        'label': str(m.get('label', ''))
                    })

            prompt = f"""
            You are a hospital ERP product architect. I have a product with the following details:
            
            Product Name: {product_name}
            Description: {product_description}
            
            Currently Assigned Stack (Modules, Sub-modules, Features):
            {existing_data_json}
            
            Available Global Modules to Add:
            {json.dumps(available_data, indent=2)}
            
            Based on the product name and description, suggest up to 3 architectural additions to make the product's stack complete and competitive. 
            You can suggest:
            1. Suggesting an existing global module from the 'Available Global Modules' list.
            2. Suggesting creating a NEW Sub-module under one of the 'Currently Assigned Stack' modules.
            3. Suggesting creating a NEW Feature under one of the 'Currently Assigned Stack' sub-modules.
            
            Provide your response as a JSON object with:
            1. "suggestions": A list of objects containing:
               - "type": MUST be one of "module", "submodule", or "feature".
               - "module_id": (Only for type="module") The exact ID from the Available Global Modules list.
               - "module_name": The human-readable name of the suggestion (REQUIRED for all types). For submodules/features, this should be the same as suggested_label.
               - "parent_id": (Required if type is "submodule" or "feature") The exact ID of the parent module or sub-module from the Currently Assigned Stack.
               - "parent_name": The name of the parent item to give context.
               - "suggested_name": (Required if type="submodule" or "feature") The technical short name (snake_case) of the new item.
               - "suggested_label": (Required if type="submodule" or "feature") The human readable label for the UI.
               - "suggested_description": (Required if type="submodule" or "feature") Brief description explaining the clinical or operational value.
               - "reasoning": Why this specific addition is highly recommended for this product.
            2. "overall_analysis": A brief sentence on the product's current stack completeness and logical gaps.
            
            CRITICAL RULES:
            - Always include "module_name" for ALL types.
            - Ensure any "module" suggestion uses the exact ID from the 'Available Global Modules' list.
            - Ensure any "submodule" or "feature" suggestion uses a valid "parent_id" from the 'Currently Assigned Stack'.
            - For new submodules/features, suggest names that are professional and contextually relevant to a Hospital ERP.
            
            Format as JSON.
            """
            
            response = self.model.generate_content(prompt)
            
            # Handle potential safety block where response.text would raise an error
            try:
                response_text = response.text
            except (ValueError, IndexError):
                # This happens when Gemini blocks the response for safety reasons
                return {
                    "suggestions": [],
                    "overall_analysis": "I was unable to analyze this product stack due to safety filters. Please try with different product details."
                }
            
            # Find JSON in response using regex
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))
            
            # Fallback to direct parse
            return json.loads(response_text)
            
        except Exception as e:
            print(f"Error in suggest_modules_for_product: {str(e)}")
            traceback.print_exc()
            return {
                "suggestions": [],
                "overall_analysis": f"AI was unable to provide suggestions at this time. (Error: {str(e)})"
            }
    
    async def analyze_product_uniqueness(
        self,
        product_configuration: Dict[str, Any],
        competitor_products: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze product uniqueness compared to competitors"""
        
        prompt = f"""
        Analyze the uniqueness of this hospital ERP product configuration:
        
        Product Configuration: {product_configuration}
        Competitor Products: {competitor_products}
        
        Provide analysis of:
        1. Unique selling points
        2. Competitive advantages
        3. Potential gaps
        4. Market positioning
        5. Pricing strategy recommendations
        
        Format as JSON.
        """
        
        try:
            response = self.model.generate_content(prompt)
            return self._parse_uniqueness_analysis(response.text)
            
        except Exception as e:
            print(f"Error analyzing uniqueness: {e}")
            return {"error": "Analysis failed", "fallback": True}
    
    async def optimize_pricing_strategy(
        self,
        product_features: List[str],
        market_data: Dict[str, Any],
        cost_structure: Dict[str, float]
    ) -> Dict[str, Any]:
        """Optimize pricing strategy using AI"""
        
        prompt = f"""
        Optimize pricing strategy for hospital ERP product with features:
        
        Features: {product_features}
        Market Data: {market_data}
        Cost Structure: {cost_structure}
        
        Provide optimized pricing recommendations including:
        1. Monthly subscription price
        2. Yearly subscription price (with discount)
        3. Tiered pricing suggestions
        4. Value-based pricing analysis
        5. Competitive positioning
        
        Format as JSON.
        """
        
        try:
            response = self.model.generate_content(prompt)
            return self._parse_pricing_optimization(response.text)
            
        except Exception as e:
            print(f"Error optimizing pricing: {e}")
            return self._get_fallback_pricing(product_features, market_data, cost_structure)
    
    def _parse_recommendations(self, response_text: str) -> List[ProductRecommendation]:
        """Parse AI response into structured recommendations"""
        # This is a simplified parser - in production, you'd want more robust parsing
        try:
            # Extract JSON from response
            import json
            import re
            
            # Find JSON array in response
            json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if json_match:
                recommendations_data = json.loads(json_match.group())
            else:
                # Fallback to manual parsing
                recommendations_data = self._manual_parse_recommendations(response_text)
            
            recommendations = []
            for rec_data in recommendations_data:
                recommendation = ProductRecommendation(
                    product_id=rec_data.get('product_id', ''),
                    product_name=rec_data.get('product_name', ''),
                    recommendation_score=rec_data.get('recommendation_score', 0.5),
                    reasoning=rec_data.get('reasoning', ''),
                    suggested_modules=rec_data.get('suggested_modules', []),
                    pricing_suggestion=rec_data.get('pricing_suggestion', {})
                )
                recommendations.append(recommendation)
            
            return recommendations
            
        except Exception as e:
            print(f"Error parsing recommendations: {e}")
            return []
    
    def _manual_parse_recommendations(self, text: str) -> List[Dict[str, Any]]:
        """Manual parsing fallback"""
        # Simple fallback parsing logic
        return [
            {
                "product_id": "default-1",
                "product_name": "AI Recommended Package",
                "recommendation_score": 0.8,
                "reasoning": "AI analysis suggests this package based on your criteria",
                "suggested_modules": ["core", "billing", "patient-management"],
                "pricing_suggestion": {"monthly": 500, "yearly": 5000}
            }
        ]
    
    def _parse_bundle_suggestion(self, response_text: str) -> Dict[str, Any]:
        """Parse bundle suggestion response"""
        try:
            import json
            return json.loads(response_text)
        except:
            return {
                "bundle_configuration": {"modules": ["core", "billing"]},
                "total_cost": 1000,
                "cost_savings": 200,
                "justification": "Fallback bundle suggestion"
            }
    
    def _parse_uniqueness_analysis(self, response_text: str) -> Dict[str, Any]:
        """Parse uniqueness analysis response"""
        try:
            import json
            return json.loads(response_text)
        except:
            return {
                "unique_selling_points": ["Comprehensive feature set"],
                "competitive_advantages": ["Better pricing"],
                "potential_gaps": ["Limited customization"],
                "market_positioning": "Mid-market",
                "pricing_recommendations": {"monthly": 300, "yearly": 3000}
            }
    
    def _parse_pricing_optimization(self, response_text: str) -> Dict[str, Any]:
        """Parse pricing optimization response"""
        try:
            import json
            return json.loads(response_text)
        except:
            return {
                "monthly_price": 400,
                "yearly_price": 4000,
                "tiered_pricing": {"basic": 200, "premium": 600},
                "value_analysis": "Good value for features",
                "competitive_position": "Competitive"
            }
    
    def _get_fallback_recommendations(
        self, 
        target_market: str, 
        hospital_size: str, 
        budget_range: str
    ) -> List[ProductRecommendation]:
        """Fallback recommendations when AI fails"""
        return [
            ProductRecommendation(
                product_id="fallback-1",
                product_name=f"{target_market} Basic Package",
                recommendation_score=0.7,
                reasoning=f"Suitable for {hospital_size} hospitals within {budget_range} budget",
                suggested_modules=["core", "patient-management"],
                pricing_suggestion={"monthly": 300, "yearly": 3000}
            )
        ]
    
    def _get_fallback_bundle(
        self, 
        base_product_id: str, 
        target_features: List[str], 
        budget_constraint: float
    ) -> Dict[str, Any]:
        """Fallback bundle suggestion"""
        return {
            "bundle_configuration": {
                "base_product": base_product_id,
                "additional_modules": target_features[:3]  # Limit to first 3 features
            },
            "total_cost": budget_constraint * 0.8,  # 20% discount
            "cost_savings": budget_constraint * 0.2,
            "justification": "Fallback bundle based on budget constraint"
        }
    
    def _get_fallback_pricing(
        self, 
        product_features: List[str], 
        market_data: Dict[str, Any], 
        cost_structure: Dict[str, float]
    ) -> Dict[str, Any]:
        """Fallback pricing strategy"""
        base_cost = cost_structure.get('base_cost', 100)
        feature_count = len(product_features)
        
        return {
            "monthly_price": base_cost + (feature_count * 50),
            "yearly_price": (base_cost + (feature_count * 50)) * 10 * 0.9,  # 10% discount
            "tiered_pricing": {
                "basic": base_cost,
                "standard": base_cost + 100,
                "premium": base_cost + 200
            },
            "value_analysis": "Standard pricing based on feature count",
            "competitive_position": "Market average"
        }