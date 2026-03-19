import React, { useState, useEffect, useCallback } from 'react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Separator } from '@/components/ui/separator';
import { Switch } from '@/components/ui/switch';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Gift,
  Loader2,
  Clock,
  Check,
  X,
  Sparkles,
  Layers3,
  Zap,
  Tag,
  CalendarClock,
  Trash2,
  Power,
  PowerOff,
  Plus,
  AlertCircle,
  ShieldCheck,
  Crown,
  Timer,
  ArrowRight,
} from 'lucide-react';
import {
  subscriptionOverridesApi,
  productsApi,
  SubscriptionOverrideResponse,
  BatchGrantRequest,
  EffectiveModulesResponse,
  ModuleResponse,
} from '@/api/users';
import { cn } from '@/lib/utils';
import { toast } from 'sonner';

// =================== OVERRIDE TYPE BADGES ===================
const OVERRIDE_TYPE_CONFIG: Record<string, { label: string; icon: React.ReactNode; color: string; bg: string }> = {
  promo: {
    label: 'Promo',
    icon: <Gift className="w-3 h-3" />,
    color: 'text-emerald-600 dark:text-emerald-400',
    bg: 'bg-emerald-50 border-emerald-200 dark:bg-emerald-900/20 dark:border-emerald-800',
  },
  trial_upgrade: {
    label: 'Trial Upgrade',
    icon: <Zap className="w-3 h-3" />,
    color: 'text-blue-600 dark:text-blue-400',
    bg: 'bg-blue-50 border-blue-200 dark:bg-blue-900/20 dark:border-blue-800',
  },
  courtesy: {
    label: 'Courtesy',
    icon: <Sparkles className="w-3 h-3" />,
    color: 'text-violet-600 dark:text-violet-400',
    bg: 'bg-violet-50 border-violet-200 dark:bg-violet-900/20 dark:border-violet-800',
  },
  custom_deal: {
    label: 'Custom Deal',
    icon: <Crown className="w-3 h-3" />,
    color: 'text-amber-600 dark:text-amber-400',
    bg: 'bg-amber-50 border-amber-200 dark:bg-amber-900/20 dark:border-amber-800',
  },
};

// =================== TIME HELPERS ===================
const getTimeRemaining = (validUntil: string | null): { text: string; urgent: boolean; expired: boolean } => {
  if (!validUntil) return { text: 'Permanent', urgent: false, expired: false };
  const now = new Date();
  const end = new Date(validUntil);
  const diffMs = end.getTime() - now.getTime();

  if (diffMs <= 0) return { text: 'Expired', urgent: true, expired: true };

  const days = Math.floor(diffMs / (1000 * 60 * 60 * 24));
  const hours = Math.floor((diffMs % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));

  if (days > 30) return { text: `${days} days left`, urgent: false, expired: false };
  if (days > 7) return { text: `${days} days left`, urgent: false, expired: false };
  if (days > 0) return { text: `${days}d ${hours}h left`, urgent: true, expired: false };
  return { text: `${hours}h left`, urgent: true, expired: false };
};

const formatDate = (d: string) => new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });

// =================== OVERRIDE ROW ===================
const OverrideRow: React.FC<{
  override: SubscriptionOverrideResponse;
  onDeactivate: (id: string) => void;
  onDelete: (id: string) => void;
}> = ({ override, onDeactivate, onDelete }) => {
  const config = OVERRIDE_TYPE_CONFIG[override.override_type] || OVERRIDE_TYPE_CONFIG.promo;
  const timeInfo = getTimeRemaining(override.valid_until);

  return (
    <div className={cn(
      'flex items-center gap-3 px-4 py-3 rounded-xl border transition-all group',
      override.is_active && !timeInfo.expired
        ? config.bg
        : 'bg-muted/20 border-border/50 opacity-60',
    )}>
      {/* Module Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-sm truncate">
            {override.module?.label || override.module_id}
          </span>
          <Badge variant="outline" className={cn('text-[10px] gap-1 shrink-0', config.color)}>
            {config.icon}
            {config.label}
          </Badge>
        </div>
        <div className="flex items-center gap-3 mt-1 text-[11px] text-muted-foreground">
          {override.promo_code && (
            <span className="flex items-center gap-1">
              <Tag className="w-3 h-3" />
              {override.promo_code}
            </span>
          )}
          {override.reason && (
            <span className="truncate max-w-[200px]">{override.reason}</span>
          )}
        </div>
      </div>

      {/* Time Remaining */}
      <div className={cn(
        'flex items-center gap-1.5 text-xs font-medium shrink-0',
        timeInfo.expired ? 'text-destructive' :
        timeInfo.urgent ? 'text-amber-500' :
        'text-muted-foreground'
      )}>
        {timeInfo.expired ? <AlertCircle className="w-3.5 h-3.5" /> :
         override.valid_until ? <Timer className="w-3.5 h-3.5" /> :
         <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />}
        {timeInfo.text}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity shrink-0">
        {override.is_active && !timeInfo.expired && (
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => onDeactivate(override.id)}>
                <PowerOff className="w-3.5 h-3.5 text-amber-500" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Deactivate</TooltipContent>
          </Tooltip>
        )}
        <Tooltip>
          <TooltipTrigger asChild>
            <Button variant="ghost" size="icon" className="h-7 w-7 hover:text-destructive" onClick={() => onDelete(override.id)}>
              <Trash2 className="w-3.5 h-3.5" />
            </Button>
          </TooltipTrigger>
          <TooltipContent>Remove</TooltipContent>
        </Tooltip>
      </div>
    </div>
  );
};

// =================== EFFECTIVE MODULES VISUAL ===================
const EffectiveModulesBreakdown: React.FC<{ data: EffectiveModulesResponse | null }> = ({ data }) => {
  if (!data) return null;

  const total = data.total_module_count;
  const planCount = data.plan_modules.length;
  const overrideCount = data.override_modules.length;
  const addonCount = data.addon_modules.length;

  const planPct = total > 0 ? (planCount / total) * 100 : 0;
  const overridePct = total > 0 ? (overrideCount / total) * 100 : 0;
  const addonPct = total > 0 ? (addonCount / total) * 100 : 0;

  return (
    <div className="space-y-4">
      {/* Plan Summary */}
      {data.plan && (
        <div className="flex items-center gap-3 p-3 rounded-xl bg-gradient-to-r from-slate-100/80 to-transparent dark:from-slate-800/40 border border-border/50">
          <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center shrink-0">
            <Crown className="w-5 h-5 text-primary" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-sm font-bold">{data.plan.name} Plan</div>
            <div className="text-[11px] text-muted-foreground">Tier {data.plan.tier_level} · {data.plan.sku}</div>
          </div>
          <div className="text-right">
            <div className="text-2xl font-black">{total}</div>
            <div className="text-[10px] text-muted-foreground uppercase tracking-wider">modules</div>
          </div>
        </div>
      )}

      {/* Stacked Progress Bar */}
      <div className="space-y-2">
        <div className="flex h-3 rounded-full overflow-hidden bg-muted/30">
          {planPct > 0 && (
            <div className="bg-primary/70 transition-all" style={{ width: `${planPct}%` }} />
          )}
          {overridePct > 0 && (
            <div className="bg-emerald-500/70 transition-all" style={{ width: `${overridePct}%` }} />
          )}
          {addonPct > 0 && (
            <div className="bg-amber-500/70 transition-all" style={{ width: `${addonPct}%` }} />
          )}
        </div>

        <div className="flex items-center gap-4 text-[11px]">
          <div className="flex items-center gap-1.5">
            <div className="w-2.5 h-2.5 rounded-sm bg-primary/70" />
            <span className="text-muted-foreground">Plan ({planCount})</span>
          </div>
          {overrideCount > 0 && (
            <div className="flex items-center gap-1.5">
              <div className="w-2.5 h-2.5 rounded-sm bg-emerald-500/70" />
              <span className="text-muted-foreground">Promo ({overrideCount})</span>
            </div>
          )}
          {addonCount > 0 && (
            <div className="flex items-center gap-1.5">
              <div className="w-2.5 h-2.5 rounded-sm bg-amber-500/70" />
              <span className="text-muted-foreground">Addon ({addonCount})</span>
            </div>
          )}
        </div>
      </div>

      {/* Module List */}
      <div className="space-y-1">
        {data.plan_modules.map(m => (
          <div key={m.id} className="flex items-center gap-2 text-xs px-2 py-1.5 rounded-lg">
            <Check className="w-3 h-3 text-primary shrink-0" />
            <span className="truncate">{m.label}</span>
            <Badge variant="outline" className="text-[9px] ml-auto shrink-0 text-muted-foreground">plan</Badge>
          </div>
        ))}
        {data.override_modules.map((om, i) => (
          <div key={om.module?.id || i} className="flex items-center gap-2 text-xs px-2 py-1.5 rounded-lg bg-emerald-50/50 dark:bg-emerald-900/10">
            <Gift className="w-3 h-3 text-emerald-500 shrink-0" />
            <span className="truncate">{om.module?.label || 'Module'}</span>
            <Badge variant="outline" className="text-[9px] ml-auto shrink-0 text-emerald-600 border-emerald-300">
              {om.override_type}
            </Badge>
          </div>
        ))}
        {data.addon_modules.map(m => (
          <div key={m.id} className="flex items-center gap-2 text-xs px-2 py-1.5 rounded-lg bg-amber-50/50 dark:bg-amber-900/10">
            <Plus className="w-3 h-3 text-amber-500 shrink-0" />
            <span className="truncate">{m.label}</span>
            <Badge variant="outline" className="text-[9px] ml-auto shrink-0 text-amber-600 border-amber-300">addon</Badge>
          </div>
        ))}
      </div>
    </div>
  );
};

// =================== MAIN COMPONENT ===================
export function SubscriptionOverridesPanel({ subscriptionId, productId }: { subscriptionId: string; productId: string }) {
  const [overrides, setOverrides] = useState<SubscriptionOverrideResponse[]>([]);
  const [effectiveModules, setEffectiveModules] = useState<EffectiveModulesResponse | null>(null);
  const [productModules, setProductModules] = useState<ModuleResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAll, setShowAll] = useState(false);
  const [isGrantOpen, setIsGrantOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  // Batch grant form
  const [grantForm, setGrantForm] = useState<BatchGrantRequest>({
    module_ids: [],
    override_type: 'promo',
    promo_code: '',
    reason: '',
    valid_until: '',
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [overridesData, effectiveData, modulesData] = await Promise.all([
        subscriptionOverridesApi.list(subscriptionId, !showAll),
        subscriptionOverridesApi.getEffectiveModules(subscriptionId),
        productsApi.getModules(productId),
      ]);
      setOverrides(overridesData);
      setEffectiveModules(effectiveData);
      setProductModules(modulesData);
    } catch (error) {
      console.error('Failed to load override data:', error);
      toast.error('Failed to load subscription data');
    } finally {
      setLoading(false);
    }
  }, [subscriptionId, productId, showAll]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleDeactivate = async (overrideId: string) => {
    try {
      await subscriptionOverridesApi.update(subscriptionId, overrideId, { is_active: false });
      toast.success('Override deactivated');
      await loadData();
    } catch (error) {
      toast.error('Failed to deactivate override');
    }
  };

  const handleDelete = async (overrideId: string) => {
    try {
      await subscriptionOverridesApi.delete(subscriptionId, overrideId);
      toast.success('Override removed');
      setDeleteConfirm(null);
      await loadData();
    } catch (error) {
      toast.error('Failed to remove override');
    }
  };

  const handleBatchGrant = async () => {
    if (grantForm.module_ids.length === 0) {
      toast.error('Please select at least one module');
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await subscriptionOverridesApi.batchGrant(subscriptionId, grantForm);
      toast.success(`Granted ${result.granted} module(s) successfully`);
      setIsGrantOpen(false);
      setGrantForm({ module_ids: [], override_type: 'promo', promo_code: '', reason: '', valid_until: '' });
      await loadData();
    } catch (error) {
      console.error('Failed to grant modules:', error);
      toast.error('Failed to grant modules');
    } finally {
      setIsSubmitting(false);
    }
  };

  const toggleGrantModule = (modId: string) => {
    setGrantForm(prev => ({
      ...prev,
      module_ids: prev.module_ids.includes(modId)
        ? prev.module_ids.filter(id => id !== modId)
        : [...prev.module_ids, modId],
    }));
  };

  // Modules not yet in plan or overrides (available for grant)
  const planModuleIds = new Set(effectiveModules?.plan_modules.map(m => m.id) || []);
  const overrideModuleIds = new Set(overrides.filter(o => o.is_active).map(o => o.module_id));
  const grantableModules = productModules.filter(m => !planModuleIds.has(m.id) && !overrideModuleIds.has(m.id));

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-primary/50" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Two-Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">

        {/* LEFT: Effective Modules (2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-primary/10 to-primary/5 border border-primary/20">
              <Layers3 className="w-5 h-5 text-primary" />
            </div>
            <div>
              <h3 className="text-sm font-bold">Effective Modules</h3>
              <p className="text-[11px] text-muted-foreground">What this subscription actually gets</p>
            </div>
          </div>

          <div className="rounded-xl border bg-card/50 p-4">
            <EffectiveModulesBreakdown data={effectiveModules} />
          </div>
        </div>

        {/* RIGHT: Overrides Management (3 cols) */}
        <div className="lg:col-span-3 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-gradient-to-br from-emerald-500/10 to-emerald-600/5 border border-emerald-500/20">
                <Gift className="w-5 h-5 text-emerald-500" />
              </div>
              <div>
                <h3 className="text-sm font-bold">Module Overrides</h3>
                <p className="text-[11px] text-muted-foreground">
                  {overrides.filter(o => o.is_active).length} active grant{overrides.filter(o => o.is_active).length !== 1 ? 's' : ''}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <label className="flex items-center gap-2 text-xs text-muted-foreground cursor-pointer">
                <Switch checked={showAll} onCheckedChange={setShowAll} className="scale-75" />
                Show expired
              </label>
              <Button onClick={() => setIsGrantOpen(true)} size="sm" className="gap-1.5 shadow-lg shadow-emerald-500/20 bg-emerald-600 hover:bg-emerald-700">
                <Gift className="w-3.5 h-3.5" />
                Grant Promo
              </Button>
            </div>
          </div>

          {/* Override List */}
          <div className="space-y-2">
            {overrides.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12 text-center border-2 border-dashed border-border/50 rounded-xl">
                <div className="w-12 h-12 rounded-xl bg-emerald-500/10 flex items-center justify-center mb-3">
                  <Gift className="w-6 h-6 text-emerald-400" />
                </div>
                <h4 className="text-sm font-semibold mb-1">No Active Grants</h4>
                <p className="text-xs text-muted-foreground max-w-sm mb-3">
                  This subscription is using only its base plan modules. Use "Grant Promo" to add extra modules.
                </p>
                <Button onClick={() => setIsGrantOpen(true)} variant="outline" size="sm" className="gap-1.5">
                  <Gift className="w-3.5 h-3.5" />
                  Grant First Promo
                </Button>
              </div>
            ) : (
              overrides.map(override => (
                <OverrideRow
                  key={override.id}
                  override={override}
                  onDeactivate={handleDeactivate}
                  onDelete={(id) => setDeleteConfirm(id)}
                />
              ))
            )}
          </div>
        </div>
      </div>

      {/* =================== GRANT PROMO SHEET =================== */}
      <Sheet open={isGrantOpen} onOpenChange={setIsGrantOpen}>
        <SheetContent className="sm:max-w-[520px] overflow-y-auto">
          <SheetHeader className="mb-6">
            <SheetTitle className="text-xl flex items-center gap-2">
              <Gift className="w-5 h-5 text-emerald-500" />
              Grant Module Override
            </SheetTitle>
            <SheetDescription>
              Add extra modules beyond the base plan. These can be promos, trial upgrades, or custom deals.
            </SheetDescription>
          </SheetHeader>

          <div className="space-y-6">
            {/* Override Type */}
            <div className="space-y-2">
              <Label>Override Type</Label>
              <Select value={grantForm.override_type} onValueChange={(v) => setGrantForm({ ...grantForm, override_type: v })}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="promo">🎁 Promo — Promotional campaign</SelectItem>
                  <SelectItem value="trial_upgrade">⚡ Trial Upgrade — Try before upsell</SelectItem>
                  <SelectItem value="courtesy">✨ Courtesy — Customer goodwill</SelectItem>
                  <SelectItem value="custom_deal">👑 Custom Deal — Sales negotiation</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Promo Code */}
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Promo Code</Label>
                <Input
                  value={grantForm.promo_code || ''}
                  onChange={(e) => setGrantForm({ ...grantForm, promo_code: e.target.value.toUpperCase() })}
                  placeholder="LAUNCH2026"
                  className="font-mono"
                />
              </div>
              <div className="space-y-2">
                <Label>Valid Until</Label>
                <Input
                  type="datetime-local"
                  value={grantForm.valid_until || ''}
                  onChange={(e) => setGrantForm({ ...grantForm, valid_until: e.target.value })}
                />
                <p className="text-[10px] text-muted-foreground">Leave empty = permanent</p>
              </div>
            </div>

            {/* Reason */}
            <div className="space-y-2">
              <Label>Reason</Label>
              <Textarea
                value={grantForm.reason || ''}
                onChange={(e) => setGrantForm({ ...grantForm, reason: e.target.value })}
                placeholder="Launch promo 2026 — free Professional features until June"
                className="min-h-[60px] text-xs"
              />
            </div>

            <Separator />

            {/* Module Selection */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <Label className="flex items-center gap-2">
                  <Layers3 className="w-4 h-4 text-emerald-500" />
                  Select Modules ({grantForm.module_ids.length})
                </Label>
                {grantableModules.length > 0 && (
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-xs h-7"
                    onClick={() => setGrantForm({ ...grantForm, module_ids: grantableModules.map(m => m.id) })}
                  >
                    Select All
                  </Button>
                )}
              </div>

              {grantableModules.length === 0 ? (
                <p className="text-xs text-muted-foreground py-4 text-center">
                  All product modules are already included in the plan or existing overrides.
                </p>
              ) : (
                <div className="space-y-1.5 max-h-[250px] overflow-y-auto pr-1">
                  {grantableModules.map(mod => {
                    const selected = grantForm.module_ids.includes(mod.id);
                    return (
                      <button
                        key={mod.id}
                        className={cn(
                          'flex items-center gap-2.5 w-full text-left px-3 py-2.5 rounded-lg text-xs transition-all',
                          selected
                            ? 'bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-800 shadow-sm'
                            : 'bg-muted/20 text-muted-foreground hover:bg-muted/50 border border-transparent',
                        )}
                        onClick={() => toggleGrantModule(mod.id)}
                      >
                        {selected ? (
                          <Check className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                        ) : (
                          <div className="w-3.5 h-3.5 rounded border border-muted-foreground/30 shrink-0" />
                        )}
                        <span className="truncate font-medium">{mod.label}</span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Summary Preview */}
            {grantForm.module_ids.length > 0 && (
              <>
                <Separator />
                <div className="rounded-xl bg-emerald-50/50 dark:bg-emerald-900/10 border border-emerald-200/50 dark:border-emerald-800/50 p-4 space-y-2">
                  <h4 className="text-xs font-bold text-emerald-700 dark:text-emerald-400 flex items-center gap-2">
                    <Gift className="w-4 h-4" />
                    Grant Summary
                  </h4>
                  <div className="text-xs space-y-1 text-emerald-600/80 dark:text-emerald-400/80">
                    <div className="flex justify-between">
                      <span>Modules to grant:</span>
                      <span className="font-bold">{grantForm.module_ids.length}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Type:</span>
                      <span className="font-medium capitalize">{grantForm.override_type.replace('_', ' ')}</span>
                    </div>
                    {grantForm.promo_code && (
                      <div className="flex justify-between">
                        <span>Promo code:</span>
                        <span className="font-mono font-bold">{grantForm.promo_code}</span>
                      </div>
                    )}
                    <div className="flex justify-between">
                      <span>Expires:</span>
                      <span className="font-medium">{grantForm.valid_until ? formatDate(grantForm.valid_until) : 'Never (permanent)'}</span>
                    </div>
                  </div>
                </div>
              </>
            )}

            {/* Submit */}
            <div className="flex flex-col gap-3 pt-4 border-t">
              <Button
                className="w-full h-11 bg-emerald-600 hover:bg-emerald-700 gap-2"
                onClick={handleBatchGrant}
                disabled={isSubmitting || grantForm.module_ids.length === 0}
              >
                {isSubmitting && <Loader2 className="w-4 h-4 animate-spin" />}
                <Gift className="w-4 h-4" />
                Grant {grantForm.module_ids.length} Module{grantForm.module_ids.length !== 1 ? 's' : ''}
              </Button>
              <Button variant="ghost" onClick={() => setIsGrantOpen(false)}>Cancel</Button>
            </div>
          </div>
        </SheetContent>
      </Sheet>

      {/* Delete Confirmation */}
      <Dialog open={!!deleteConfirm} onOpenChange={(open) => !open && setDeleteConfirm(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Remove Override</DialogTitle>
            <DialogDescription>
              Are you sure you want to permanently remove this module override? The subscription will lose access to this module immediately.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteConfirm(null)}>Cancel</Button>
            <Button variant="destructive" onClick={() => deleteConfirm && handleDelete(deleteConfirm)}>
              Remove Override
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
