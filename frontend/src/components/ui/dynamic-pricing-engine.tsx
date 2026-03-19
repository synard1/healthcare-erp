import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Loader2, TrendingUp, DollarSign, Calculator, Zap } from 'lucide-react';
import { aiApi } from '@/api/users';

interface PricingSuggestion {
  monthly_price: number;
  yearly_price: number;
  tiered_pricing: {
    basic: number;
    standard: number;
    premium: number;
  };
  value_analysis: string;
  competitive_position: string;
}

interface DynamicPricingEngineProps {
  productFeatures: string[];
  onPricingUpdate?: (pricing: PricingSuggestion) => void;
}

export const DynamicPricingEngine: React.FC<DynamicPricingEngineProps> = ({
  productFeatures,
  onPricingUpdate
}) => {
  const [loading, setLoading] = useState(false);
  const [pricingSuggestion, setPricingSuggestion] = useState<PricingSuggestion | null>(null);
  const [error, setError] = useState<string | null>(null);
  
  const [formData, setFormData] = useState({
    market_data: {
      competitor_prices: {
        low: 200000,
        medium: 500000,
        high: 1000000
      },
      target_market: 'general',
      hospital_size: 'medium'
    },
    cost_structure: {
      base_cost: 100000,
      feature_cost: 50000,
      support_cost: 20000,
      profit_margin: 0.3
    }
  });
  
  const handleOptimizePricing = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await aiApi.optimizePricing({
        product_features: productFeatures,
        market_data: formData.market_data,
        cost_structure: formData.cost_structure
      });
      
      setPricingSuggestion(response);
      onPricingUpdate?.(response);
    } catch (err) {
      setError('Failed to optimize pricing. Please try again.');
      console.error('Pricing optimization error:', err);
    } finally {
      setLoading(false);
    }
  };
  
  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('id-ID', { 
      style: 'currency', 
      currency: 'IDR', 
      maximumFractionDigits: 0 
    }).format(value);
  };
  
  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Zap className="h-5 w-5 text-yellow-500" />
            AI Dynamic Pricing Engine
          </CardTitle>
          <CardDescription>
            Get AI-powered pricing optimization based on your product features and market data
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="target_market">Target Market</Label>
              <Input
                id="target_market"
                value={formData.market_data.target_market}
                onChange={(e) => setFormData({
                  ...formData,
                  market_data: {
                    ...formData.market_data,
                    target_market: e.target.value
                  }
                })}
                placeholder="e.g., general, specialty, clinic"
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="hospital_size">Hospital Size</Label>
              <Input
                id="hospital_size"
                value={formData.market_data.hospital_size}
                onChange={(e) => setFormData({
                  ...formData,
                  market_data: {
                    ...formData.market_data,
                    hospital_size: e.target.value
                  }
                })}
                placeholder="e.g., small, medium, large"
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="base_cost">Base Cost (IDR)</Label>
              <Input
                id="base_cost"
                type="number"
                value={formData.cost_structure.base_cost}
                onChange={(e) => setFormData({
                  ...formData,
                  cost_structure: {
                    ...formData.cost_structure,
                    base_cost: parseInt(e.target.value) || 0
                  }
                })}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="feature_cost">Feature Cost (IDR)</Label>
              <Input
                id="feature_cost"
                type="number"
                value={formData.cost_structure.feature_cost}
                onChange={(e) => setFormData({
                  ...formData,
                  cost_structure: {
                    ...formData.cost_structure,
                    feature_cost: parseInt(e.target.value) || 0
                  }
                })}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="profit_margin">Profit Margin (%)</Label>
              <Input
                id="profit_margin"
                type="number"
                step="0.01"
                value={formData.cost_structure.profit_margin * 100}
                onChange={(e) => setFormData({
                  ...formData,
                  cost_structure: {
                    ...formData.cost_structure,
                    profit_margin: (parseFloat(e.target.value) || 0) / 100
                  }
                })}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="competitor_low">Competitor Low Price (IDR)</Label>
              <Input
                id="competitor_low"
                type="number"
                value={formData.market_data.competitor_prices.low}
                onChange={(e) => setFormData({
                  ...formData,
                  market_data: {
                    ...formData.market_data,
                    competitor_prices: {
                      ...formData.market_data.competitor_prices,
                      low: parseInt(e.target.value) || 0
                    }
                  }
                })}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="competitor_medium">Competitor Medium Price (IDR)</Label>
              <Input
                id="competitor_medium"
                type="number"
                value={formData.market_data.competitor_prices.medium}
                onChange={(e) => setFormData({
                  ...formData,
                  market_data: {
                    ...formData.market_data,
                    competitor_prices: {
                      ...formData.market_data.competitor_prices,
                      medium: parseInt(e.target.value) || 0
                    }
                  }
                })}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="competitor_high">Competitor High Price (IDR)</Label>
              <Input
                id="competitor_high"
                type="number"
                value={formData.market_data.competitor_prices.high}
                onChange={(e) => setFormData({
                  ...formData,
                  market_data: {
                    ...formData.market_data,
                    competitor_prices: {
                      ...formData.market_data.competitor_prices,
                      high: parseInt(e.target.value) || 0
                    }
                  }
                })}
              />
            </div>
          </div>
          
          <div className="space-y-2">
            <Label htmlFor="product_features">Product Features ({productFeatures.length})</Label>
            <Textarea
              id="product_features"
              value={productFeatures.join(', ')}
              readOnly
              rows={2}
              className="bg-muted"
            />
          </div>
          
          <Button 
            onClick={handleOptimizePricing}
            disabled={loading || productFeatures.length === 0}
            className="w-full"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                Optimizing Pricing...
              </>
            ) : (
              <>
                <Calculator className="h-4 w-4 mr-2" />
                Optimize Pricing with AI
              </>
            )}
          </Button>
          
          {error && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-700 text-sm">{error}</p>
            </div>
          )}
        </CardContent>
      </Card>
      
      {pricingSuggestion && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-green-500" />
              AI Pricing Recommendations
            </CardTitle>
            <CardDescription>
              Optimized pricing strategy based on your product features and market analysis
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-4">
                <div>
                  <h4 className="font-semibold mb-2 flex items-center gap-2">
                    <DollarSign className="h-4 w-4 text-green-500" />
                    Subscription Pricing
                  </h4>
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <span>Monthly:</span>
                      <span className="font-bold text-lg">{formatCurrency(pricingSuggestion.monthly_price)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Yearly (Save 10%):</span>
                      <span className="font-bold text-lg">{formatCurrency(pricingSuggestion.yearly_price)}</span>
                    </div>
                  </div>
                </div>
                
                <div>
                  <h4 className="font-semibold mb-2">Tiered Pricing</h4>
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <span>Basic:</span>
                      <span className="font-medium">{formatCurrency(pricingSuggestion.tiered_pricing.basic)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Standard:</span>
                      <span className="font-medium">{formatCurrency(pricingSuggestion.tiered_pricing.standard)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Premium:</span>
                      <span className="font-medium">{formatCurrency(pricingSuggestion.tiered_pricing.premium)}</span>
                    </div>
                  </div>
                </div>
              </div>
              
              <div className="space-y-4">
                <div>
                  <h4 className="font-semibold mb-2">Value Analysis</h4>
                  <p className="text-sm text-muted-foreground">{pricingSuggestion.value_analysis}</p>
                </div>
                
                <div>
                  <h4 className="font-semibold mb-2">Competitive Position</h4>
                  <Badge 
                    variant={pricingSuggestion.competitive_position.includes('competitive') ? 'default' : 'secondary'}
                    className="text-sm"
                  >
                    {pricingSuggestion.competitive_position}
                  </Badge>
                </div>
                
                <div>
                  <h4 className="font-semibold mb-2">Feature Analysis</h4>
                  <div className="space-y-1">
                    <div className="flex justify-between text-sm">
                      <span>Features Count:</span>
                      <span>{productFeatures.length}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span>Estimated Value:</span>
                      <span>{formatCurrency(productFeatures.length * formData.cost_structure.feature_cost)}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            
            <div className="pt-4 border-t">
              <Button 
                variant="outline" 
                className="w-full"
                onClick={() => {
                  // Apply pricing to product form
                  onPricingUpdate?.(pricingSuggestion);
                }}
              >
                Apply This Pricing Strategy
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
      
      {productFeatures.length === 0 && (
        <Card>
          <CardContent className="p-8 text-center">
            <Calculator className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-lg font-medium mb-2">Add Features First</h3>
            <p className="text-muted-foreground">
              Select product features in the product form to enable AI pricing optimization.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
};