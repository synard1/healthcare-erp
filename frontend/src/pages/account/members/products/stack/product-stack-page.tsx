import React, { useState, useMemo, useCallback, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Switch } from '@/components/ui/switch';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Separator } from '@/components/ui/separator';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';

import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from '@/components/ui/breadcrumb';
import {
  ArrowLeft,
  Search,
  Loader2,
  Package,
  Plus,
  Trash2,
  ChevronRight,
  ChevronDown,
  Activity,
  LayoutDashboard,
  Building,
  Stethoscope,
  Wallet,
  Users,
  BarChart,
  ShieldCheck,
  Pill,
  Calendar,
  ChevronsUpDown,
  ChevronsDownUp,
  Layers3,
  Boxes,
  Sparkles,
  Info,
  RefreshCw,
  Gift,
  Bot,
  Edit
} from 'lucide-react';
import { productsApi, modulesApi, aiApi } from '@/api/users';
import { ProductResponse, ModuleResponse, SubModuleResponse, FeatureResponse, AiModuleSuggestion } from '@/api/users';
import { cn } from '@/lib/utils';
import { 
  Dialog, 
  DialogContent, 
  DialogHeader, 
  DialogTitle, 
  DialogFooter, 
  DialogDescription,
} from '@/components/ui/dialog';
import { 
  Select, 
  SelectContent, 
  SelectItem, 
  SelectTrigger, 
  SelectValue 
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import { subModulesApi, featuresApi } from '@/api/users';
import { ProductPlansPanel } from './product-plans-panel';
import { Crown } from 'lucide-react';

// =================== ICON MAP ===================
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

// =================== TREE NODE TYPES ===================
interface ProductHierarchyNode {
  id: string;
  type: 'product' | 'module' | 'submodule' | 'feature';
  name: string;
  label: string;
  description?: string;
  path?: string;
  isActive: boolean;
  isPremium?: boolean;
  isAddon?: boolean;
  tierLevel?: number;
  children?: ProductHierarchyNode[];
  isAssigned?: boolean;
  canAssign?: boolean;
}

// =================== TREE NODE COMPONENT ===================
const StackTreeNode: React.FC<{
  node: ProductHierarchyNode;
  level: number;
  expandedNodes: Set<string>;
  selectedNodeId: string | null;
  onToggle: (id: string) => void;
  onSelect: (node: ProductHierarchyNode) => void;
  onRemove?: (moduleId: string) => void;
  searchTerm?: string;
}> = ({ node, level, expandedNodes, selectedNodeId, onToggle, onSelect, onRemove, searchTerm }) => {
  const hasChildren = node.children && node.children.length > 0;
  const isExpanded = expandedNodes.has(node.id);
  const isSelected = selectedNodeId === node.id;

  // Highlight matching text
  const highlightText = (text: string) => {
    if (!searchTerm) return text;
    const idx = text.toLowerCase().indexOf(searchTerm.toLowerCase());
    if (idx === -1) return text;
    return (
      <>
        {text.slice(0, idx)}
        <span className="bg-yellow-200 dark:bg-yellow-800 rounded px-0.5">{text.slice(idx, idx + searchTerm.length)}</span>
        {text.slice(idx + searchTerm.length)}
      </>
    );
  };

  const getNodeIcon = () => {
    const iconMap = {
      product: { bg: 'bg-gradient-to-br from-blue-500 to-blue-600', letter: 'P' },
      module: { bg: 'bg-gradient-to-br from-emerald-500 to-emerald-600', letter: 'M' },
      submodule: { bg: 'bg-gradient-to-br from-violet-500 to-violet-600', letter: 'S' },
      feature: { bg: 'bg-gradient-to-br from-amber-500 to-amber-600', letter: 'F' },
    };
    const config = iconMap[node.type] || { bg: 'bg-gray-500', letter: '?' };
    return (
      <div className={cn(
        'w-5 h-5 rounded-md flex items-center justify-center text-white text-[10px] font-bold shadow-sm',
        config.bg
      )}>
        {config.letter}
      </div>
    );
  };

  return (
    <div className="animate-in fade-in-50 duration-200">
      <div
        className={cn(
          'group flex items-center gap-2 py-2 px-3 rounded-lg cursor-pointer transition-all duration-150',
          'hover:bg-accent/60',
          isSelected && 'bg-primary/8 border border-primary/20 shadow-sm',
          !isSelected && 'border border-transparent',
        )}
        onClick={() => {
          if (hasChildren) onToggle(node.id);
          onSelect(node);
        }}
        style={{ paddingLeft: `${12 + level * 20}px` }}
      >
        {/* Expand/Collapse Chevron */}
        <div className="w-5 h-5 flex items-center justify-center shrink-0">
          {hasChildren ? (
            <button
              onClick={(e) => { e.stopPropagation(); onToggle(node.id); }}
              className="hover:bg-muted rounded p-0.5 transition-colors"
            >
              {isExpanded
                ? <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
                : <ChevronRight className="h-3.5 w-3.5 text-muted-foreground" />
              }
            </button>
          ) : (
            <div className="w-3.5" />
          )}
        </div>

        {/* Node Icon */}
        {getNodeIcon()}

        {/* Label + Meta */}
        <div className="flex-1 min-w-0 flex items-center gap-2">
          <span className={cn(
            'text-sm truncate',
            level === 0 ? 'font-semibold' : 'font-medium',
            !node.isActive && 'text-muted-foreground line-through'
          )}>
            {highlightText(node.label)}
          </span>

          {node.isPremium && (
            <Badge variant="secondary" className="bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400 text-[10px] px-1.5 py-0 h-4">
              <Sparkles className="w-2.5 h-2.5 mr-0.5" />
              Premium
            </Badge>
          )}

          {node.type === 'feature' && node.tierLevel && node.tierLevel > 1 && (
            <Badge variant="outline" className={cn(
              "text-[9px] px-1 py-0 h-4 font-bold border-0",
              node.tierLevel === 2 && "bg-blue-100/50 text-blue-600 dark:bg-blue-900/20 dark:text-blue-400",
              node.tierLevel === 3 && "bg-violet-100/50 text-violet-600 dark:bg-violet-900/20 dark:text-violet-400",
              node.tierLevel === 4 && "bg-emerald-100/50 text-emerald-600 dark:bg-emerald-900/20 dark:text-emerald-400",
              node.tierLevel === 5 && "bg-rose-100 text-rose-600 dark:bg-rose-900/30 dark:text-rose-400 animate-pulse-slow"
            )}>
              {node.tierLevel === 2 && 'STD'}
              {node.tierLevel === 3 && 'PRO'}
              {node.tierLevel === 4 && 'ENT'}
              {node.tierLevel === 5 && 'ULT'}
            </Badge>
          )}

          {hasChildren && (
            <Badge variant="outline" className="text-[10px] px-1.5 py-0 h-4 font-mono">
              {node.children!.length}
            </Badge>
          )}
        </div>

        {/* Actions */}
        {node.type === 'module' && onRemove && (
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7 opacity-0 group-hover:opacity-100 transition-opacity hover:bg-destructive/10 hover:text-destructive"
                onClick={(e) => { e.stopPropagation(); onRemove(node.id); }}
              >
                <Trash2 className="h-3.5 w-3.5" />
              </Button>
            </TooltipTrigger>
            <TooltipContent side="left">Remove from stack</TooltipContent>
          </Tooltip>
        )}
      </div>

      {/* Children */}
      {isExpanded && hasChildren && (
        <div className="relative">
          {/* Vertical guide line */}
          <div
            className="absolute top-0 bottom-2 border-l border-border/50"
            style={{ left: `${22 + level * 20}px` }}
          />
          {node.children!.map(child => (
            <StackTreeNode
              key={child.id}
              node={child}
              level={level + 1}
              expandedNodes={expandedNodes}
              selectedNodeId={selectedNodeId}
              onToggle={onToggle}
              onSelect={onSelect}
              onRemove={onRemove}
              searchTerm={searchTerm}
            />
          ))}
        </div>
      )}
    </div>
  );
};

// =================== MAIN PAGE COMPONENT ===================
export function ProductStackPage() {
  const navigate = useNavigate();
  const { productId } = useParams<{ productId: string }>();

  // Data state
  const [product, setProduct] = useState<ProductResponse | null>(null);
  const [hierarchy, setHierarchy] = useState<ProductHierarchyNode | null>(null);
  const [availableModules, setAvailableModules] = useState<ModuleResponse[]>([]);

  const [loading, setLoading] = useState(true);
  const [modulesLoading, setModulesLoading] = useState(false);
  const [aiSuggestionsLoading, setAiSuggestionsLoading] = useState(false);
  const [aiSuggestions, setAiSuggestions] = useState<AiModuleSuggestion[]>([]);
  const [aiAnalysis, setAiAnalysis] = useState('');
  const [isAiSuggestDialogOpen, setIsAiSuggestDialogOpen] = useState(false);

  // UI state
  const [activeTab, setActiveTab] = useState<'modules' | 'plans' | 'subscriptions'>('modules');
  const [librarySearch, setLibrarySearch] = useState('');
  const [stackSearch, setStackSearch] = useState('');
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set());
  const [selectedNode, setSelectedNode] = useState<ProductHierarchyNode | null>(null);
  const [viewMode, setViewMode] = useState<'tree' | 'builder'>('tree');

  // Add/Edit Item State
  const [isAddSubModuleDialogOpen, setIsAddSubModuleDialogOpen] = useState(false);
  const [isAddFeatureDialogOpen, setIsAddFeatureDialogOpen] = useState(false);
  const [isEditModuleDialogOpen, setIsEditModuleDialogOpen] = useState(false);
  const [isEditSubModuleDialogOpen, setIsEditSubModuleDialogOpen] = useState(false);
  const [isEditFeatureDialogOpen, setIsEditFeatureDialogOpen] = useState(false);
  
  const [newItem, setNewItem] = useState({ name: '', label: '', description: '', isPremium: false, isAddon: false, path: '', tierLevel: 1 });
  const [editItem, setEditItem] = useState({ id: '', name: '', label: '', description: '', isPremium: false, isAddon: false, path: '', tierLevel: 1 });
  const [isSubmitting, setIsSubmitting] = useState(false);

  // =================== DATA LOADING ===================
  const loadProductData = useCallback(async () => {
    if (!productId) return;
    setLoading(true);
    try {
      const [productDetails, assigned, allModules] = await Promise.all([
        productsApi.get(productId),
        productsApi.getModules(productId),
        modulesApi.list(),
      ]);

      setProduct(productDetails);

      const assignedIds = new Set(assigned.map(m => m.id));
      setAvailableModules(allModules.filter(m => !assignedIds.has(m.id)));

      // Load hierarchy  
      try {
        const productHierarchy = await productsApi.getHierarchy(productId);
        const treeNode: ProductHierarchyNode = {
          id: productDetails.id,
          type: 'product',
          name: productDetails.name,
          label: productDetails.name,
          description: productDetails.description || '',
          isActive: productDetails.is_active,
          children: productHierarchy.modules?.map((module: ModuleResponse) => ({
            id: module.id,
            type: 'module' as const,
            name: module.name,
            label: module.label,
            description: module.description || '',
            isActive: module.is_active,
            isAssigned: true,
            canAssign: false,
            children: module.sub_modules?.map((subModule: SubModuleResponse) => ({
              id: subModule.id,
              type: 'submodule' as const,
              name: subModule.name,
              label: subModule.label,
              description: subModule.description || '',
              isActive: subModule.is_active,
              isAssigned: true,
              canAssign: true,
              children: subModule.features?.map((feature: FeatureResponse) => ({
                id: feature.id,
                type: 'feature' as const,
                name: feature.name,
                label: feature.label,
                description: feature.description || '',
                isActive: feature.is_active,
                isPremium: feature.is_premium,
                tierLevel: feature.tier_level,
                isAssigned: true,
                canAssign: true,
              })) || []
            })) || []
          })) || []
        };
        setHierarchy(treeNode);

        // Auto-expand first 2 levels
        const initialExpanded = new Set<string>();
        initialExpanded.add(treeNode.id);
        treeNode.children?.forEach(child => initialExpanded.add(child.id));
        setExpandedNodes(initialExpanded);
      } catch {
        console.warn('Hierarchy API failed, using flat modules');
      }
    } catch (error) {
      console.error('Error loading product data:', error);
    } finally {
      setLoading(false);
    }
  }, [productId]);

  useEffect(() => {
    loadProductData();
  }, [loadProductData]);

  // =================== ACTIONS ===================
  const assignModule = async (moduleId: string) => {
    if (!productId) return;
    try {
      setModulesLoading(true);
      await productsApi.assignModule(productId, moduleId);
      await loadProductData();
    } catch (error) {
      console.error('Error assigning module:', error);
    } finally {
      setModulesLoading(false);
    }
  };

  const unassignModule = async (moduleId: string) => {
    if (!productId) return;
    try {
      setModulesLoading(true);
      await productsApi.unassignModule(productId, moduleId);
      await loadProductData();
      toast.success('Module removed from stack');
    } catch (error) {
      console.error('Error unassigning module:', error);
      toast.error('Failed to remove module');
    } finally {
      setModulesLoading(false);
    }
  };

  const createSubModule = async () => {
    if (!selectedNode || selectedNode.type !== 'module') return;
    try {
      setIsSubmitting(true);
      await subModulesApi.create({
        module_id: selectedNode.id,
        name: newItem.name,
        label: newItem.label,
        description: newItem.description,
        is_active: true
      });
      toast.success('Sub-module created successfully');
      setIsAddSubModuleDialogOpen(false);
      setNewItem({ name: '', label: '', description: '', isPremium: false, isAddon: false, path: '', tierLevel: 1 });
      await loadProductData();
    } catch (error) {
      toast.error('Failed to create sub-module');
    } finally {
      setIsSubmitting(false);
    }
  };

  const createFeature = async () => {
    if (!selectedNode || selectedNode.type !== 'submodule') return;
    try {
      setIsSubmitting(true);
      await featuresApi.create({
        sub_module_id: selectedNode.id,
        name: newItem.name,
        label: newItem.label,
        description: newItem.description,
        is_premium: newItem.isPremium,
        tier_level: newItem.tierLevel,
        path: newItem.path || undefined,
        is_active: true
      });
      toast.success('Feature created successfully');
      setIsAddFeatureDialogOpen(false);
      setNewItem({ name: '', label: '', description: '', isPremium: false, isAddon: false, path: '', tierLevel: 1 });
      await loadProductData();
    } catch (error) {
      toast.error('Failed to create feature');
    } finally {
      setIsSubmitting(false);
    }
  };

  const updateModule = async () => {
    if (!editItem.id) return;
    try {
      setIsSubmitting(true);
      await modulesApi.update(editItem.id, {
        name: editItem.name,
        label: editItem.label,
        description: editItem.description,
        is_premium: editItem.isPremium,
        is_addon: editItem.isAddon,
        tier_level: editItem.tierLevel,
      });
      toast.success('Module updated successfully');
      setIsEditModuleDialogOpen(false);
      await loadProductData();
      if (selectedNode?.id === editItem.id) {
        setSelectedNode(prev => prev ? { ...prev, ...editItem } : null);
      }
    } catch (error) {
      toast.error('Failed to update module');
    } finally {
      setIsSubmitting(false);
    }
  };

  const updateSubModule = async () => {
    if (!editItem.id) return;
    try {
      setIsSubmitting(true);
      await subModulesApi.update(editItem.id, {
        name: editItem.name,
        label: editItem.label,
        description: editItem.description,
        path: editItem.path || undefined,
      });
      toast.success('Sub-module updated successfully');
      setIsEditSubModuleDialogOpen(false);
      await loadProductData();
      if (selectedNode?.id === editItem.id) {
        setSelectedNode(prev => prev ? { ...prev, ...editItem } : null);
      }
    } catch (error) {
      toast.error('Failed to update sub-module');
    } finally {
      setIsSubmitting(false);
    }
  };

  const updateFeature = async () => {
    if (!editItem.id) return;
    try {
      setIsSubmitting(true);
      await featuresApi.update(editItem.id, {
        name: editItem.name,
        label: editItem.label,
        description: editItem.description,
        is_premium: editItem.isPremium,
        tier_level: editItem.tierLevel,
        path: editItem.path || undefined,
      });
      toast.success('Feature updated successfully');
      setIsEditFeatureDialogOpen(false);
      await loadProductData();
      if (selectedNode?.id === editItem.id) {
        setSelectedNode(prev => prev ? { ...prev, ...editItem } : null);
      }
    } catch (error) {
      toast.error('Failed to update feature');
    } finally {
      setIsSubmitting(false);
    }
  };

  const deleteEntity = async (id: string, type: 'module' | 'submodule' | 'feature') => {
    if (!confirm(`Are you sure you want to permanently delete this ${type}? This action cannot be undone.`)) return;
    
    try {
      setIsSubmitting(true);
      if (type === 'module') await modulesApi.delete(id);
      else if (type === 'submodule') await subModulesApi.delete(id);
      else if (type === 'feature') await featuresApi.delete(id);
      
      toast.success(`${type.charAt(0).toUpperCase() + type.slice(1)} deleted successfully`);
      setSelectedNode(null);
      await loadProductData();
    } catch (error) {
      toast.error(`Failed to delete ${type}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const suggestModulesFromAI = async () => {
    if (!productId || !product || !hierarchy) return;
    
    setIsAiSuggestDialogOpen(true);
    setAiSuggestionsLoading(true);
    setAiSuggestions([]);
    setAiAnalysis('');
    
    try {
      // Get currently assigned modules, sub-modules, and features from the hierarchy
      const existingModules = hierarchy.children?.map(m => ({
        id: m.id,
        type: 'module',
        name: m.name,
        label: m.label,
        children: m.children?.map(sm => ({
          id: sm.id,
          type: 'submodule',
          name: sm.name,
          label: sm.label,
          children: sm.children?.map(f => ({
            id: f.id,
            type: 'feature',
            name: f.name,
            label: f.label
          })) || []
        })) || []
      })) || [];

      // Pass relevant data to AI
      const response = await aiApi.suggestProductModules({
        product_name: product.name,
        product_description: product.description || '',
        existing_modules: existingModules,
        available_modules: availableModules.map(m => ({
          id: m.id,
          name: m.name,
          label: m.label
        }))
      });

      setAiSuggestions(response.suggestions || []);
      setAiAnalysis(response.overall_analysis || '');
    } catch (error) {
      console.error('Error fetching AI suggestions:', error);
      toast.error('Failed to get AI suggestions.');
    } finally {
      setAiSuggestionsLoading(false);
    }
  };

  const handleApplySuggestion = async (suggestion: AiModuleSuggestion) => {
    try {
      setModulesLoading(true);
      if (suggestion.type === 'module' && suggestion.module_id) {
        await productsApi.assignModule(productId!, suggestion.module_id);
        toast.success(`Module '${suggestion.module_name}' added to stack`);
      } else if (suggestion.type === 'submodule' && suggestion.parent_id) {
        await subModulesApi.create({
          module_id: suggestion.parent_id,
          name: suggestion.suggested_name || suggestion.module_name,
          label: suggestion.suggested_label || suggestion.module_name,
          description: suggestion.suggested_description || suggestion.reasoning,
          is_active: true
        });
        toast.success(`Sub-module '${suggestion.module_name}' created`);
      } else if (suggestion.type === 'feature' && suggestion.parent_id) {
        await featuresApi.create({
          sub_module_id: suggestion.parent_id,
          name: suggestion.suggested_name || suggestion.module_name,
          label: suggestion.suggested_label || suggestion.module_name,
          description: suggestion.suggested_description || suggestion.reasoning,
          is_premium: false,
          is_active: true
        });
        toast.success(`Feature '${suggestion.module_name}' created`);
      }
      await loadProductData();
      setAiSuggestions(prev => prev.filter(s => s !== suggestion));
    } catch (error) {
      console.error('Error applying suggestion:', error);
      toast.error('Failed to apply suggestion');
    } finally {
      setModulesLoading(false);
    }
  };

  // =================== TREE CONTROLS ===================
  const toggleNode = (id: string) => {
    setExpandedNodes(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const expandAll = () => {
    if (!hierarchy) return;
    const allIds = new Set<string>();
    const collect = (node: ProductHierarchyNode) => {
      if (node.children && node.children.length > 0) {
        allIds.add(node.id);
        node.children.forEach(collect);
      }
    };
    collect(hierarchy);
    setExpandedNodes(allIds);
  };

  const collapseAll = () => {
    setExpandedNodes(new Set());
  };

  // =================== COMPUTED ===================
  const filteredLibraryModules = useMemo(() => {
    if (!librarySearch) return availableModules;
    const q = librarySearch.toLowerCase();
    return availableModules.filter(m =>
      m.label.toLowerCase().includes(q) ||
      m.name.toLowerCase().includes(q) ||
      m.description?.toLowerCase().includes(q)
    );
  }, [availableModules, librarySearch]);

  const stats = useMemo(() => {
    if (!hierarchy) return { modules: 0, submodules: 0, features: 0 };
    let modules = 0, submodules = 0, features = 0;
    hierarchy.children?.forEach(mod => {
      modules++;
      mod.children?.forEach(sub => {
        submodules++;
        sub.children?.forEach(() => features++);
      });
    });
    return { modules, submodules, features };
  }, [hierarchy]);

  // =================== LOADING STATE ===================
  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[calc(100vh-120px)]">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-10 w-10 animate-spin text-primary/60" />
          <p className="text-sm text-muted-foreground">Loading stack configuration...</p>
        </div>
      </div>
    );
  }

  if (!product) {
    return (
      <div className="flex items-center justify-center min-h-[calc(100vh-120px)]">
        <div className="text-center space-y-3">
          <Package className="h-12 w-12 mx-auto text-muted-foreground/40" />
          <h2 className="text-lg font-semibold">Product Not Found</h2>
          <p className="text-sm text-muted-foreground">The product you're looking for doesn't exist.</p>
          <Button variant="outline" onClick={() => navigate('/products')}>
            <ArrowLeft className="w-4 h-4 mr-2" /> Back to Products
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-[calc(100vh-65px)] overflow-hidden">
      {/* =================== TOP HEADER BAR =================== */}
      <div className="shrink-0 border-b bg-card/80 backdrop-blur-sm">
        <div className="px-6 py-4">
          {/* Breadcrumb */}
          <Breadcrumb>
            <BreadcrumbList>
              <BreadcrumbItem>
                <BreadcrumbLink
                  className="cursor-pointer text-xs hover:text-primary transition-colors"
                   onClick={() => navigate('/products')}
                >
                  Products
                </BreadcrumbLink>
              </BreadcrumbItem>
              <BreadcrumbSeparator />
              <BreadcrumbItem>
                <BreadcrumbPage className="text-xs font-medium">{product.name}</BreadcrumbPage>
              </BreadcrumbItem>
              <BreadcrumbSeparator />
              <BreadcrumbItem>
                <BreadcrumbPage className="text-xs font-medium text-primary">Stack Management</BreadcrumbPage>
              </BreadcrumbItem>
            </BreadcrumbList>
          </Breadcrumb>

          {/* Title Row */}
          <div className="flex items-center justify-between mt-3">
            <div className="flex items-center gap-4">
               <Button
                 variant="ghost"
                 size="icon"
                 className="h-9 w-9 rounded-lg border border-border/50 hover:border-border"
                 onClick={() => navigate('/products')}
               >
                <ArrowLeft className="h-4 w-4" />
              </Button>
              <div className="flex items-center gap-3">
                <div className="p-2.5 rounded-xl bg-gradient-to-br from-primary/10 to-primary/5 border border-primary/10">
                  {iconComponents[product.icon || 'Building'] || iconComponents.Building}
                </div>
                <div>
                  <h1 className="text-xl font-bold tracking-tight">{product.name} Stack</h1>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Configure the hierarchical module stack for this suite
                  </p>
                </div>
              </div>
            </div>

            {/* Quick Actions */}
            <div className="flex items-center gap-2">
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button 
                    variant="outline" 
                    size="icon" 
                    className="h-9 w-9"
                    onClick={loadProductData}
                    disabled={modulesLoading}
                  >
                    <RefreshCw className={cn("h-4 w-4", modulesLoading && "animate-spin")} />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Refresh data</TooltipContent>
              </Tooltip>
               <Button
                 variant="outline"
                 className="gap-2"
                 onClick={() => navigate('/products')}
               >
                Done
              </Button>
            </div>
          </div>
        </div>

        {/* Stats Bar */}
        <div className="px-6 pb-3">
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2 text-sm">
              <div className="w-2 h-2 rounded-full bg-emerald-500" />
              <span className="text-muted-foreground">Modules:</span>
              <span className="font-semibold">{stats.modules}</span>
            </div>
            <Separator orientation="vertical" className="h-4" />
            <div className="flex items-center gap-2 text-sm">
              <div className="w-2 h-2 rounded-full bg-violet-500" />
              <span className="text-muted-foreground">Sub-modules:</span>
              <span className="font-semibold">{stats.submodules}</span>
            </div>
            <Separator orientation="vertical" className="h-4" />
            <div className="flex items-center gap-2 text-sm">
              <div className="w-2 h-2 rounded-full bg-amber-500" />
              <span className="text-muted-foreground">Features:</span>
              <span className="font-semibold">{stats.features}</span>
            </div>
            <Separator orientation="vertical" className="h-4" />
            <div className="flex items-center gap-2 text-sm">
              <div className="w-2 h-2 rounded-full bg-sky-500" />
              <span className="text-muted-foreground">Available:</span>
              <span className="font-semibold">{availableModules.length}</span>
            </div>
          </div>
        </div>

        {/* Tab Switcher */}
        <div className="px-6 pb-3 flex items-center gap-1 border-t border-border/30 pt-3">
          <button
            className={cn(
              'px-4 py-1.5 rounded-lg text-sm font-medium transition-all',
              activeTab === 'modules'
                ? 'bg-primary text-primary-foreground shadow-sm'
                : 'text-muted-foreground hover:text-foreground hover:bg-muted/50'
            )}
            onClick={() => setActiveTab('modules')}
          >
            <Layers3 className="w-3.5 h-3.5 inline mr-1.5" />
            Module Stack
          </button>
          <button
            className={cn(
              'px-4 py-1.5 rounded-lg text-sm font-medium transition-all',
              activeTab === 'plans'
                ? 'bg-primary text-primary-foreground shadow-sm'
                : 'text-muted-foreground hover:text-foreground hover:bg-muted/50'
            )}
            onClick={() => setActiveTab('plans')}
          >
            <Crown className="w-3.5 h-3.5 inline mr-1.5" />
            Pricing Plans
          </button>
          <button
            className={cn(
              'px-4 py-1.5 rounded-lg text-sm font-medium transition-all',
              activeTab === 'subscriptions'
                ? 'bg-primary text-primary-foreground shadow-sm'
                : 'text-muted-foreground hover:text-foreground hover:bg-muted/50'
            )}
            onClick={() => setActiveTab('subscriptions')}
          >
            <Gift className="w-3.5 h-3.5 inline mr-1.5" />
            Promo & Overrides
          </button>
        </div>
      </div>

      {/* =================== MAIN CONTENT AREA =================== */}
      {activeTab === 'plans' ? (
        <div className="flex-1 overflow-y-auto p-6">
          <ProductPlansPanel productId={productId!} />
        </div>
      ) : activeTab === 'subscriptions' ? (
        <div className="flex-1 overflow-y-auto p-6">
          <div className="max-w-6xl mx-auto space-y-6">
            <div className="mb-6">
              <h2 className="text-xl font-bold flex items-center gap-2">
                <Gift className="w-5 h-5 text-emerald-500" />
                Subscription Overrides & Promo Management
              </h2>
              <p className="text-sm text-muted-foreground mt-1">
                Grant extra modules beyond base plan tiers — promos, trial upgrades, courtesy, or custom deals.
              </p>
            </div>
            <div className="rounded-xl border bg-card/50 p-4">
              <p className="text-sm text-muted-foreground text-center py-8">
                Select a specific hospital subscription to manage module overrides.
                <br />
                <span className="text-xs">This feature requires an active subscription context.</span>
              </p>
            </div>
          </div>
        </div>
      ) : (
      <div className="flex-1 flex overflow-hidden">
        {/* =================== LEFT PANEL: MODULE LIBRARY =================== */}
        <div className="w-[340px] shrink-0 border-r bg-muted/20 flex flex-col overflow-hidden">
          {/* Library Header */}
          <div className="p-4 border-b bg-card/50">
            <div className="flex items-center gap-2 mb-3">
              <div className="p-1.5 rounded-lg bg-primary/10">
                <Package className="w-4 h-4 text-primary" />
              </div>
              <h3 className="font-bold text-sm">Module Library</h3>
              <Badge variant="secondary" className="text-[10px] ml-auto">{availableModules.length}</Badge>
            </div>
            <div className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
              <Input
                placeholder="Search modules..."
                value={librarySearch}
                onChange={(e) => setLibrarySearch(e.target.value)}
                className="pl-8 h-8 text-xs bg-background/80"
              />
            </div>
          </div>

          {/* Module List */}
          <div className="flex-1 overflow-y-auto p-3 space-y-2">
            {filteredLibraryModules.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12 text-center">
                <Boxes className="w-10 h-10 text-muted-foreground/30 mb-3" />
                <p className="text-xs text-muted-foreground font-medium">
                  {librarySearch ? 'No modules match your search' : 'All modules assigned'}
                </p>
                <p className="text-[10px] text-muted-foreground/70 mt-1">
                  {librarySearch ? 'Try a different search term' : 'This suite has all available modules'}
                </p>
              </div>
            ) : (
              filteredLibraryModules.map(module => (
                <div
                  key={module.id}
                  className={cn(
                    'group p-3 rounded-xl border bg-card hover:bg-primary/[0.03] hover:border-primary/25',
                    'transition-all duration-200 hover:shadow-sm',
                    modulesLoading && 'opacity-50 pointer-events-none'
                  )}
                >
                  <div className="flex items-start gap-3">
                    <div className="p-1.5 rounded-lg bg-muted/60 shrink-0 mt-0.5">
                      <Layers3 className="w-3.5 h-3.5 text-muted-foreground" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-semibold truncate">{module.label}</div>
                      <div className="text-[10px] text-muted-foreground mt-0.5 font-mono">{module.name}</div>
                      {module.description && (
                        <p className="text-[11px] text-muted-foreground/80 mt-1.5 line-clamp-2">
                          {module.description}
                        </p>
                      )}
                      {module.sub_modules && module.sub_modules.length > 0 && (
                        <div className="flex items-center gap-1 mt-2">
                          <Badge variant="outline" className="text-[9px] h-4 px-1.5">
                            {module.sub_modules.length} sub-modules
                          </Badge>
                        </div>
                      )}
                    </div>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Button
                          size="icon"
                          variant="outline"
                          className={cn(
                            'h-8 w-8 rounded-lg shrink-0',
                            'opacity-0 group-hover:opacity-100 transition-all',
                            'hover:bg-primary hover:text-primary-foreground hover:border-primary',
                          )}
                          onClick={() => assignModule(module.id)}
                          disabled={modulesLoading}
                        >
                          <Plus className="w-3.5 h-3.5" />
                        </Button>
                      </TooltipTrigger>
                      <TooltipContent side="right">Add to stack</TooltipContent>
                    </Tooltip>
                  </div>
                </div>
              ))
            )}
          </div>

          {/* Library Footer */}
          <div className="p-3 border-t bg-card/50 space-y-2">
            <Button
              variant="outline"
              className="w-full text-xs h-8 border-dashed gap-1.5 hover:border-primary/40 hover:text-primary"
            >
              <Plus className="w-3 h-3" />
              Create Global Module
            </Button>
            <Button
              variant="outline"
              className="w-full text-xs h-8 border-dashed gap-1.5 hover:border-emerald-500/40 hover:text-emerald-500 bg-emerald-500/5 border-emerald-500/20 text-emerald-600 dark:text-emerald-400"
              onClick={suggestModulesFromAI}
            >
              <Bot className="w-3 h-3" />
              AI Suggestions
            </Button>
            <div className="flex gap-2 items-start p-2.5 rounded-lg border border-blue-500/15 bg-blue-500/[0.03] text-[11px] text-blue-600 dark:text-blue-400">
              <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
              <span>Modules shown here are unassigned and available for this suite.</span>
            </div>
          </div>
        </div>

        {/* =================== RIGHT PANEL: ACTIVE STACK =================== */}
        <div className="flex-1 flex flex-col overflow-hidden bg-background">
          {/* Stack Toolbar */}
          <div className="shrink-0 p-4 border-b bg-card/30 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2">
                <LayoutDashboard className="w-4 h-4 text-primary" />
                <span className="text-sm font-bold">Active Suite Stack</span>
              </div>
              <Badge variant="secondary" className="text-[10px] font-mono">
                {stats.modules} modules
              </Badge>
            </div>

            <div className="flex items-center gap-2">
              {/* Search in tree */}
              <div className="relative w-52">
                <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
                <Input
                  placeholder="Search in stack..."
                  value={stackSearch}
                  onChange={(e) => setStackSearch(e.target.value)}
                  className="pl-8 h-8 text-xs bg-background/80"
                />
              </div>

              <Separator orientation="vertical" className="h-6" />

              {/* Expand / Collapse All */}
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button variant="ghost" size="icon" className="h-8 w-8" onClick={expandAll}>
                    <ChevronsUpDown className="h-3.5 w-3.5" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Expand all</TooltipContent>
              </Tooltip>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button variant="ghost" size="icon" className="h-8 w-8" onClick={collapseAll}>
                    <ChevronsDownUp className="h-3.5 w-3.5" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Collapse all</TooltipContent>
              </Tooltip>

              <Separator orientation="vertical" className="h-6" />

              {/* View Mode Toggle */}
              <div className="flex bg-muted p-0.5 rounded-lg border border-border/40">
                <Button
                  variant={viewMode === 'tree' ? 'secondary' : 'ghost'}
                  size="sm"
                  className="h-7 text-[10px] uppercase font-bold px-3"
                  onClick={() => setViewMode('tree')}
                >
                  Tree View
                </Button>
                <Button
                  variant={viewMode === 'builder' ? 'secondary' : 'ghost'}
                  size="sm"
                  className="h-7 text-[10px] uppercase font-bold px-3"
                  onClick={() => setViewMode('builder')}
                >
                  Builder
                </Button>
              </div>
            </div>
          </div>

          {/* Stack Content */}
          <div className="flex-1 flex overflow-hidden">
            {/* Tree Content */}
            <div className={cn(
              'flex-1 overflow-y-auto',
              selectedNode ? 'border-r' : ''
            )}>
              {modulesLoading ? (
                <div className="flex flex-col items-center justify-center h-full gap-3">
                  <Loader2 className="h-8 w-8 animate-spin text-primary/40" />
                  <p className="text-xs text-muted-foreground italic">Updating stack...</p>
                </div>
              ) : viewMode === 'builder' ? (
                <div className="flex-1 flex flex-col overflow-hidden">
                  <div className="p-8 max-w-4xl mx-auto w-full space-y-8 animate-in fade-in zoom-in-95 duration-300">
                    <div className="flex items-center gap-6">
                      <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-primary/20 to-primary/10 border border-primary/20 flex items-center justify-center shadow-inner">
                        <Sparkles className="w-8 h-8 text-primary" />
                      </div>
                      <div>
                        <h2 className="text-2xl font-bold tracking-tight">Suite Builder</h2>
                        <p className="text-muted-foreground text-sm max-w-md mt-1">
                          A visual way to configure and optimize your product stack. Tweak every detail of your hierarchy.
                        </p>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {hierarchy?.children?.map(mod => (
                        <div key={mod.id} className="p-4 rounded-xl border bg-card hover:border-primary/40 transition-all cursor-pointer group shadow-sm hover:shadow-md" onClick={() => setSelectedNode(mod)}>
                          <div className="flex items-center gap-3 mb-3">
                            <div className="w-8 h-8 rounded-lg bg-emerald-500/10 flex items-center justify-center text-emerald-600 font-bold text-xs">M</div>
                            <div className="font-bold text-sm truncate">{mod.label}</div>
                            <Badge variant="outline" className="ml-auto text-[10px]">{mod.children?.length || 0} subs</Badge>
                          </div>
                          <p className="text-[11px] text-muted-foreground line-clamp-2 min-h-[32px]">{mod.description || 'No description provided'}</p>
                          <div className="mt-4 flex flex-wrap gap-1.5 overflow-hidden h-5">
                            {mod.children?.slice(0, 4).map(sub => (
                              <Badge key={sub.id} variant="secondary" className="text-[9px] px-1.5 opacity-60 h-4">{sub.label}</Badge>
                            ))}
                            {(mod.children?.length || 0) > 4 && <span className="text-[9px] text-muted-foreground">+{mod.children!.length - 4} more</span>}
                          </div>
                        </div>
                      ))}
                      <div className="p-4 rounded-xl border border-dashed flex flex-col items-center justify-center text-center gap-2 hover:bg-muted/30 transition-colors cursor-pointer min-h-[140px]" onClick={() => setLibrarySearch('')}>
                        <Plus className="w-6 h-6 text-muted-foreground/40" />
                        <span className="text-xs font-medium text-muted-foreground">Add Module from Library</span>
                      </div>
                    </div>

                    <div className="p-6 rounded-2xl border bg-gradient-to-br from-muted/50 to-transparent border-border/60">
                      <div className="flex items-center gap-2 mb-4">
                        <Info className="w-4 h-4 text-blue-500" />
                        <h4 className="text-sm font-bold">Quick Guide</h4>
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
                        <div className="space-y-1">
                          <div className="text-[10px] font-bold text-muted-foreground uppercase opacity-70">Modules</div>
                          <p className="text-xs text-muted-foreground leading-relaxed">The main building blocks. Assignable to hospitals.</p>
                        </div>
                        <div className="space-y-1">
                          <div className="text-[10px] font-bold text-muted-foreground uppercase opacity-70">Sub-Modules</div>
                          <p className="text-xs text-muted-foreground leading-relaxed">Specific workflow groups within a module.</p>
                        </div>
                        <div className="space-y-1">
                          <div className="text-[10px] font-bold text-muted-foreground uppercase opacity-70">Features</div>
                          <p className="text-xs text-muted-foreground leading-relaxed">Individual data points, permissions, or capabilities.</p>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              ) : hierarchy && hierarchy.children && hierarchy.children.length > 0 ? (
                <div className="p-4 space-y-0.5">
                  <StackTreeNode
                    node={hierarchy}
                    level={0}
                    expandedNodes={expandedNodes}
                    selectedNodeId={selectedNode?.id || null}
                    onToggle={toggleNode}
                    onSelect={setSelectedNode}
                    onRemove={unassignModule}
                    searchTerm={stackSearch}
                  />

                  {/* Legend */}
                  <div className="mt-6 pt-4 border-t">
                    <div className="flex items-center gap-4 text-[11px] text-muted-foreground">
                      <div className="flex items-center gap-1.5">
                        <div className="w-3 h-3 rounded bg-gradient-to-br from-blue-500 to-blue-600" />
                        <span>Product</span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <div className="w-3 h-3 rounded bg-gradient-to-br from-emerald-500 to-emerald-600" />
                        <span>Module</span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <div className="w-3 h-3 rounded bg-gradient-to-br from-violet-500 to-violet-600" />
                        <span>Sub-Module</span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <div className="w-3 h-3 rounded bg-gradient-to-br from-amber-500 to-amber-600" />
                        <span>Feature</span>
                      </div>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center h-full gap-4">
                  <div className="p-4 rounded-2xl bg-muted/30">
                    <Package className="w-12 h-12 text-muted-foreground/30" />
                  </div>
                  <div className="text-center space-y-1">
                    <h3 className="font-semibold text-sm">No modules assigned</h3>
                    <p className="text-xs text-muted-foreground max-w-[240px]">
                      Start building your suite by assigning modules from the library on the left.
                    </p>
                  </div>
                </div>
              )}
            </div>

            {/* Detail Inspector Panel */}
            {selectedNode && selectedNode.type !== 'product' && (
              <div className="w-[300px] shrink-0 overflow-y-auto bg-muted/10 animate-in slide-in-from-right-2 duration-200">
                <div className="p-4 space-y-4">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-bold uppercase text-muted-foreground tracking-wider">Inspector</h4>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-6 w-6"
                      onClick={() => setSelectedNode(null)}
                    >
                      <ChevronRight className="h-3 w-3" />
                    </Button>
                  </div>

                  <div className="space-y-3">
                    <div className="p-3 rounded-xl bg-card border">
                      <div className="flex items-center gap-2 mb-2">
                        {selectedNode.type === 'module' && <div className="w-4 h-4 rounded bg-gradient-to-br from-emerald-500 to-emerald-600 flex items-center justify-center text-white text-[9px] font-bold">M</div>}
                        {selectedNode.type === 'submodule' && <div className="w-4 h-4 rounded bg-gradient-to-br from-violet-500 to-violet-600 flex items-center justify-center text-white text-[9px] font-bold">S</div>}
                        {selectedNode.type === 'feature' && <div className="w-4 h-4 rounded bg-gradient-to-br from-amber-500 to-amber-600 flex items-center justify-center text-white text-[9px] font-bold">F</div>}
                        <span className="text-[10px] font-bold uppercase text-muted-foreground">{selectedNode.type}</span>
                      </div>
                      <h3 className="font-semibold text-sm">{selectedNode.label}</h3>
                      <p className="text-[11px] text-muted-foreground font-mono mt-0.5">{selectedNode.name}</p>
                    </div>

                    {selectedNode.description && (
                      <div className="space-y-1.5">
                        <label className="text-[10px] font-bold uppercase text-muted-foreground tracking-wider">Description</label>
                        <p className="text-xs text-muted-foreground leading-relaxed">{selectedNode.description}</p>
                      </div>
                    )}

                    <div className="grid grid-cols-2 gap-2">
                      <div className="p-2.5 rounded-lg bg-card border text-center">
                        <div className="text-[10px] text-muted-foreground mb-0.5">Status</div>
                        <Badge variant={selectedNode.isActive ? 'success' : 'secondary'} className={cn(
                          'text-[10px]',
                          selectedNode.isActive && 'bg-emerald-500/10 text-emerald-600 border-emerald-500/20 dark:text-emerald-400'
                        )}>
                          {selectedNode.isActive ? 'Active' : 'Inactive'}
                        </Badge>
                      </div>
                      {selectedNode.isPremium !== undefined && (
                        <div className="p-2.5 rounded-lg bg-card border text-center">
                          <div className="text-[10px] text-muted-foreground mb-0.5">Tier</div>
                          <Badge variant="secondary" className={cn(
                            'text-[10px]',
                            selectedNode.isPremium && 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400'
                          )}>
                            {selectedNode.isPremium ? 'Premium' : 'Standard'}
                          </Badge>
                        </div>
                      )}
                      {selectedNode.type === 'feature' && selectedNode.tierLevel && (
                        <div className="p-2.5 rounded-lg bg-card border text-center">
                          <div className="text-[10px] text-muted-foreground mb-0.5">Tier Level</div>
                          <Badge variant="outline" className="text-[10px]">
                            {selectedNode.tierLevel === 1 && 'Basic'}
                            {selectedNode.tierLevel === 2 && 'Standard'}
                            {selectedNode.tierLevel === 3 && 'Professional'}
                            {selectedNode.tierLevel === 4 && 'Enterprise'}
                            {selectedNode.tierLevel === 5 && 'Ultimate'}
                          </Badge>
                        </div>
                      )}
                    </div>

                    {selectedNode.children && selectedNode.children.length > 0 && (
                      <div className="space-y-1.5">
                        <label className="text-[10px] font-bold uppercase text-muted-foreground tracking-wider">
                          Children ({selectedNode.children.length})
                        </label>
                        <div className="space-y-1">
                          {selectedNode.children.map(child => (
                            <div
                              key={child.id}
                              className="group flex items-center gap-2 p-2 rounded-lg bg-card border text-xs cursor-pointer hover:bg-accent/50 transition-colors"
                              onClick={() => {
                                setSelectedNode(child);
                                setExpandedNodes(prev => new Set([...prev, selectedNode.id]));
                              }}
                            >
                              <div className={cn(
                                'w-3 h-3 rounded flex items-center justify-center text-white text-[8px] font-bold',
                                child.type === 'submodule' && 'bg-gradient-to-br from-violet-500 to-violet-600',
                                child.type === 'feature' && 'bg-gradient-to-br from-amber-500 to-amber-600',
                                child.type === 'module' && 'bg-gradient-to-br from-emerald-500 to-emerald-600',
                              )}>
                                {child.type[0].toUpperCase()}
                              </div>
                              <span className="flex-1 truncate">{child.label}</span>
                              <Button
                                variant="ghost"
                                size="icon"
                                className="h-5 w-5 opacity-0 group-hover:opacity-100 hover:text-primary"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setEditItem({
                                    id: child.id,
                                    name: child.name,
                                    label: child.label,
                                    description: child.description || '',
                                    isPremium: child.isPremium || false,
                                    isAddon: child.isAddon || false,
                                    path: child.path || '',
                                    tierLevel: child.tierLevel || 1
                                  });
                                  if (child.type === 'module') setIsEditModuleDialogOpen(true);
                                  else if (child.type === 'submodule') setIsEditSubModuleDialogOpen(true);
                                  else if (child.type === 'feature') setIsEditFeatureDialogOpen(true);
                                }}
                              >
                                <Edit className="w-2.5 h-2.5" />
                              </Button>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Unified Actions Bar for Selected Node */}
                    <div className="space-y-2 pt-4 border-t">
                      <label className="text-[10px] font-bold uppercase text-muted-foreground tracking-wider block mb-2">Actions</label>
                      
                      <div className="flex gap-2">
                        <Button 
                          variant="outline"
                          size="sm"
                          className="flex-1 h-8 text-[11px] gap-1.5"
                          onClick={() => {
                            setEditItem({
                              id: selectedNode.id,
                              name: selectedNode.name,
                              label: selectedNode.label,
                              description: selectedNode.description || '',
                              isPremium: selectedNode.isPremium || false,
                              isAddon: selectedNode.isAddon || false,
                              path: selectedNode.path || '',
                              tierLevel: selectedNode.tierLevel || 1
                            });
                            if (selectedNode.type === 'module') setIsEditModuleDialogOpen(true);
                            else if (selectedNode.type === 'submodule') setIsEditSubModuleDialogOpen(true);
                            else if (selectedNode.type === 'feature') setIsEditFeatureDialogOpen(true);
                          }}
                        >
                          <Edit className="w-3 h-3" />
                          Edit {selectedNode.type}
                        </Button>

                        <Button 
                          variant="outline"
                          size="sm"
                          className="h-8 w-8 text-destructive hover:bg-destructive/5 hover:text-destructive border-destructive/20"
                          onClick={() => deleteEntity(selectedNode.id, selectedNode.type === 'product' ? 'module' : selectedNode.type as any)}
                        >
                          <Trash2 className="w-3 h-3" />
                        </Button>
                      </div>

                      {selectedNode.type === 'module' && (
                        <Button 
                          className="w-full gap-2 text-xs h-8" 
                          onClick={() => {
                            setNewItem({ name: '', label: '', description: '', isPremium: false, isAddon: false, path: '', tierLevel: 1 });
                            setIsAddSubModuleDialogOpen(true);
                          }}
                        >
                          <Plus className="w-3 h-3" />
                          Add Sub-module
                        </Button>
                      )}

                      {selectedNode.type === 'submodule' && (
                        <Button 
                          className="w-full gap-2 text-xs h-8" 
                          onClick={() => {
                            setNewItem({ name: '', label: '', description: '', isPremium: false, isAddon: false, path: '', tierLevel: 1 });
                            setIsAddFeatureDialogOpen(true);
                          }}
                        >
                          <Plus className="w-3 h-3" />
                          Add Feature
                        </Button>
                      )}

                      {selectedNode.type === 'module' && (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="w-full gap-2 text-[11px] text-muted-foreground hover:text-destructive"
                          onClick={() => unassignModule(selectedNode.id)}
                          disabled={modulesLoading}
                        >
                          <Trash2 className="w-3 h-3" />
                          Unassign Module from Suite
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
      )}
      {/* Add Sub-module Dialog */}
      <Dialog open={isAddSubModuleDialogOpen} onOpenChange={setIsAddSubModuleDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add New Sub-module</DialogTitle>
            <DialogDescription>
              Adding to module: <span className="font-bold text-primary">{selectedNode?.label}</span>
            </DialogDescription>
          </DialogHeader>
          <div className="py-4 space-y-4">
            <div className="space-y-2">
              <Label>Label (Display Name)</Label>
              <Input 
                placeholder="e.g. Appointment Management" 
                value={newItem.label}
                onChange={e => setNewItem(prev => ({ ...prev, label: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>System Name (Unique Key)</Label>
              <Input 
                placeholder="e.g. appointment_mgmt" 
                value={newItem.name}
                onChange={e => setNewItem(prev => ({ ...prev, name: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>Path/URL</Label>
              <Input 
                placeholder="e.g. /radiology/worklist" 
                value={newItem.path}
                onChange={e => setNewItem(prev => ({ ...prev, path: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea 
                placeholder="Briefly describe what this sub-module does" 
                value={newItem.description}
                onChange={e => setNewItem(prev => ({ ...prev, description: e.target.value }))}
              />
            </div>
            <div className="flex items-center space-x-2 pt-2">
              <Switch 
                id="new-sub-premium"
                checked={newItem.isPremium}
                onCheckedChange={checked => setNewItem(prev => ({ ...prev, isPremium: checked }))}
              />
              <Label htmlFor="new-sub-premium" className="cursor-pointer">Mark as Premium Sub-module</Label>
            </div>
            <div className="space-y-2">
              <Label>Default Tier Level</Label>
              <Select 
                value={newItem.tierLevel?.toString() || "1"} 
                onValueChange={v => setNewItem(prev => ({ ...prev, tierLevel: parseInt(v) }))}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select level" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">Level 1 - Basic</SelectItem>
                  <SelectItem value="2">Level 2 - Standard</SelectItem>
                  <SelectItem value="3">Level 3 - Professional</SelectItem>
                  <SelectItem value="4">Level 4 - Enterprise</SelectItem>
                  <SelectItem value="5">Level 5 - Ultimate</SelectItem>
                </SelectContent>
              </Select>
              <p className="text-[10px] text-muted-foreground italic">
                Controls which plan tiers can access this sub-module.
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsAddSubModuleDialogOpen(false)}>Cancel</Button>
            <Button onClick={createSubModule} disabled={!newItem.name || !newItem.label || isSubmitting}>
              {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              Create Sub-module
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Module Dialog */}
      <Dialog open={isEditModuleDialogOpen} onOpenChange={setIsEditModuleDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Module</DialogTitle>
            <DialogDescription>
              Update core module settings.
            </DialogDescription>
          </DialogHeader>
          <div className="py-4 space-y-4">
            <div className="space-y-2">
              <Label>Label</Label>
              <Input 
                value={editItem.label}
                onChange={e => setEditItem(prev => ({ ...prev, label: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>System Name</Label>
              <Input 
                value={editItem.name}
                onChange={e => setEditItem(prev => ({ ...prev, name: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea 
                value={editItem.description}
                onChange={e => setEditItem(prev => ({ ...prev, description: e.target.value }))}
              />
            </div>
            
            <div className="grid grid-cols-2 gap-4 pt-2">
              <div className="flex items-center space-x-2">
                <Switch 
                  id="edit-module-premium"
                  checked={editItem.isPremium}
                  onCheckedChange={checked => setEditItem(prev => ({ ...prev, isPremium: checked }))}
                />
                <Label htmlFor="edit-module-premium" className="cursor-pointer">Premium Module</Label>
              </div>
              <div className="flex items-center space-x-2">
                <Switch 
                  id="edit-module-addon"
                  checked={editItem.isAddon}
                  onCheckedChange={checked => setEditItem(prev => ({ ...prev, isAddon: checked }))}
                />
                <Label htmlFor="edit-module-addon" className="cursor-pointer">Is Add-on</Label>
              </div>
            </div>

            <div className="space-y-2">
              <Label>Access Tier Level</Label>
              <Select 
                value={editItem.tierLevel?.toString() || "1"} 
                onValueChange={v => setEditItem(prev => ({ ...prev, tierLevel: parseInt(v) }))}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select tier level" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">Level 1 - Basic</SelectItem>
                  <SelectItem value="2">Level 2 - Standard</SelectItem>
                  <SelectItem value="3">Level 3 - Professional</SelectItem>
                  <SelectItem value="4">Level 4 - Enterprise</SelectItem>
                  <SelectItem value="5">Level 5 - Ultimate</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsEditModuleDialogOpen(false)}>Cancel</Button>
            <Button onClick={updateModule} disabled={isSubmitting}>
              {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              Save Changes
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Sub-module Dialog */}
      <Dialog open={isEditSubModuleDialogOpen} onOpenChange={setIsEditSubModuleDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Sub-module</DialogTitle>
            <DialogDescription>
              Update sub-module details and routing.
            </DialogDescription>
          </DialogHeader>
          <div className="py-4 space-y-4">
            <div className="space-y-2">
              <Label>Label</Label>
              <Input 
                value={editItem.label}
                onChange={e => setEditItem(prev => ({ ...prev, label: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>System Name</Label>
              <Input 
                value={editItem.name}
                onChange={e => setEditItem(prev => ({ ...prev, name: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>Path/URL</Label>
              <Input 
                value={editItem.path}
                onChange={e => setEditItem(prev => ({ ...prev, path: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea 
                value={editItem.description}
                onChange={e => setEditItem(prev => ({ ...prev, description: e.target.value }))}
              />
            </div>
            
            <div className="grid grid-cols-2 gap-4 pt-2">
              <div className="flex items-center space-x-2">
                <Switch 
                  id="edit-module-premium"
                  checked={editItem.isPremium}
                  onCheckedChange={checked => setEditItem(prev => ({ ...prev, isPremium: checked }))}
                />
                <Label htmlFor="edit-module-premium" className="cursor-pointer">Premium Module</Label>
              </div>
              <div className="flex items-center space-x-2">
                <Switch 
                  id="edit-module-addon"
                  checked={editItem.isAddon}
                  onCheckedChange={checked => setEditItem(prev => ({ ...prev, isAddon: checked }))}
                />
                <Label htmlFor="edit-module-addon" className="cursor-pointer">Is Add-on</Label>
              </div>
            </div>

            <div className="space-y-2">
              <Label>Access Tier Level</Label>
              <Select 
                value={editItem.tierLevel?.toString() || "1"} 
                onValueChange={v => setEditItem(prev => ({ ...prev, tierLevel: parseInt(v) }))}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select tier level" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">Level 1 - Basic</SelectItem>
                  <SelectItem value="2">Level 2 - Standard</SelectItem>
                  <SelectItem value="3">Level 3 - Professional</SelectItem>
                  <SelectItem value="4">Level 4 - Enterprise</SelectItem>
                  <SelectItem value="5">Level 5 - Ultimate</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsEditSubModuleDialogOpen(false)}>Cancel</Button>
            <Button onClick={updateSubModule} disabled={isSubmitting}>
              {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              Save Changes
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Feature Dialog */}
      <Dialog open={isEditFeatureDialogOpen} onOpenChange={setIsEditFeatureDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Feature</DialogTitle>
            <DialogDescription>
              Modify feature properties or premium status.
            </DialogDescription>
          </DialogHeader>
          <div className="py-4 space-y-4">
            <div className="space-y-2">
              <Label>Label</Label>
              <Input 
                value={editItem.label}
                onChange={e => setEditItem(prev => ({ ...prev, label: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>System Name</Label>
              <Input 
                value={editItem.name}
                onChange={e => setEditItem(prev => ({ ...prev, name: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea 
                value={editItem.description}
                onChange={e => setEditItem(prev => ({ ...prev, description: e.target.value }))}
              />
            </div>
            <div className="flex items-center space-x-2 pt-2">
              <Switch 
                id="edit-feature-premium"
                checked={editItem.isPremium}
                onCheckedChange={checked => setEditItem(prev => ({ ...prev, isPremium: checked }))}
              />
              <Label htmlFor="edit-feature-premium" className="cursor-pointer font-semibold">Premium Feature</Label>
            </div>
            <div className="space-y-2 p-3 bg-muted/30 rounded-lg border border-border/50">
              <Label className="text-[11px] font-bold uppercase text-muted-foreground">Subscription Tier Level</Label>
              <Select 
                value={editItem.tierLevel?.toString() || "1"} 
                onValueChange={v => setEditItem(prev => ({ ...prev, tierLevel: parseInt(v) }))}
              >
                <SelectTrigger className="mt-1">
                  <SelectValue placeholder="Select level" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">Level 1 - Basic</SelectItem>
                  <SelectItem value="2">Level 2 - Standard</SelectItem>
                  <SelectItem value="3">Level 3 - Professional</SelectItem>
                  <SelectItem value="4">Level 4 - Enterprise</SelectItem>
                  <SelectItem value="5">Level 5 - Ultimate</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsEditFeatureDialogOpen(false)}>Cancel</Button>
            <Button onClick={updateFeature} disabled={isSubmitting}>
              {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              Save Changes
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Add Feature Dialog */}
      <Dialog open={isAddFeatureDialogOpen} onOpenChange={setIsAddFeatureDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add New Feature</DialogTitle>
            <DialogDescription>
              Adding to sub-module: <span className="font-bold text-primary">{selectedNode?.label}</span>
            </DialogDescription>
          </DialogHeader>
          <div className="py-4 space-y-4">
            <div className="space-y-2">
              <Label>Label (Display Name)</Label>
              <Input 
                placeholder="e.g. Bulk Import Patients" 
                value={newItem.label}
                onChange={e => setNewItem(prev => ({ ...prev, label: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>System Name (Unique Key)</Label>
              <Input 
                placeholder="e.g. bulk_import" 
                value={newItem.name}
                onChange={e => setNewItem(prev => ({ ...prev, name: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea 
                placeholder="Briefly describe what this feature does" 
                value={newItem.description}
                onChange={e => setNewItem(prev => ({ ...prev, description: e.target.value }))}
              />
            </div>
            <div className="flex items-center space-x-2 pt-2">
              <Switch 
                id="new-feature-premium"
                checked={newItem.isPremium}
                onCheckedChange={checked => setNewItem(prev => ({ ...prev, isPremium: checked }))}
              />
              <Label htmlFor="new-feature-premium" className="cursor-pointer">Mark as Premium Feature</Label>
            </div>
            <div className="space-y-2 p-3 bg-muted/30 rounded-lg border border-border/50">
              <Label className="text-[11px] font-bold uppercase text-muted-foreground">Tier Level</Label>
              <Select 
                value={newItem.tierLevel?.toString() || "1"} 
                onValueChange={v => setNewItem(prev => ({ ...prev, tierLevel: parseInt(v) }))}
              >
                <SelectTrigger className="mt-1">
                  <SelectValue placeholder="Select level" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">Level 1 - Basic</SelectItem>
                  <SelectItem value="2">Level 2 - Standard</SelectItem>
                  <SelectItem value="3">Level 3 - Professional</SelectItem>
                  <SelectItem value="4">Level 4 - Enterprise</SelectItem>
                  <SelectItem value="5">Level 5 - Ultimate</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsAddFeatureDialogOpen(false)}>Cancel</Button>
            <Button onClick={createFeature} disabled={!newItem.name || !newItem.label || isSubmitting}>
              {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              Create Feature
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      
      {/* AI Suggestion Dialog */}
      <Dialog open={isAiSuggestDialogOpen} onOpenChange={setIsAiSuggestDialogOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Bot className="w-5 h-5 text-emerald-500" />
              AI Module Suggestions
            </DialogTitle>
            <DialogDescription>
              Based on the product&apos;s features and target audience, here are the recommended modules.
            </DialogDescription>
          </DialogHeader>
          <div className="py-4 space-y-4 max-h-[60vh] overflow-y-auto">
            {aiSuggestionsLoading ? (
              <div className="flex flex-col items-center justify-center py-8 gap-4">
                <div className="relative">
                  <div className="absolute inset-0 rounded-full blur-xl bg-emerald-500/20 animate-pulse" />
                  <Bot className="w-12 h-12 text-emerald-500 animate-bounce relative z-10" />
                </div>
                <div className="text-center space-y-1">
                  <p className="text-sm font-medium">Analyzing product architecture...</p>
                  <p className="text-xs text-muted-foreground">Finding the best modules for your suite</p>
                </div>
              </div>
            ) : aiSuggestions.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-sm text-muted-foreground">No suggestions found or available modules are already assigned.</p>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20">
                  <div className="flex gap-2">
                    <Sparkles className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                    <p className="text-sm text-emerald-800 dark:text-emerald-200 leading-relaxed">
                      {aiAnalysis}
                    </p>
                  </div>
                </div>
                <div className="grid gap-4">
                  {aiSuggestions.map((suggestion, idx) => {
                    const availableMod = suggestion.type === 'module' ? availableModules.find(m => m.id === suggestion.module_id) : true;
                    const canApply = !!availableMod;
                    
                    let suggestionIcon = <Package className="w-5 h-5 text-emerald-500" />;
                    let typeColor = "bg-blue-500/10 text-blue-600 border-blue-200 dark:bg-blue-900/30 dark:text-blue-400 dark:border-blue-800";
                    
                    if (suggestion.type === 'submodule') {
                      suggestionIcon = <Layers3 className="w-5 h-5 text-violet-500" />;
                      typeColor = "bg-violet-500/10 text-violet-600 border-violet-200 dark:bg-violet-900/30 dark:text-violet-400 dark:border-violet-800";
                    }
                    if (suggestion.type === 'feature') {
                      suggestionIcon = <Boxes className="w-5 h-5 text-amber-500" />;
                      typeColor = "bg-amber-500/10 text-amber-600 border-amber-200 dark:bg-amber-900/30 dark:text-amber-400 dark:border-amber-800";
                    }

                    const displayTitle = suggestion.suggested_label || suggestion.module_name;

                    return (
                      <div 
                        key={idx} 
                        className={cn(
                          "group relative p-5 rounded-2xl border transition-all duration-300",
                          "bg-card hover:shadow-md hover:border-primary/30",
                          !canApply && "opacity-60 bg-muted/30"
                        )}
                      >
                        <div className="flex justify-between items-start gap-6">
                          <div className="flex-1 space-y-3">
                            <div className="flex items-center gap-3">
                              <div className={cn(
                                "p-2 rounded-xl border transition-colors group-hover:scale-110 duration-300",
                                suggestion.type === 'module' ? "bg-emerald-500/10 border-emerald-500/20" : 
                                suggestion.type === 'submodule' ? "bg-violet-500/10 border-violet-500/20" : 
                                "bg-amber-500/10 border-amber-500/20"
                              )}>
                                {suggestionIcon}
                              </div>
                              <div>
                                <div className="flex items-center gap-2">
                                  <h4 className="font-bold text-base tracking-tight">{displayTitle}</h4>
                                  <Badge variant="outline" className={cn("text-[10px] h-5 px-2 font-bold uppercase border", typeColor)}>
                                    {suggestion.type}
                                  </Badge>
                                </div>
                                {(suggestion.type === 'submodule' || suggestion.type === 'feature') && suggestion.parent_name && (
                                  <div className="flex items-center gap-1.5 mt-1">
                                    <span className="text-[10px] text-muted-foreground uppercase tracking-wider font-semibold">Location:</span>
                                    <div className="flex items-center gap-1">
                                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-muted font-medium text-muted-foreground">
                                        {suggestion.parent_name}
                                      </span>
                                    </div>
                                  </div>
                                )}
                              </div>
                            </div>
                            
                            <div className="pl-12">
                              <p className="text-sm text-muted-foreground leading-relaxed">
                                {suggestion.reasoning}
                              </p>
                              
                              {suggestion.suggested_description && (
                                <div className="mt-3 p-3 rounded-lg bg-muted/30 border border-border/50">
                                  <p className="text-xs italic text-muted-foreground">
                                    <span className="font-semibold not-italic text-foreground/70 mr-1">Preview:</span>
                                    {suggestion.suggested_description}
                                  </p>
                                </div>
                              )}
                            </div>
                          </div>

                          <div className="flex flex-col gap-2 shrink-0">
                            {canApply ? (
                              <Button 
                                size="sm" 
                                className="rounded-xl shadow-sm px-4 gap-2 h-10 group-hover:scale-105 transition-transform"
                                onClick={() => handleApplySuggestion(suggestion)}
                                disabled={modulesLoading}
                              >
                                {modulesLoading ? (
                                  <Loader2 className="w-4 h-4 animate-spin" />
                                ) : (
                                  <Plus className="w-4 h-4" />
                                )}
                                <span>{suggestion.type === 'module' ? 'Assign' : 'Implement'}</span>
                              </Button>
                            ) : (
                              <Badge variant="secondary" className="rounded-lg h-9 px-3 border border-border text-muted-foreground">
                                Already Stacked
                              </Badge>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default ProductStackPage;
