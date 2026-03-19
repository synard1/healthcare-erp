import React, { useState, useMemo } from 'react';
import { useNavigate } from 'react-router';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Plus, Edit, Trash2, Search, Loader2, Building, Stethoscope, Wallet, Users, Package, BarChart, Settings, Calculator, ShieldCheck, Activity, Pill, LayoutDashboard, Calendar, LayoutGrid, List, ArrowUpRight, Power } from 'lucide-react';
import { Switch } from '@/components/ui/switch';
import { productsApi, modulesApi } from '@/api/users';
import { ProductResponse, ProductCreate, ProductUpdate, ModuleResponse } from '@/api/users';
import { AIRecommendationEngine } from '@/components/ui/ai-recommendation-engine';
import { DynamicPricingEngine } from '@/components/ui/dynamic-pricing-engine';
import { cn } from '@/lib/utils';
import ProductBundlesPanel from '../stack/product-bundles-panel';

const iconComponents: Record<string, React.ReactNode> = {
  Building: <Building className="w-5 h-5 text-blue-500" />,
  Stethoscope: <Stethoscope className="w-5 h-5 text-emerald-500" />,
  Wallet: <Wallet className="w-5 h-5 text-orange-500" />,
  Users: <Users className="w-5 h-5 text-green-500" />,
  Package: <Package className="w-5 h-5 text-amber-600" />,
  BarChart: <BarChart className="w-5 h-5 text-purple-500" />,
  ShieldCheck: <ShieldCheck className="w-5 h-5 text-indigo-500" />,
  Activity: <Activity className="w-5 h-5 text-rose-500" />,
  Pill: <Pill className="w-5 h-5 text-teal-500" />,
  LayoutDashboard: <LayoutDashboard className="w-5 h-5 text-sky-500" />,
  Calendar: <Calendar className="w-5 h-5 text-cyan-500" />,
};

export function Products() {
  const navigate = useNavigate();
  const [products, setProducts] = useState<ProductResponse[]>([]);
  const [modules, setModules] = useState<ModuleResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [isCreating, setIsCreating] = useState(false);
  const [editingProduct, setEditingProduct] = useState<ProductResponse | null>(null);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [activeTab, setActiveTab] = useState<'products' | 'ai' | 'bundles'>('products');
  const [pricingDialogOpen, setPricingDialogOpen] = useState(false);
  const [productFeatures, setProductFeatures] = useState<string[]>([]);

  const [formData, setFormData] = useState<ProductCreate>({
    name: '',
    sku: '',
    description: '',
    icon: 'Building',
    is_active: true,
    is_core: false,
    sort_order: 0,
    price_monthly: 0,
    price_yearly: 0,
  });

  React.useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const productsData = await productsApi.list();
      setProducts(productsData);
      
      try {
        const modulesData = await modulesApi.list();
        setModules(modulesData);
      } catch (modErr) {
        console.warn('Modules API failed, continuing without modules:', modErr);
      }
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
    }
  };

  const filteredProducts = useMemo(() => {
    if (!searchTerm) return products;
    const q = searchTerm.toLowerCase();
    return products.filter(p => 
      p.name.toLowerCase().includes(q) || 
      p.sku?.toLowerCase().includes(q) ||
      p.description?.toLowerCase().includes(q)
    );
  }, [products, searchTerm]);

  const handleCreate = async () => {
    try {
      await productsApi.create(formData);
      setIsCreating(false);
      setFormData({
        name: '',
        sku: '',
        description: '',
        icon: 'Building',
        is_active: true,
        is_core: false,
        sort_order: 0,
        price_monthly: 0,
        price_yearly: 0,
      });
      loadData();
    } catch (error) {
      console.error('Error creating product:', error);
    }
  };

  const handleUpdate = async () => {
    if (!editingProduct) return;
    try {
      const updateData: ProductUpdate = {
        name: formData.name,
        description: formData.description,
        icon: formData.icon,
        is_active: formData.is_active,
        is_core: formData.is_core,
        sort_order: formData.sort_order,
        price_monthly: formData.price_monthly,
        price_yearly: formData.price_yearly,
      };
      await productsApi.update(editingProduct.id, updateData);
      setEditingProduct(null);
      setFormData({
        name: '',
        sku: '',
        description: '',
        icon: 'Building',
        is_active: true,
        is_core: false,
        sort_order: 0,
        price_monthly: 0,
        price_yearly: 0,
      });
      loadData();
    } catch (error) {
      console.error('Error updating product:', error);
    }
  };

  const handleDelete = async (productId: string) => {
    if (!confirm('Are you sure you want to delete this product?')) return;
    try {
      await productsApi.delete(productId);
      loadData();
    } catch (error) {
      console.error('Error deleting product:', error);
    }
  };

  const handleToggleStatus = async (product: ProductResponse) => {
    try {
      await productsApi.update(product.id, { is_active: !product.is_active });
      loadData();
    } catch (error) {
      console.error('Error toggling product status:', error);
    }
  };

  const startEdit = (product: ProductResponse) => {
    setEditingProduct(product);
    setFormData({
      name: product.name,
      sku: product.sku || '',
      description: product.description || '',
      icon: product.icon || 'Building',
      is_active: product.is_active,
      is_core: product.is_core,
      sort_order: product.sort_order,
      price_monthly: product.price_monthly || 0,
      price_yearly: product.price_yearly || 0,
    });
  };

  const cancelForm = () => {
    setIsCreating(false);
    setEditingProduct(null);
    setFormData({
      name: '',
      sku: '',
      description: '',
      icon: 'Building',
      is_active: true,
      is_core: false,
      sort_order: 0,
      price_monthly: 0,
      price_yearly: 0,
    });
  };

  const formatCurrency = (value: number | null) => {
    if (!value) return 'Free';
    return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }).format(value);
  };

  const getModuleCount = (productId: string) => {
    return modules.filter(m => m.product_id === productId).length;
  };

  const openModuleManagement = (product: ProductResponse) => {
    navigate(`/products/${product.id}/stack`);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header Section */}
      <div className="flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4">
        <div className="flex-1">
          <h1 className="text-2xl lg:text-3xl font-bold tracking-tight">Product Command Center</h1>
          <p className="text-muted-foreground mt-1 text-sm">
            Design, build, and distribute hospital ERP packages at scale.
          </p>
        </div>
        <div className="flex items-center gap-3 flex-wrap">
          <Tabs value={activeTab} onValueChange={(v: any) => setActiveTab(v)} className="w-auto">
            <TabsList className="bg-muted/50 border border-border/50">
              <TabsTrigger value="products">Catalog</TabsTrigger>
              <TabsTrigger value="ai" className="gap-2">
                <Activity className="w-4 h-4" />
                AI Strategy
              </TabsTrigger>
              <TabsTrigger value="bundles" className="gap-2 text-indigo-400 data-[state=active]:text-indigo-500">
                <Package className="w-4 h-4" />
                Suites
              </TabsTrigger>
            </TabsList>
          </Tabs>
          
          <Button onClick={() => setIsCreating(true)} className="shadow-lg shadow-primary/20 transition-all hover:scale-105">
            <Plus className="w-4 h-4 mr-2" />
            New Suite
          </Button>
        </div>
      </div>

      {activeTab === 'products' && (
        <div className="space-y-6">
          {/* Toolbar */}
          <div className="flex flex-col sm:flex-row justify-between gap-4 bg-card/50 p-4 rounded-xl border border-border/40 backdrop-blur-sm">
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search suites, modules, or SKUs..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 bg-background/50 border-border/40 focus:ring-primary/20"
              />
            </div>
            <div className="flex items-center gap-3">
              <div className="flex bg-muted p-1 rounded-md border border-border/50">
                <Button 
                  variant={viewMode === 'grid' ? 'secondary' : 'ghost'} 
                  size="sm" 
                  className="h-8 px-3"
                  onClick={() => setViewMode('grid')}
                >
                  <LayoutGrid className="w-4 h-4 mr-1" />
                  Grid
                </Button>
                <Button 
                  variant={viewMode === 'list' ? 'secondary' : 'ghost'} 
                  size="sm" 
                  className="h-8 px-3"
                  onClick={() => setViewMode('list')}
                >
                  <List className="w-4 h-4 mr-1" />
                  List
                </Button>
              </div>
            </div>
          </div>

          {/* Product Creation/Editing Panel */}
          <Sheet open={isCreating || !!editingProduct} onOpenChange={(open) => !open && cancelForm()}>
            <SheetContent className="sm:max-w-[540px] overflow-y-auto">
              <SheetHeader className="mb-6">
                <SheetTitle className="text-2xl">{editingProduct ? 'Edit Suite' : 'Configure New Suite'}</SheetTitle>
                <SheetDescription>
                  Define the core properties and pricing for this product package.
                </SheetDescription>
              </SheetHeader>
              
              <div className="space-y-6 py-4">
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label>Suite Name</Label>
                      <Input 
                        value={formData.name} 
                        onChange={(e) => setFormData({...formData, name: e.target.value})} 
                        placeholder="Elite Health Suite"
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Internal SKU</Label>
                      <Input 
                        value={formData.sku || ''} 
                        onChange={(e) => setFormData({...formData, sku: e.target.value})} 
                        placeholder="HOSP-ELITE"
                      />
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label>Visual Representation (Icon)</Label>
                    <div className="grid grid-cols-5 gap-2 border rounded-lg p-2 bg-muted/20">
                      {Object.keys(iconComponents).map(icon => (
                        <Button
                          key={icon}
                          variant={formData.icon === icon ? 'primary' : 'ghost'}
                          className="h-10 p-0"
                          onClick={() => setFormData({...formData, icon})}
                        >
                          {iconComponents[icon]}
                        </Button>
                      ))}
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label>Suite Description</Label>
                    <Textarea 
                      value={formData.description || ''} 
                      onChange={(e) => setFormData({...formData, description: e.target.value})}
                      placeholder="Comprehensive EMR and RCM solution..."
                      className="min-h-[100px]"
                    />
                  </div>

                  <div className="flex items-center justify-between p-4 rounded-lg border bg-card">
                    <div className="space-y-0.5">
                      <Label className="text-base">Active Status</Label>
                      <div className="text-sm text-muted-foreground">Make this suite available in the catalog</div>
                    </div>
                    <Switch
                      checked={formData.is_active}
                      onCheckedChange={(checked: boolean) => setFormData({...formData, is_active: checked})}
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label>Monthly Price (IDR)</Label>
                      <div className="relative">
                        <span className="absolute left-3 top-2.5 text-xs text-muted-foreground">Rp</span>
                        <Input 
                          type="number"
                          className="pl-8"
                          value={formData.price_monthly || 0}
                          onChange={(e) => setFormData({...formData, price_monthly: parseInt(e.target.value) || 0})}
                        />
                      </div>
                    </div>
                    <div className="space-y-2">
                      <Label>Yearly Price (IDR)</Label>
                      <div className="relative">
                        <span className="absolute left-3 top-2.5 text-xs text-muted-foreground">Rp</span>
                        <Input 
                          type="number"
                          className="pl-8"
                          value={formData.price_yearly || 0}
                          onChange={(e) => setFormData({...formData, price_yearly: parseInt(e.target.value) || 0})}
                        />
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex p-4 rounded-lg bg-primary/5 border border-primary/10 items-center justify-between">
                    <div className="space-y-0.5">
                      <div className="text-sm font-medium">Smart Pricing</div>
                      <div className="text-xs text-muted-foreground">Use AI to optimize suite pricing</div>
                    </div>
                    <Button 
                      variant="outline" 
                      size="sm"
                      onClick={() => {
                        const features = formData.description ? 
                          formData.description.split(/[.,]/).filter(f => f.trim().length > 0) : 
                          ['core', 'patient-management', 'billing'];
                        setPricingDialogOpen(true);
                        setProductFeatures(features);
                      }}
                      className="gap-2"
                    >
                      <Calculator className="w-3.5 h-3.5" />
                      Optimize
                    </Button>
                  </div>
                </div>

                <div className="flex flex-col gap-3 pt-6 border-t">
                  <Button 
                    className="w-full h-11" 
                    onClick={editingProduct ? handleUpdate : handleCreate}
                  >
                    {editingProduct ? 'Save Changes' : 'Launch Suite'}
                  </Button>
                  <Button variant="ghost" onClick={cancelForm}>Cancel</Button>
                </div>
              </div>
            </SheetContent>
          </Sheet>

          {/* Catalog Grid View */}
          {viewMode === 'grid' ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredProducts.map(product => (
                <Card 
                  key={product.id} 
                  className={cn(
                    "group relative overflow-hidden transition-all duration-200 hover:shadow-xl hover:shadow-primary/8 border-border/50",
                    product.is_active ? "bg-card" : "bg-card/50 opacity-75"
                  )}
                >
                  {/* Card Body — using raw divs to avoid CardHeader flex layout issues */}
                  <div className="p-5 pb-3 space-y-3">
                    {/* Top Row: Icon + Badge */}
                    <div className="flex items-start justify-between">
                      <div className="w-11 h-11 rounded-xl bg-primary/10 flex items-center justify-center shrink-0 transition-transform duration-200 group-hover:scale-110">
                        {iconComponents[product.icon || 'Building'] || iconComponents.Building}
                      </div>
                      <Badge variant={product.is_active ? "secondary" : "secondary"} className={cn(
                        "text-[10px] shrink-0",
                        product.is_active 
                          ? "bg-emerald-500/10 text-emerald-600 border-emerald-500/20 dark:text-emerald-400" 
                          : "bg-muted text-muted-foreground"
                      )}>
                        {product.is_active ? 'Active' : 'Draft'}
                      </Badge>
                    </div>

                    {/* Title + Description */}
                    <div className="space-y-1.5 min-w-0">
                      <h3 className="text-lg font-bold leading-tight truncate" title={product.name}>
                        {product.name}
                      </h3>
                      <p className="text-sm text-muted-foreground line-clamp-2 min-h-[40px] leading-relaxed">
                        {product.description || 'No description provided.'}
                      </p>
                    </div>
                  </div>

                  {/* Stats Row */}
                  <div className="mx-5 flex items-center justify-between text-sm py-2.5 border-y border-border/40">
                    <div className="flex items-center gap-2 min-w-0">
                      <Package className="w-4 h-4 text-muted-foreground shrink-0" />
                      <span className="font-medium truncate">{getModuleCount(product.id)} Modules</span>
                    </div>
                    <code className="text-[10px] text-muted-foreground bg-muted px-2 py-0.5 rounded uppercase shrink-0 ml-2 max-w-[100px] truncate">
                      {product.sku || 'No SKU'}
                    </code>
                  </div>

                  {/* Pricing Row */}
                  <div className="px-5 py-3">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="space-y-0.5">
                        <div className="text-[10px] uppercase text-muted-foreground font-semibold tracking-wide">Monthly</div>
                        <div className="text-sm font-bold text-primary truncate">{formatCurrency(product.price_monthly)}</div>
                      </div>
                      <div className="space-y-0.5">
                        <div className="text-[10px] uppercase text-muted-foreground font-semibold tracking-wide">Yearly</div>
                        <div className="text-sm font-bold text-primary truncate">{formatCurrency(product.price_yearly)}</div>
                      </div>
                    </div>
                  </div>

                  {/* Action Row */}
                  <div className="px-5 pb-4 pt-1 flex items-center gap-2">
                    <Button 
                      variant="secondary" 
                      size="sm"
                      className="flex-1 gap-1.5 h-9"
                      onClick={() => openModuleManagement(product)}
                    >
                      <Settings className="w-3.5 h-3.5" />
                      <span className="truncate">Manage Stack</span>
                      <ArrowUpRight className="w-3 h-3 opacity-50 shrink-0" />
                    </Button>
                    <Button variant="ghost" size="icon" className="h-9 w-9 shrink-0" onClick={() => startEdit(product)} title="Edit Suite">
                      <Edit className="w-4 h-4" />
                    </Button>
                    <Button 
                      variant="ghost" 
                      size="icon" 
                      className={cn("h-9 w-9 shrink-0", product.is_active ? "text-emerald-500 hover:text-emerald-600 focus:text-emerald-500" : "text-muted-foreground")}
                      onClick={() => handleToggleStatus(product)}
                      title={product.is_active ? "Deactivate Suite" : "Activate Suite"}
                    >
                      <Power className="w-4 h-4" />
                    </Button>
                    <Button variant="ghost" size="icon" className="h-9 w-9 shrink-0 hover:text-destructive" onClick={() => handleDelete(product.id)} title="Delete Suite">
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                </Card>
              ))}
            </div>
          ) : (
            /* Traditional List View */
            <Card className="border-border/40">
              <Table>
                <TableHeader className="bg-muted/30">
                  <TableRow>
                    <TableHead className="w-[30%]">Suite Name</TableHead>
                    <TableHead>SKU</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Stack Status</TableHead>
                    <TableHead>Pricing</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredProducts.map(product => (
                    <TableRow key={product.id} className="group">
                      <TableCell>
                        <div className="flex items-center gap-3">
                          <div className="p-2 rounded-lg bg-muted group-hover:bg-primary/10 transition-colors">
                            {iconComponents[product.icon || 'Building'] || iconComponents.Building}
                          </div>
                          <div>
                            <div className="font-semibold">{product.name}</div>
                            <div className="text-xs text-muted-foreground truncate max-w-[200px]">{product.description}</div>
                          </div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <code className="text-[10px] bg-muted px-1.5 py-0.5 rounded">{product.sku || '-'}</code>
                      </TableCell>
                      <TableCell>
                        <Badge variant={product.is_active ? "secondary" : "secondary"} className={cn(
                          "text-[10px] shrink-0",
                          product.is_active 
                            ? "bg-emerald-500/10 text-emerald-600 border-emerald-500/20 dark:text-emerald-400" 
                            : "bg-muted text-muted-foreground"
                        )}>
                          {product.is_active ? 'Active' : 'Draft'}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <Badge variant="secondary" className="font-normal text-[10px]">
                          {getModuleCount(product.id)} Modules Attached
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <div className="text-sm font-bold">{formatCurrency(product.price_monthly)}<span className="text-[10px] text-muted-foreground font-normal"> /mo</span></div>
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button variant="ghost" size="icon" onClick={() => startEdit(product)} title="Edit Suite" className="h-8 w-8 hover:bg-primary/10">
                            <Edit className="w-4 h-4" />
                          </Button>
                          <Button 
                            variant="ghost" 
                            size="icon" 
                            className={cn("h-8 w-8", product.is_active ? "text-emerald-500 hover:text-emerald-600 focus:text-emerald-500 hover:bg-emerald-500/10" : "text-muted-foreground")}
                            onClick={() => handleToggleStatus(product)}
                            title={product.is_active ? "Deactivate Suite" : "Activate Suite"}
                          >
                            <Power className="w-4 h-4" />
                          </Button>
                          <Button variant="ghost" size="icon" onClick={() => openModuleManagement(product)} title="Manage Stack" className="h-8 w-8 hover:bg-primary/10">
                            <Settings className="w-4 h-4 text-primary" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Card>
          )}
        </div>
      )}



      {/* AI Modals remain in Dialog for focused attention */}
      <Dialog open={pricingDialogOpen} onOpenChange={setPricingDialogOpen}>
        <DialogContent className="max-w-4xl max-h-[85vh] overflow-hidden flex flex-col">
          <DialogHeader className="p-6 pb-0">
            <DialogTitle>AI Dynamic Pricing Engine</DialogTitle>
            <DialogDescription>Analyzing market fit and feature value distribution.</DialogDescription>
          </DialogHeader>
          <div className="flex-1 overflow-y-auto p-6">
            <DynamicPricingEngine 
              productFeatures={productFeatures}
              onPricingUpdate={(pricing) => {
                setFormData({
                  ...formData,
                  price_monthly: pricing.monthly_price,
                  price_yearly: pricing.yearly_price
                });
                setPricingDialogOpen(false);
              }}
            />
          </div>
        </DialogContent>
      </Dialog>
      
      {activeTab === 'ai' && (
        <AIRecommendationEngine 
          onRecommendationSelect={(recommendation) => {
            setActiveTab('products');
            setIsCreating(true);
            setFormData({
              name: recommendation.product_name,
              sku: `AI-${recommendation.product_id.slice(0, 6)}`,
              description: recommendation.reasoning,
              icon: 'ShieldCheck',
              is_active: true,
              is_core: false,
              sort_order: 0,
              price_monthly: recommendation.pricing_suggestion.monthly,
              price_yearly: recommendation.pricing_suggestion.yearly,
            });
          }}
        />
      )}
      
      {activeTab === 'bundles' && (
        <ProductBundlesPanel />
      )}
    </div>
  );
}
