import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Loader2, Sparkles, TrendingUp, DollarSign, Users, Building } from 'lucide-react';
import { aiApi } from '@/api/users';

interface Recommendation {
  product_id: string;
  product_name: string;
  recommendation_score: number;
  reasoning: string;
  suggested_modules: string[];
  pricing_suggestion: {
    monthly: number;
    yearly: number;
  };
}

interface AIRecommendationEngineProps {
  onRecommendationSelect?: (recommendation: Recommendation) => void;
}

export const AIRecommendationEngine: React.FC<AIRecommendationEngineProps> = ({
  onRecommendationSelect
}) => {
  const [loading, setLoading] = useState(false);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [error, setError] = useState<string | null>(null);
  
  const [formData, setFormData] = useState({
    target_market: '',
    hospital_size: '',
    budget_range: '',
    existing_modules: [] as string[]
  });
  
  const handleGenerateRecommendations = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await aiApi.recommendProducts({
        target_market: formData.target_market,
        hospital_size: formData.hospital_size,
        budget_range: formData.budget_range,
        existing_modules: formData.existing_modules
      });
      
      setRecommendations(response);
    } catch (err) {
      setError('Failed to generate recommendations. Please try again.');
      console.error('AI recommendation error:', err);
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
  
  const getScoreColor = (score: number) => {
    if (score >= 0.8) return 'bg-green-500';
    if (score >= 0.6) return 'bg-yellow-500';
    return 'bg-red-500';
  };
  
  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-purple-500" />
            AI Product Recommendation Engine
          </CardTitle>
          <CardDescription>
            Get AI-powered product recommendations based on your hospital's specific needs
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="target_market">Target Market</Label>
              <Select 
                value={formData.target_market} 
                onValueChange={(value) => setFormData({...formData, target_market: value})}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select target market" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="general">General Hospital</SelectItem>
                  <SelectItem value="specialty">Specialty Hospital</SelectItem>
                  <SelectItem value="clinic">Clinic</SelectItem>
                  <SelectItem value="research">Research Hospital</SelectItem>
                  <SelectItem value="teaching">Teaching Hospital</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="hospital_size">Hospital Size</Label>
              <Select 
                value={formData.hospital_size} 
                onValueChange={(value) => setFormData({...formData, hospital_size: value})}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select hospital size" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="small">Small (&lt;50 beds)</SelectItem>
                  <SelectItem value="medium">Medium (50-200 beds)</SelectItem>
                  <SelectItem value="large">Large (200+ beds)</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="budget_range">Budget Range</Label>
              <Select 
                value={formData.budget_range} 
                onValueChange={(value) => setFormData({...formData, budget_range: value})}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select budget range" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="low">Low (&lt;1M IDR/month)</SelectItem>
                  <SelectItem value="medium">Medium (1M-5M IDR/month)</SelectItem>
                  <SelectItem value="high">High (&gt;5M IDR/month)</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="existing_modules">Existing Modules (Optional)</Label>
              <Input 
                id="existing_modules"
                placeholder="e.g., billing, patient-management"
                value={formData.existing_modules.join(', ')}
                onChange={(e) => setFormData({...formData, existing_modules: e.target.value.split(', ').filter(Boolean)})}
              />
            </div>
          </div>
          
          <Button 
            onClick={handleGenerateRecommendations}
            disabled={loading || !formData.target_market || !formData.hospital_size || !formData.budget_range}
            className="w-full"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                Generating Recommendations...
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4 mr-2" />
                Generate AI Recommendations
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
      
      {recommendations.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-green-500" />
              AI Recommendations ({recommendations.length})
            </CardTitle>
            <CardDescription>
              Based on your criteria, here are the recommended product packages
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {recommendations.map((rec, index) => (
              <div key={rec.product_id} className="border rounded-lg p-4 hover:bg-accent/50 transition-colors">
                <div className="flex justify-between items-start mb-3">
                  <div>
                    <h3 className="font-semibold text-lg">{rec.product_name}</h3>
                    <p className="text-sm text-muted-foreground mt-1">{rec.reasoning}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge className={getScoreColor(rec.recommendation_score)}>
                      {Math.round(rec.recommendation_score * 100)}% Match
                    </Badge>
                    <span className="text-xs text-muted-foreground">#{index + 1}</span>
                  </div>
                </div>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-3">
                  <div className="space-y-2">
                    <div className="flex items-center gap-2 text-sm">
                      <Building className="h-4 w-4 text-blue-500" />
                      <span className="font-medium">Suggested Modules:</span>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {rec.suggested_modules.map(module => (
                        <Badge key={module} variant="outline" className="text-xs">
                          {module}
                        </Badge>
                      ))}
                    </div>
                  </div>
                  
                  <div className="space-y-2">
                    <div className="flex items-center gap-2 text-sm">
                      <DollarSign className="h-4 w-4 text-green-500" />
                      <span className="font-medium">Pricing:</span>
                    </div>
                    <div className="space-y-1">
                      <div className="flex justify-between text-sm">
                        <span>Monthly:</span>
                        <span className="font-medium">{formatCurrency(rec.pricing_suggestion.monthly)}</span>
                      </div>
                      <div className="flex justify-between text-sm">
                        <span>Yearly (Save 10%):</span>
                        <span className="font-medium">{formatCurrency(rec.pricing_suggestion.yearly)}</span>
                      </div>
                    </div>
                  </div>
                </div>
                
                <div className="flex justify-end">
                  <Button 
                    variant="outline" 
                    size="sm"
                    onClick={() => onRecommendationSelect?.(rec)}
                  >
                    Select This Package
                  </Button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
      
      {recommendations.length === 0 && !loading && !error && (
        <Card>
          <CardContent className="p-8 text-center">
            <Sparkles className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-lg font-medium mb-2">Ready for AI Recommendations</h3>
            <p className="text-muted-foreground">
              Fill out the form above to get AI-powered product recommendations tailored to your hospital's needs.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
};