import { useNavigate, useParams } from 'react-router';
import { useState, useEffect } from 'react';
import { 
  ArrowLeft, 
  Settings, 
  CreditCard, 
  Package, 
  ShieldCheck, 
  Zap, 
  Plus, 
  Trash2,
  CheckCircle2,
  AlertCircle,
  TrendingUp,
  Clock,
  History
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from '@/components/ui/card';
import { Container } from '@/components/common/container';
import { 
  Tabs, 
  TabsContent, 
  TabsList, 
  TabsTrigger 
} from '@/components/ui/tabs';
import { 
  Table, 
  TableBody, 
  TableCell, 
  TableHead, 
  TableHeader, 
  TableRow 
} from '@/components/ui/table';
import { 
  Dialog, 
  DialogContent, 
  DialogDescription, 
  DialogFooter, 
  DialogHeader, 
  DialogTitle
} from '@/components/ui/dialog';
import { 
  Select, 
  SelectContent, 
  SelectItem, 
  SelectTrigger, 
  SelectValue 
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import { 
  subscriptionsApi, 
  productsApi, 
  addonsApi, 
  HospitalSubscriptionResponse, 
  ProductResponse, 
  HospitalAddonResponse,
  ModuleResponse
} from '@/api/users';
import { toast } from 'sonner';

export function HospitalSubscriptionPage() {
  const { hospitalId } = useParams<{ hospitalId: string }>();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('current');
  const [isLoading, setIsLoading] = useState(true);
  
  // Data State
  const [subscription, setSubscription] = useState<HospitalSubscriptionResponse | null>(null);
  const [addons, setAddons] = useState<HospitalAddonResponse[]>([]);
  const [availableProducts, setAvailableProducts] = useState<ProductResponse[]>([]);
  const [availableAddons, setAvailableAddons] = useState<ModuleResponse[]>([]);
  
  // UI State
  const [isUpgradeModalOpen, setIsUpgradeModalOpen] = useState(false);
  const [isAddonModalOpen, setIsAddonModalOpen] = useState(false);
  const [selectedProductId, setSelectedProductId] = useState<string>('');
  
  useEffect(() => {
    if (hospitalId) {
      fetchData();
    }
  }, [hospitalId]);

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const [subs, currentAddons, allProducts, allModules] = await Promise.all([
        subscriptionsApi.list(hospitalId),
        addonsApi.list(hospitalId!),
        productsApi.list(),
        // Get all modules that are marked as addons
        apiFetch<ModuleResponse[]>('/modules?is_addon=true')
      ]);
      
      setSubscription(subs[0] || null);
      setAddons(currentAddons);
      setAvailableProducts(allProducts);
      setAvailableAddons(allModules);
      
      if (subs[0]) {
        setSelectedProductId(subs[0].product_id);
      }
    } catch (error) {
      console.error('Error fetching subscription data:', error);
      toast.error('Failed to load subscription details');
    } finally {
      setIsLoading(false);
    }
  };

  const handleUpgradeSubscription = async () => {
    if (!hospitalId || !selectedProductId) return;
    
    try {
      const selectedProduct = availableProducts.find(p => p.id === selectedProductId);
      if (!selectedProduct) return;

      if (subscription) {
        await subscriptionsApi.update(subscription.id, {
          // We might need a proper upgrade service in the future
          // For now, toggle status or update product if allowed
        });
      } else {
        await subscriptionsApi.create({
          hospital_id: hospitalId,
          product_id: selectedProductId,
          status: 'active'
        });
      }
      
      toast.success('Subscription updated successfully');
      setIsUpgradeModalOpen(false);
      fetchData();
    } catch (error) {
      toast.error('Failed to update subscription');
    }
  };

  const handleAddAddon = async (moduleId: string) => {
    if (!hospitalId) return;
    
    try {
      await addonsApi.create({
        hospital_id: hospitalId,
        module_id: moduleId
      });
      toast.success('Add-on activated');
      fetchData();
    } catch (error) {
      toast.error('Failed to activate add-on');
    }
  };

  const handleRemoveAddon = async (moduleId: string) => {
    if (!hospitalId) return;
    
    try {
      await addonsApi.delete(hospitalId, moduleId);
      toast.success('Add-on removed');
      fetchData();
    } catch (error) {
      toast.error('Failed to remove add-on');
    }
  };

  const formatCurrency = (amount: number = 0) => {
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: 'IDR',
      minimumFractionDigits: 0
    }).format(amount);
  };

  // Helper function for local fetching until types are fully stable
  async function apiFetch<T>(url: string, options?: RequestInit): Promise<T> {
    const response = await fetch(url, options);
    if (!response.ok) throw new Error('API Error');
    return response.json();
  }

  return (
    <Container className="py-6">
      <div className="flex flex-col gap-6">
        {/* Navigation & Header */}
        <div className="flex items-center gap-4">
          <Button 
            variant="ghost" 
            size="icon"
            onClick={() => navigate('/tenants')}
            className="rounded-full"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Subscription Management</h1>
            <p className="text-muted-foreground">
              Manage plans, add-ons, and billing for hospital instance.
            </p>
          </div>
        </div>

        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="bg-card border w-full justify-start p-1 h-12">
            <TabsTrigger value="current" className="px-6 gap-2">
              <ShieldCheck className="w-4 h-4" />
              Current Plan
            </TabsTrigger>
            <TabsTrigger value="addons" className="px-6 gap-2">
              <Plus className="w-4 h-4" />
              Add-ons Marketplace
            </TabsTrigger>
            <TabsTrigger value="history" className="px-6 gap-2">
              <History className="w-4 h-4" />
              Billing History
            </TabsTrigger>
          </TabsList>

          {/* Current Plan Tab */}
          <TabsContent value="current" className="space-y-6 pt-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Main Subscription Card */}
              <Card className="md:col-span-2 overflow-hidden border-2 border-primary/20">
                <div className="h-2 bg-primary"></div>
                <CardHeader className="pb-4">
                  <div className="flex items-center justify-between">
                    <Badge className="bg-emerald-500/10 text-emerald-600 hover:bg-emerald-500/10 border-emerald-500/20">
                      Active Subscription
                    </Badge>
                    <div className="flex items-center text-sm text-muted-foreground gap-1.5">
                      <Clock className="w-4 h-4" />
                      Renews on Oct 12, 2024
                    </div>
                  </div>
                  <CardTitle className="text-3xl mt-2 flex items-center gap-3">
                    {subscription?.product?.name || 'No Active Plan'}
                    <Zap className="w-6 h-6 text-orange-500 fill-orange-500" />
                  </CardTitle>
                  <CardDescription className="text-base">
                    {subscription?.product?.description || 'Assign a base product to get started.'}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 rounded-xl bg-muted/40 border">
                      <div className="text-xs uppercase tracking-wider text-muted-foreground font-semibold">Monthly Rate</div>
                      <div className="text-2xl font-bold mt-1">
                        {formatCurrency(subscription?.product?.price_monthly ?? 0)}
                      </div>
                    </div>
                    <div className="p-4 rounded-xl bg-muted/40 border">
                      <div className="text-xs uppercase tracking-wider text-muted-foreground font-semibold">Hospital ID</div>
                      <div className="text-sm font-mono mt-1 truncate">{hospitalId}</div>
                    </div>
                  </div>

                  <div className="space-y-3">
                    <h4 className="font-semibold flex items-center gap-2">
                      <Package className="w-4 h-4" />
                      Included Modules
                    </h4>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {subscription?.product?.modules?.map((m: any) => (
                        <div key={m.id} className="flex items-center gap-2 text-sm p-3 rounded-lg border bg-card">
                          <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                          {m.label}
                        </div>
                      ))}
                      {(!subscription?.product?.modules || subscription.product.modules.length === 0) && (
                        <div className="text-sm text-muted-foreground italic">No modules included in this base plan.</div>
                      )}
                    </div>
                  </div>
                </CardContent>
                <CardFooter className="bg-muted/30 border-t p-6 flex justify-between items-center">
                  <div className="text-sm">
                    <span className="font-semibold">Total Monthly Cost: </span>
                    <span className="text-primary font-bold">
                      {formatCurrency(subscription?.product?.price_monthly ? subscription.product.price_monthly + addons.reduce((acc: number, curr: any) => acc + (curr.price_monthly || 0), 0) : 0)}
                    </span>
                  </div>
                  <Button onClick={() => setIsUpgradeModalOpen(true)} className="gap-2">
                    <TrendingUp className="w-4 h-4" />
                    Change Plan
                  </Button>
                </CardFooter>
              </Card>

              {/* Summary Side Card */}
              <div className="space-y-6">
                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">Stats</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-muted-foreground">Add-ons Active</span>
                      <Badge variant="outline" className="font-bold">{addons.length}</Badge>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-muted-foreground">Base Modules</span>
                      <Badge variant="outline" className="font-bold">{subscription?.product?.modules?.length || 0}</Badge>
                    </div>
                    <div className="pt-4 border-t">
                      <div className="text-xs text-muted-foreground mb-1 italic">Last payment: Sep 12, 2024</div>
                      <Button variant="outline" className="w-full text-xs h-8">View Detailed Logs</Button>
                    </div>
                  </CardContent>
                </Card>

                <div className="p-4 rounded-xl bg-primary/5 border border-primary/10 space-y-3">
                  <div className="flex items-center gap-2 text-primary">
                    <Zap className="w-5 h-5 fill-primary" />
                    <span className="font-bold italic">Power User Tip</span>
                  </div>
                  <p className="text-xs leading-relaxed text-muted-foreground">
                    Customizing add-ons specifically for this hospital allows you to tailor the system to their specific workflow without creating a new global product.
                  </p>
                </div>
              </div>
            </div>

            {/* Active Add-ons Table */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-xl font-bold">Active Add-on Modules</h3>
                <Button variant="outline" size="sm" onClick={() => setActiveTab('addons')} className="gap-2">
                  <Plus className="w-4 h-4" />
                  Browse Add-ons
                </Button>
              </div>
              <Card>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Module Name</TableHead>
                      <TableHead>Category</TableHead>
                      <TableHead>Rate</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {addons.length > 0 ? addons.map((addon: any) => (
                      <TableRow key={addon.id}>
                        <TableCell>
                          <div className="font-medium">{addon.module?.label || addon.module_id}</div>
                          <div className="text-xs text-muted-foreground">{addon.module?.name}</div>
                        </TableCell>
                        <TableCell>
                          <Badge variant="secondary" className="capitalize">
                            {addon.module?.category || 'General'}
                          </Badge>
                        </TableCell>
                        <TableCell className="font-mono text-xs">
                          {formatCurrency(addon.price_monthly)}/mo
                        </TableCell>
                        <TableCell>
                          <Badge className="bg-emerald-500/10 text-emerald-600 border-none">Active</Badge>
                        </TableCell>
                        <TableCell className="text-right">
                          <Button 
                            variant="ghost" 
                            size="icon" 
                            className="text-destructive hover:text-destructive hover:bg-destructive/10"
                            onClick={() => handleRemoveAddon(addon.module_id)}
                          >
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </TableCell>
                      </TableRow>
                    )) : (
                      <TableRow>
                        <TableCell colSpan={5} className="h-32 text-center text-muted-foreground italic">
                          No active add-on modules found.
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </Card>
            </div>
          </TabsContent>

          {/* Add-ons Marketplace Tab */}
          <TabsContent value="addons" className="pt-4 space-y-6">
            <div className="flex flex-col gap-2">
              <h2 className="text-2xl font-bold">Add-on Modules Marketplace</h2>
              <p className="text-muted-foreground">Available standalone modules that can be added to the base subscription.</p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
              {availableAddons.filter((m: any) => !addons.some((a: any) => a.module_id === m.id)).map((module: any) => (
                <Card key={module.id} className="group hover:shadow-lg transition-all duration-200">
                  <CardHeader>
                    <div className="flex justify-between items-start mb-2">
                      <div className="p-2 rounded-lg bg-primary/10 text-primary">
                        <Settings className="w-6 h-6" />
                      </div>
                      <Badge variant="outline">{module.category || 'General'}</Badge>
                    </div>
                    <CardTitle>{module.label}</CardTitle>
                    <CardDescription className="line-clamp-2 mt-1 h-10">
                      {module.description || 'No description available for this module.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      <div className="flex items-baseline gap-1">
                        <span className="text-2xl font-bold text-primary">{formatCurrency(module.addon_price_monthly ?? 0)}</span>
                        <span className="text-xs text-muted-foreground">/ month</span>
                      </div>
                      <ul className="space-y-2">
                        <li className="flex items-center gap-2 text-xs">
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />
                          Full access for all hospital staff
                        </li>
                        <li className="flex items-center gap-2 text-xs">
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />
                          Regular updates included
                        </li>
                      </ul>
                    </div>
                  </CardContent>
                  <CardFooter className="pt-0">
                    <Button className="w-full" onClick={() => handleAddAddon(module.id)}>
                      Activate Add-on
                    </Button>
                  </CardFooter>
                </Card>
              ))}
              {availableAddons.length === 0 && (
                <div className="col-span-full h-40 flex items-center justify-center border-2 border-dashed rounded-xl text-muted-foreground italic text-sm">
                  No marketplace modules available for this plan configuration.
                </div>
              )}
            </div>
          </TabsContent>

          {/* History Tab */}
          <TabsContent value="history" className="pt-4">
            <Card>
              <CardHeader>
                <CardTitle>Billing & Transaction History</CardTitle>
                <CardDescription>Track all plan changes and periodic billing events.</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {[1, 2, 3].map(i => (
                    <div key={i} className="flex items-center justify-between p-4 rounded-lg border bg-muted/20">
                      <div className="flex items-center gap-4">
                        <div className="p-2 rounded-full bg-emerald-500/10 text-emerald-500">
                          <CreditCard className="w-5 h-5" />
                        </div>
                        <div>
                          <div className="font-bold">Subscription Renewal</div>
                          <div className="text-xs text-muted-foreground">Invoice #HOSP-{1000 + i} • Paid via Credit Card</div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="font-bold text-sm">Mar {12 - i}, 2024</div>
                        <div className="text-xs text-muted-foreground">Success</div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {/* Upgrade Modal */}
        <Dialog open={isUpgradeModalOpen} onOpenChange={setIsUpgradeModalOpen}>
          <DialogContent className="sm:max-w-[500px]">
            <DialogHeader>
              <DialogTitle className="text-2xl font-bold flex items-center gap-2">
                <Zap className="w-5 h-5 text-orange-500 fill-orange-500" />
                Change Subscription Plan
              </DialogTitle>
              <DialogDescription>
                Select a base product to apply to this hospital. This will reset the core modules.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label htmlFor="plan-select">Available Products</Label>
                <Select value={selectedProductId} onValueChange={setSelectedProductId}>
                  <SelectTrigger id="plan-select" className="h-12">
                    <SelectValue placeholder="Select a product suite" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableProducts.map((p: any) => (
                      <SelectItem key={p.id} value={p.id}>
                        <div className="flex items-center gap-2">
                          <span className="font-bold">{p.name}</span>
                          <span className="text-xs text-muted-foreground opacity-70">({formatCurrency(p.price_monthly ?? 0)}/mo)</span>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {selectedProductId && (
                <div className="p-4 rounded-xl bg-orange-50/50 border border-orange-200 dark:bg-orange-950/20 dark:border-orange-900/50 flex flex-col gap-2">
                  <div className="flex items-center gap-2 text-orange-600 dark:text-orange-400 font-bold text-sm">
                    <AlertCircle className="w-4 h-4" />
                    Important Notice
                  </div>
                  <p className="text-xs leading-relaxed text-orange-800/80 dark:text-orange-300/60">
                    Upgrading or changing plans may affect active user permissions and existing data access for specific modules. Verify that the new plan contains all essential services.
                  </p>
                </div>
              )}
            </div>
            <DialogFooter>
              <Button variant="ghost" onClick={() => setIsUpgradeModalOpen(false)}>Cancel</Button>
              <Button onClick={handleUpgradeSubscription} disabled={!selectedProductId}>
                Apply New Plan
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>
    </Container>
  );
}
