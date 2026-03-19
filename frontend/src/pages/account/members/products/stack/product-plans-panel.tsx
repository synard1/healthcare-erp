import React, { useState, useEffect, useCallback } from 'react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Separator } from '@/components/ui/separator';
import { Switch } from '@/components/ui/switch';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/components/ui/sheet';
import {
  Plus,
  Edit,
  Trash2,
  Loader2,
  Crown,
  Star,
  Sparkles,
  Users,
  HardDrive,
  Check,
  X,
  Layers3,
  Zap,
  Shield,
  Rocket,
  Gem,
  Package,
  ChevronRight,
  Settings,
} from 'lucide-react';
import { productPlansApi, productsApi, ProductPlanResponse, ProductPlanCreate, ProductPlanUpdate, ModuleResponse } from '@/api/users';
import { cn } from '@/lib/utils';
import { toast } from 'sonner';
import FeatureTierPanel from './feature-tier-panel';

// =================== TIER GRADIENT CONFIG ===================
const TIER_CONFIGS: Record<number, { gradient: string; icon: React.ReactNode; border: string; badge: string; glow: string }> = {
  1: {
    gradient: 'from-slate-500/10 to-slate-600/5',
    icon: <Package className="w-5 h-5" />,
    border: 'border-slate-300 dark:border-slate-700',
    badge: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
    glow: '',
  },
  2: {
    gradient: 'from-blue-500/10 to-blue-600/5',
    icon: <Shield className="w-5 h-5 text-blue-500" />,
    border: 'border-blue-300 dark:border-blue-800',
    badge: 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300',
    glow: '',
  },
  3: {
    gradient: 'from-violet-500/10 to-violet-600/5',
    icon: <Zap className="w-5 h-5 text-violet-500" />,
    border: 'border-violet-300 dark:border-violet-800',
    badge: 'bg-violet-100 text-violet-700 dark:bg-violet-900/40 dark:text-violet-300',
    glow: 'ring-2 ring-violet-500/20',
  },
  4: {
    gradient: 'from-amber-500/10 to-amber-600/5',
    icon: <Crown className="w-5 h-5 text-amber-500" />,
    border: 'border-amber-300 dark:border-amber-800',
    badge: 'bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300',
    glow: '',
  },
  5: {
    gradient: 'from-rose-500/10 via-purple-500/8 to-indigo-500/10',
    icon: <Gem className="w-5 h-5 text-rose-500" />,
    border: 'border-rose-300 dark:border-rose-800',
    badge: 'bg-gradient-to-r from-rose-100 to-purple-100 text-rose-700 dark:from-rose-900/40 dark:to-purple-900/40 dark:text-rose-300',
    glow: 'ring-2 ring-rose-500/20',
  },
};

const getTierConfig = (tier: number) => TIER_CONFIGS[Math.min(tier, 5)] || TIER_CONFIGS[1];

// =================== FORMAT HELPERS ===================
const formatPrice = (value: number | null, currency: string = 'USD') => {
  if (!value || value === 0) return 'Free';
  return new Intl.NumberFormat('en-US', { style: 'currency', currency, maximumFractionDigits: 0 }).format(value);
};

const formatLimit = (value: number) => {
  if (value === -1) return '∞';
  return value.toLocaleString();
};

// =================== PLAN CARD COMPONENT ===================
const PlanCard: React.FC<{
  plan: ProductPlanResponse;
  productModules: ModuleResponse[];
  onEdit: (plan: ProductPlanResponse) => void;
  onDelete: (planId: string) => void;
  onToggleModule: (planId: string, moduleId: string) => void;
  onConfigureTiers: (plan: ProductPlanResponse) => void;
}> = ({ plan, productModules, onEdit, onDelete, onToggleModule, onConfigureTiers }) => {
  const tier = getTierConfig(plan.tier_level);
  const [expanded, setExpanded] = useState(false);
  const includedModuleIds = new Set(plan.plan_modules.map(pm => pm.module_id));

  return (
    <div className={cn(
      'relative flex flex-col rounded-2xl border-2 bg-gradient-to-b transition-all duration-300 hover:shadow-lg',
      tier.gradient,
      tier.border,
      plan.is_recommended && tier.glow,
      plan.is_recommended && 'scale-[1.02]',
    )}>
      {/* Recommended Badge */}
      {plan.is_recommended && (
        <div className="absolute -top-3.5 left-1/2 -translate-x-1/2 z-10">
          <Badge className="bg-gradient-to-r from-violet-600 to-purple-600 text-white shadow-lg shadow-violet-500/25 px-4 py-1 text-xs font-bold">
            <Star className="w-3 h-3 mr-1 fill-current" />
            RECOMMENDED
          </Badge>
        </div>
      )}

      {/* Header */}
      <div className="p-5 pb-3 space-y-3">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className={cn('w-10 h-10 rounded-xl flex items-center justify-center', tier.badge)}>
              {tier.icon}
            </div>
            <div>
              <h3 className="font-bold text-lg leading-tight">{plan.name}</h3>
              <code className="text-[10px] text-muted-foreground">{plan.sku}</code>
            </div>
          </div>
          <div className="flex gap-1">
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => onEdit(plan)}>
                  <Edit className="w-3.5 h-3.5" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>Edit plan</TooltipContent>
            </Tooltip>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="ghost" size="icon" className="h-7 w-7 hover:text-destructive" onClick={() => onDelete(plan.id)}>
                  <Trash2 className="w-3.5 h-3.5" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>Delete plan</TooltipContent>
            </Tooltip>
          </div>
        </div>

        {/* Pricing */}
        <div className="space-y-1">
          <div className="flex items-baseline gap-1">
            <span className="text-3xl font-black tracking-tight">
              {formatPrice(plan.price_monthly, plan.currency)}
            </span>
            {plan.price_monthly ? <span className="text-sm text-muted-foreground">/mo</span> : null}
          </div>
          {plan.price_yearly ? (
            <div className="text-xs text-muted-foreground">
              or {formatPrice(plan.price_yearly, plan.currency)}/year
              <Badge variant="outline" className="ml-2 text-[9px] text-emerald-600 border-emerald-500/30">
                Save {Math.round(((plan.price_monthly! * 12 - plan.price_yearly) / (plan.price_monthly! * 12)) * 100)}%
              </Badge>
            </div>
          ) : null}
        </div>

        {plan.description && (
          <p className="text-xs text-muted-foreground leading-relaxed">{plan.description}</p>
        )}
      </div>

      <Separator />

      {/* Limits */}
      <div className="px-5 py-3 flex items-center gap-6 text-sm">
        <div className="flex items-center gap-2">
          <Users className="w-4 h-4 text-muted-foreground" />
          <span className="font-semibold">{formatLimit(plan.max_users)}</span>
          <span className="text-xs text-muted-foreground">users</span>
        </div>
        <div className="flex items-center gap-2">
          <HardDrive className="w-4 h-4 text-muted-foreground" />
          <span className="font-semibold">{plan.max_storage_gb === -1 ? '∞' : `${plan.max_storage_gb} GB`}</span>
        </div>
      </div>

      <Separator />

      {/* Modules Included */}
      <div className="p-5 pt-3 space-y-2 flex-1">
        <div className="flex items-center justify-between">
          <button
            className="flex items-center gap-2 text-sm font-semibold hover:text-primary transition-colors"
            onClick={() => setExpanded(!expanded)}
          >
            <ChevronRight className={cn('w-4 h-4 transition-transform', expanded && 'rotate-90')} />
            <Layers3 className="w-4 h-4" />
            <span>Modules ({includedModuleIds.size}/{productModules.length})</span>
          </button>
          
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="icon" className="h-6 w-6 text-muted-foreground hover:text-primary" onClick={() => onConfigureTiers(plan)}>
                <Settings className="w-3.5 h-3.5" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Configure Feature Tiers</TooltipContent>
          </Tooltip>
        </div>

        {expanded && (
          <div className="space-y-1 pt-1 animate-in slide-in-from-top-2 duration-200">
            {productModules.map(mod => {
              const isIncluded = includedModuleIds.has(mod.id);
              return (
                <button
                  key={mod.id}
                  className={cn(
                    'flex items-center gap-2.5 w-full text-left px-3 py-2 rounded-lg text-xs transition-all',
                    isIncluded
                      ? 'bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-400'
                      : 'bg-muted/30 text-muted-foreground hover:bg-muted/60',
                  )}
                  onClick={() => onToggleModule(plan.id, mod.id)}
                >
                  {isIncluded ? (
                    <Check className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                  ) : (
                    <X className="w-3.5 h-3.5 text-muted-foreground/50 shrink-0" />
                  )}
                  <span className="truncate font-medium">{mod.label}</span>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Highlights */}
      {plan.highlights && plan.highlights.length > 0 && (
        <>
          <Separator />
          <div className="px-5 py-3 space-y-1.5">
            {plan.highlights.map((h, i) => (
              <div key={i} className="flex items-start gap-2 text-xs">
                <Sparkles className="w-3 h-3 text-amber-500 shrink-0 mt-0.5" />
                <span className="text-muted-foreground">{h}</span>
              </div>
            ))}
          </div>
        </>
      )}

      {/* Status Footer */}
      <div className="px-5 pb-4 pt-1">
        <Badge variant="outline" className={cn('text-[10px]', plan.is_active ? 'text-emerald-600 border-emerald-500/30' : 'text-muted-foreground')}>
          {plan.is_active ? 'Active' : 'Draft'}
        </Badge>
      </div>
    </div>
  );
};

// =================== MAIN PLAN PANEL ===================
export function ProductPlansPanel({ productId }: { productId: string }) {
  const [plans, setPlans] = useState<ProductPlanResponse[]>([]);
  const [productModules, setProductModules] = useState<ModuleResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingPlan, setEditingPlan] = useState<ProductPlanResponse | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);
  const [configureTierPlan, setConfigureTierPlan] = useState<ProductPlanResponse | null>(null);

  const [formData, setFormData] = useState<ProductPlanCreate>({
    product_id: productId,
    name: '',
    sku: '',
    description: '',
    tier_level: 1,
    price_monthly: 0,
    price_yearly: 0,
    currency: 'IDR',
    max_users: 5,
    max_storage_gb: 50,
    is_active: true,
    is_recommended: false,
    highlights: [],
    module_ids: [],
  });
  const [highlightsText, setHighlightsText] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [plansData, modulesData] = await Promise.all([
        productPlansApi.list(productId),
        productsApi.getModules(productId),
      ]);
      setPlans(plansData);
      setProductModules(modulesData);
    } catch (error) {
      console.error('Failed to load plans:', error);
      toast.error('Failed to load product plans');
    } finally {
      setLoading(false);
    }
  }, [productId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openCreate = () => {
    setEditingPlan(null);
    const nextTier = plans.length > 0 ? Math.max(...plans.map(p => p.tier_level)) + 1 : 1;
    setFormData({
      product_id: productId,
      name: '',
      sku: '',
      description: '',
      tier_level: nextTier,
      price_monthly: 0,
      price_yearly: 0,
      currency: 'IDR',
      max_users: 5,
      max_storage_gb: 50,
      is_active: true,
      is_recommended: false,
      highlights: [],
      module_ids: [],
    });
    setHighlightsText('');
    setIsFormOpen(true);
  };

  const openEdit = (plan: ProductPlanResponse) => {
    setEditingPlan(plan);
    setFormData({
      product_id: productId,
      name: plan.name,
      sku: plan.sku || '',
      description: plan.description || '',
      tier_level: plan.tier_level,
      price_monthly: plan.price_monthly || 0,
      price_yearly: plan.price_yearly || 0,
      currency: (plan as any).currency || 'IDR',
      max_users: plan.max_users,
      max_storage_gb: plan.max_storage_gb,
      is_active: plan.is_active,
      is_recommended: plan.is_recommended,
      highlights: plan.highlights || [],
      module_ids: plan.plan_modules.map(pm => pm.module_id),
    });
    setHighlightsText((plan.highlights || []).join('\n'));
    setIsFormOpen(true);
  };

  const handleSubmit = async () => {
    if (!formData.name) {
      toast.error('Plan name is required');
      return;
    }

    setIsSubmitting(true);
    try {
      const submitData = {
        ...formData,
        highlights: highlightsText.split('\n').filter(h => h.trim().length > 0),
      };

      if (editingPlan) {
        const updateData: ProductPlanUpdate = { ...submitData };
        delete (updateData as any).product_id;
        await productPlansApi.update(productId, editingPlan.id, updateData);
        toast.success('Plan updated successfully');
      } else {
        await productPlansApi.create(productId, submitData);
        toast.success('Plan created successfully');
      }
      setIsFormOpen(false);
      await loadData();
    } catch (error) {
      console.error('Failed to save plan:', error);
      toast.error('Failed to save plan');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (planId: string) => {
    try {
      await productPlansApi.delete(productId, planId);
      toast.success('Plan deleted');
      setDeleteConfirm(null);
      await loadData();
    } catch (error) {
      console.error('Failed to delete plan:', error);
      toast.error('Failed to delete plan');
    }
  };

  const handleToggleModule = async (planId: string, moduleId: string) => {
    try {
      const result = await productPlansApi.toggleModule(productId, planId, moduleId);
      toast.success(result.included ? 'Module added to plan' : 'Module removed from plan');
      await loadData();
    } catch (error) {
      console.error('Failed to toggle module:', error);
      toast.error('Failed to toggle module');
    }
  };

  const toggleFormModule = (modId: string) => {
    setFormData(prev => ({
      ...prev,
      module_ids: prev.module_ids?.includes(modId)
        ? prev.module_ids.filter(id => id !== modId)
        : [...(prev.module_ids || []), modId],
    }));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-primary/50" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Plans Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-gradient-to-br from-violet-500/10 to-violet-600/5 border border-violet-500/20">
            <Rocket className="w-5 h-5 text-violet-500" />
          </div>
          <div>
            <h2 className="text-lg font-bold">Pricing Plans</h2>
            <p className="text-xs text-muted-foreground">
              {plans.length} tier{plans.length !== 1 ? 's' : ''} configured · Define feature access and pricing per tier
            </p>
          </div>
        </div>
        <Button onClick={openCreate} className="gap-2 shadow-lg shadow-primary/20">
          <Plus className="w-4 h-4" />
          Add Plan
        </Button>
      </div>

      {/* Plans Grid */}
      {plans.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 text-center border-2 border-dashed border-border/50 rounded-2xl">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-violet-500/10 to-violet-600/5 flex items-center justify-center mb-4">
            <Crown className="w-8 h-8 text-violet-400" />
          </div>
          <h3 className="text-lg font-semibold mb-1">No Plans Yet</h3>
          <p className="text-sm text-muted-foreground max-w-md mb-4">
            Create tiered pricing plans to offer different feature sets and pricing options for this product.
          </p>
          <Button onClick={openCreate} variant="outline" className="gap-2">
            <Plus className="w-4 h-4" />
            Create First Plan
          </Button>
        </div>
      ) : (
        <div className={cn(
          'grid gap-6',
          plans.length === 1 ? 'grid-cols-1 max-w-md' :
          plans.length === 2 ? 'grid-cols-2' :
          plans.length === 3 ? 'grid-cols-3' :
          plans.length === 4 ? 'grid-cols-4' :
          'grid-cols-3 xl:grid-cols-5'
        )}>
          {plans.map(plan => (
            <PlanCard
              key={plan.id}
              plan={plan}
              productModules={productModules}
              onEdit={openEdit}
              onDelete={(id) => setDeleteConfirm(id)}
              onToggleModule={handleToggleModule}
              onConfigureTiers={(p) => setConfigureTierPlan(p)}
            />
          ))}
        </div>
      )}

      {/* Plan Form Sheet */}
      <Sheet open={isFormOpen} onOpenChange={setIsFormOpen}>
        <SheetContent className="sm:max-w-[520px] overflow-y-auto">
          <SheetHeader className="mb-6">
            <SheetTitle className="text-xl">{editingPlan ? 'Edit Plan' : 'Create New Plan'}</SheetTitle>
            <SheetDescription>
              {editingPlan ? 'Update the plan configuration and module access.' : 'Configure a new pricing tier for this product.'}
            </SheetDescription>
          </SheetHeader>

          <div className="space-y-6">
            {/* Basic Info */}
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Plan Name *</Label>
                  <Input
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    placeholder="Professional"
                  />
                </div>
                <div className="space-y-2">
                  <Label>SKU</Label>
                  <Input
                    value={formData.sku || ''}
                    onChange={(e) => setFormData({ ...formData, sku: e.target.value })}
                    placeholder="RIS-PRO"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label>Description</Label>
                <Textarea
                  value={formData.description || ''}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  placeholder="Best for mid-sized radiology departments..."
                  className="min-h-[70px]"
                />
              </div>
            </div>

            <Separator />

            {/* Pricing */}
            <div className="space-y-4">
              <h4 className="text-sm font-semibold flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-amber-500" />
                Pricing
              </h4>
              <div className="grid grid-cols-3 gap-4">
                <div className="space-y-2">
                  <Label>Monthly</Label>
                  <Input
                    type="number"
                    min="0"
                    step="1000"
                    value={formData.price_monthly || 0}
                    onChange={(e) => setFormData({ ...formData, price_monthly: parseFloat(e.target.value) || 0 })}
                  />
                </div>
                <div className="space-y-2">
                  <Label>Yearly</Label>
                  <Input
                    type="number"
                    min="0"
                    step="10000"
                    value={formData.price_yearly || 0}
                    onChange={(e) => setFormData({ ...formData, price_yearly: parseFloat(e.target.value) || 0 })}
                  />
                </div>
                <div className="space-y-2">
                  <Label>Currency</Label>
                  <Select value={formData.currency} onValueChange={(value) => setFormData({ ...formData, currency: value })}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select currency" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="IDR">IDR (Rp)</SelectItem>
                      <SelectItem value="USD">USD ($)</SelectItem>
                      <SelectItem value="EUR">EUR (€)</SelectItem>
                      <SelectItem value="SGD">SGD (S$)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </div>

            <Separator />

            {/* Limits */}
            <div className="space-y-4">
              <h4 className="text-sm font-semibold flex items-center gap-2">
                <Shield className="w-4 h-4 text-blue-500" />
                Limits (-1 = Unlimited)
              </h4>
              <div className="grid grid-cols-3 gap-4">
                <div className="space-y-2">
                  <Label>Tier Level</Label>
                  <Input
                    type="number"
                    min={1}
                    max={10}
                    value={formData.tier_level}
                    onChange={(e) => setFormData({ ...formData, tier_level: parseInt(e.target.value) || 1 })}
                  />
                </div>
                <div className="space-y-2">
                  <Label>Max Users</Label>
                  <Input
                    type="number"
                    value={formData.max_users}
                    onChange={(e) => setFormData({ ...formData, max_users: parseInt(e.target.value) || -1 })}
                  />
                </div>
                <div className="space-y-2">
                  <Label>Storage (GB)</Label>
                  <Input
                    type="number"
                    value={formData.max_storage_gb}
                    onChange={(e) => setFormData({ ...formData, max_storage_gb: parseInt(e.target.value) || -1 })}
                  />
                </div>
              </div>
            </div>

            <Separator />

            {/* Toggles */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <Label>Active</Label>
                <Switch
                  checked={formData.is_active}
                  onCheckedChange={(v) => setFormData({ ...formData, is_active: v })}
                />
              </div>
              <div className="flex items-center justify-between">
                <Label className="flex items-center gap-2">
                  <Star className="w-4 h-4 text-violet-500" />
                  Recommended Plan
                </Label>
                <Switch
                  checked={formData.is_recommended}
                  onCheckedChange={(v) => setFormData({ ...formData, is_recommended: v })}
                />
              </div>
            </div>

            <Separator />

            {/* Highlights */}
            <div className="space-y-2">
              <Label>Highlights (one per line)</Label>
              <Textarea
                value={highlightsText}
                onChange={(e) => setHighlightsText(e.target.value)}
                placeholder={"Up to 30 concurrent users\nPriority support\nAdvanced analytics"}
                className="min-h-[80px] text-xs"
              />
            </div>

            <Separator />

            {/* Module Selection */}
            <div className="space-y-3">
              <h4 className="text-sm font-semibold flex items-center gap-2">
                <Layers3 className="w-4 h-4 text-emerald-500" />
                Included Modules ({formData.module_ids?.length || 0}/{productModules.length})
              </h4>
              <div className="space-y-1.5 max-h-[200px] overflow-y-auto pr-1">
                {productModules.map(mod => {
                  const included = formData.module_ids?.includes(mod.id);
                  return (
                    <button
                      key={mod.id}
                      className={cn(
                        'flex items-center gap-2.5 w-full text-left px-3 py-2 rounded-lg text-xs transition-all',
                        included
                          ? 'bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-800'
                          : 'bg-muted/20 text-muted-foreground hover:bg-muted/50 border border-transparent',
                      )}
                      onClick={() => toggleFormModule(mod.id)}
                    >
                      {included ? (
                        <Check className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                      ) : (
                        <div className="w-3.5 h-3.5 rounded border border-muted-foreground/30 shrink-0" />
                      )}
                      <span className="truncate font-medium">{mod.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Submit */}
            <div className="flex flex-col gap-3 pt-4 border-t">
              <Button className="w-full h-11" onClick={handleSubmit} disabled={isSubmitting}>
                {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
                {editingPlan ? 'Save Changes' : 'Create Plan'}
              </Button>
              <Button variant="ghost" onClick={() => setIsFormOpen(false)}>Cancel</Button>
            </div>
          </div>
        </SheetContent>
      </Sheet>

      {/* Delete Confirmation */}
      <Dialog open={!!deleteConfirm} onOpenChange={(open) => !open && setDeleteConfirm(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Plan</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this plan? This action cannot be undone. All module associations for this plan will be removed.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteConfirm(null)}>Cancel</Button>
            <Button variant="destructive" onClick={() => deleteConfirm && handleDelete(deleteConfirm)}>
              Delete Plan
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Feature Tiers Configuration Dialog */}
      <Dialog open={!!configureTierPlan} onOpenChange={(open) => !open && setConfigureTierPlan(null)}>
        <DialogContent className="max-w-4xl max-h-[85vh] overflow-hidden flex flex-col bg-gray-900 border-gray-800 text-gray-100">
          <DialogHeader className="p-6 pb-2 border-b border-gray-800">
            <DialogTitle className="text-xl">Configure Feature Tiers</DialogTitle>
            <DialogDescription className="text-gray-400">
              Set the maximum allowed feature tier for each module in the <strong className="text-white">{configureTierPlan?.name}</strong> plan.
            </DialogDescription>
          </DialogHeader>
          <div className="flex-1 overflow-y-auto p-6 bg-black/20">
            {configureTierPlan && (
              <FeatureTierPanel
                productId={productId}
                planId={configureTierPlan.id}
                planName={configureTierPlan.name}
                planTier={configureTierPlan.tier_level}
                planModules={configureTierPlan.plan_modules}
                modules={productModules}
                onTierUpdated={() => loadData()}
              />
            )}
          </div>
          <div className="p-4 border-t border-gray-800 bg-gray-900 flex justify-end">
            <Button variant="ghost" className="text-gray-300 hover:text-white" onClick={() => setConfigureTierPlan(null)}>
              Done
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
