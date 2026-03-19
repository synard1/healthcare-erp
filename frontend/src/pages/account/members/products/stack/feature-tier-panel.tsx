import React, { useState, useEffect } from 'react';
import {
  Layers,
  Lock,
  Unlock,
  Sparkles,
  ChevronDown,
  ChevronUp,
  Settings,
  Check,
  X,
  Star,
  Crown,
  Diamond,
  Gem,
  Shield,
} from 'lucide-react';
import {
  subscriptionOverridesApi,
  planModuleTierApi,
  type EffectiveFeaturesResponse,
  type ProductPlanModuleResponse,
  type ModuleResponse,
} from '@/api/users';

// Tier metadata
const TIER_CONFIG: Record<number, { label: string; color: string; icon: React.ReactNode; gradient: string }> = {
  1: { label: 'Basic', color: '#6B7280', icon: <Shield size={14} />, gradient: 'from-gray-500 to-gray-600' },
  2: { label: 'Standard', color: '#3B82F6', icon: <Star size={14} />, gradient: 'from-blue-500 to-blue-600' },
  3: { label: 'Professional', color: '#8B5CF6', icon: <Crown size={14} />, gradient: 'from-purple-500 to-purple-600' },
  4: { label: 'Enterprise', color: '#F59E0B', icon: <Diamond size={14} />, gradient: 'from-amber-500 to-amber-600' },
  5: { label: 'Ultimate', color: '#EC4899', icon: <Gem size={14} />, gradient: 'from-pink-500 to-pink-600' },
};

interface FeatureTierPanelProps {
  productId: string;
  planId: string;
  planName: string;
  planTier: number;
  planModules: ProductPlanModuleResponse[];
  modules: ModuleResponse[];
  subscriptionId?: string;
  onTierUpdated?: () => void;
}

export default function FeatureTierPanel({
  productId,
  planId,
  planName,
  planTier,
  planModules,
  modules,
  subscriptionId,
  onTierUpdated,
}: FeatureTierPanelProps) {
  const [effectiveFeatures, setEffectiveFeatures] = useState<EffectiveFeaturesResponse[]>([]);
  const [expandedModule, setExpandedModule] = useState<string | null>(null);
  const [editingTier, setEditingTier] = useState<string | null>(null);
  const [newTier, setNewTier] = useState<number>(5);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (subscriptionId) {
      loadEffectiveFeatures();
    }
  }, [subscriptionId]);

  const loadEffectiveFeatures = async () => {
    if (!subscriptionId) return;
    try {
      const data = await subscriptionOverridesApi.getEffectiveFeatures(subscriptionId);
      setEffectiveFeatures(Array.isArray(data) ? data : [data]);
    } catch (err) {
      console.error('Failed to load effective features:', err);
    }
  };

  const handleTierUpdate = async (moduleId: string) => {
    setIsSaving(true);
    try {
      await planModuleTierApi.updateTier(productId, planId, moduleId, newTier);
      setEditingTier(null);
      if (subscriptionId) await loadEffectiveFeatures();
      onTierUpdated?.();
    } catch (err) {
      console.error('Failed to update tier:', err);
    } finally {
      setIsSaving(false);
    }
  };

  const getModuleName = (moduleId: string): string => {
    const mod = modules.find((m) => m.id === moduleId);
    return mod?.label || mod?.name || moduleId;
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-white flex items-center gap-2">
            <Layers size={20} className="text-purple-400" />
            Feature Tier Configuration
          </h3>
          <p className="text-sm text-gray-400 mt-1">
            Control feature access levels for each module in plan "{planName}"
          </p>
        </div>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-purple-500/10 border border-purple-500/20">
          {TIER_CONFIG[planTier]?.icon}
          <span className="text-sm font-medium text-purple-300">
            Plan Tier: {TIER_CONFIG[planTier]?.label || `Level ${planTier}`}
          </span>
        </div>
      </div>

      {/* Tier Legend */}
      <div className="grid grid-cols-5 gap-2">
        {Object.entries(TIER_CONFIG).map(([level, config]) => (
          <div
            key={level}
            className={`flex items-center gap-1.5 px-3 py-2 rounded-lg border transition-all ${
              planTier >= parseInt(level)
                ? 'bg-gradient-to-r ' + config.gradient + ' border-transparent text-white'
                : 'bg-gray-800/50 border-gray-700/50 text-gray-500'
            }`}
          >
            {config.icon}
            <span className="text-xs font-medium">{config.label}</span>
          </div>
        ))}
      </div>

      {/* Module List with Tier Controls */}
      <div className="space-y-3">
        {planModules.filter(pm => pm.is_included).map((pm) => {
          const maxTier = pm.max_feature_tier ?? 5;
          const tierConfig = TIER_CONFIG[maxTier] || TIER_CONFIG[5];
          const moduleName = getModuleName(pm.module_id);
          const isExpanded = expandedModule === pm.module_id;
          const isEditing = editingTier === pm.module_id;

          // Find effective features for this module
          const ef = effectiveFeatures.find((f) => f.module_id === pm.module_id);

          return (
            <div
              key={pm.id}
              className="rounded-xl border border-gray-700/50 bg-gray-800/30 overflow-hidden transition-all hover:border-gray-600/50"
            >
              {/* Module Header */}
              <div
                className="flex items-center justify-between px-4 py-3 cursor-pointer"
                onClick={() => setExpandedModule(isExpanded ? null : pm.module_id)}
              >
                <div className="flex items-center gap-3">
                  <div
                    className={`w-8 h-8 rounded-lg bg-gradient-to-br ${tierConfig.gradient} flex items-center justify-center`}
                  >
                    {tierConfig.icon}
                  </div>
                  <div>
                    <p className="font-medium text-white text-sm">{moduleName}</p>
                    <div className="flex items-center gap-2 mt-0.5">
                      <span className="text-xs text-gray-400">Max Tier:</span>
                      <span
                        className="text-xs font-semibold px-1.5 py-0.5 rounded"
                        style={{ color: tierConfig.color, backgroundColor: tierConfig.color + '15' }}
                      >
                        {tierConfig.label}
                      </span>
                      {ef && (
                        <span className="text-xs text-gray-500">
                          • {ef.total_available} features available
                          {ef.total_locked > 0 && `, ${ef.total_locked} locked`}
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  {/* Edit Tier Button */}
                  {!isEditing && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setEditingTier(pm.module_id);
                        setNewTier(maxTier);
                      }}
                      className="p-1.5 rounded-lg bg-gray-700/50 hover:bg-gray-700 text-gray-400 hover:text-white transition-all"
                      title="Edit tier level"
                    >
                      <Settings size={14} />
                    </button>
                  )}

                  {/* Tier Editor */}
                  {isEditing && (
                    <div className="flex items-center gap-1.5" onClick={(e) => e.stopPropagation()}>
                      {[1, 2, 3, 4, 5].map((t) => (
                        <button
                          key={t}
                          onClick={() => setNewTier(t)}
                          className={`w-7 h-7 rounded-md flex items-center justify-center text-xs font-bold transition-all ${
                            newTier === t
                              ? 'bg-gradient-to-br ' + (TIER_CONFIG[t]?.gradient || '') + ' text-white scale-110 ring-2 ring-white/20'
                              : 'bg-gray-700/50 text-gray-400 hover:bg-gray-600/50'
                          }`}
                          title={TIER_CONFIG[t]?.label}
                        >
                          {t}
                        </button>
                      ))}
                      <button
                        onClick={() => handleTierUpdate(pm.module_id)}
                        disabled={isSaving}
                        className="p-1.5 rounded-lg bg-emerald-500/20 text-emerald-400 hover:bg-emerald-500/30 transition-all ml-1"
                      >
                        <Check size={14} />
                      </button>
                      <button
                        onClick={() => setEditingTier(null)}
                        className="p-1.5 rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-all"
                      >
                        <X size={14} />
                      </button>
                    </div>
                  )}

                  {isExpanded ? (
                    <ChevronUp size={16} className="text-gray-400" />
                  ) : (
                    <ChevronDown size={16} className="text-gray-400" />
                  )}
                </div>
              </div>

              {/* Expanded Feature List */}
              {isExpanded && ef && (
                <div className="border-t border-gray-700/30 px-4 py-3 animate-in slide-in-from-top-2 space-y-2">
                  {/* Tier Progress Bar */}
                  <div className="mb-3">
                    <div className="flex items-center justify-between text-xs text-gray-400 mb-1">
                      <span>Feature Access Progress</span>
                      <span>
                        {ef.total_available} / {ef.total_available + ef.total_locked} features
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-gray-700/50 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-emerald-400 transition-all duration-500"
                        style={{
                          width: `${
                            ef.total_available + ef.total_locked > 0
                              ? (ef.total_available / (ef.total_available + ef.total_locked)) * 100
                              : 0
                          }%`,
                        }}
                      />
                    </div>
                  </div>

                  {/* Available Features */}
                  {ef.features.length > 0 && (
                    <div>
                      <p className="text-xs font-semibold text-emerald-400 mb-1.5 flex items-center gap-1">
                        <Unlock size={12} /> Available ({ef.features.length})
                      </p>
                      <div className="grid grid-cols-2 gap-1">
                        {ef.features.map((f: any) => (
                          <div
                            key={f.id}
                            className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-emerald-500/5 border border-emerald-500/10"
                          >
                            <div className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                            <span className="text-xs text-gray-300 truncate">{f.label || f.name}</span>
                            <span
                              className="text-[10px] ml-auto font-mono px-1 rounded"
                              style={{
                                color: TIER_CONFIG[f.tier_level]?.color || '#6B7280',
                                backgroundColor: (TIER_CONFIG[f.tier_level]?.color || '#6B7280') + '15',
                              }}
                            >
                              T{f.tier_level}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Locked Features */}
                  {ef.locked_features.length > 0 && (
                    <div className="mt-2">
                      <p className="text-xs font-semibold text-red-400 mb-1.5 flex items-center gap-1">
                        <Lock size={12} /> Locked ({ef.locked_features.length})
                      </p>
                      <div className="grid grid-cols-2 gap-1">
                        {ef.locked_features.map((f: any) => (
                          <div
                            key={f.id}
                            className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-gray-800/50 border border-gray-700/30 opacity-60"
                          >
                            <Lock size={10} className="text-gray-500 shrink-0" />
                            <span className="text-xs text-gray-500 truncate">{f.label || f.name}</span>
                            <span
                              className="text-[10px] ml-auto font-mono px-1 rounded"
                              style={{
                                color: TIER_CONFIG[f.tier_level]?.color || '#6B7280',
                                backgroundColor: (TIER_CONFIG[f.tier_level]?.color || '#6B7280') + '15',
                              }}
                            >
                              T{f.tier_level}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* No features */}
                  {ef.features.length === 0 && ef.locked_features.length === 0 && (
                    <p className="text-xs text-gray-500 italic py-2 text-center">No features found for this module</p>
                  )}
                </div>
              )}

              {/* Expanded but no subscription — show static tier info */}
              {isExpanded && !ef && !subscriptionId && (
                <div className="border-t border-gray-700/30 px-4 py-3">
                  <div className="flex items-center gap-2 text-xs text-gray-500">
                    <Sparkles size={12} />
                    <span>Select a subscription to view effective features for this module</span>
                  </div>
                  <div className="mt-2 flex items-center gap-1">
                    {[1, 2, 3, 4, 5].map((t) => (
                      <div
                        key={t}
                        className={`flex-1 h-1.5 rounded-full transition-all ${
                          t <= maxTier
                            ? 'bg-gradient-to-r ' + (TIER_CONFIG[t]?.gradient || 'from-gray-500 to-gray-600')
                            : 'bg-gray-700/30'
                        }`}
                      />
                    ))}
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-gray-600 mt-1">
                    <span>Basic</span>
                    <span>Ultimate</span>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Empty state */}
      {planModules.filter(pm => pm.is_included).length === 0 && (
        <div className="text-center py-12 text-gray-500">
          <Layers size={48} className="mx-auto mb-3 opacity-30" />
          <p className="text-sm">No modules included in this plan</p>
          <p className="text-xs mt-1">Add modules to configure their feature tier levels</p>
        </div>
      )}
    </div>
  );
}
