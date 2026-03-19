import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ChevronRight, ChevronDown, Plus, Minus, Check, X, Settings, GripVertical } from 'lucide-react';
import { productsApi } from '@/api/users';
import { ProductResponse, ModuleResponse, SubModuleResponse, FeatureResponse } from '@/api/users';
import {
  DndContext,
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  DragEndEvent,
} from '@dnd-kit/core';
import {
  arrayMove,
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';
import {
  useSortable,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';

interface ProductHierarchyNode {
  id: string;
  type: 'product' | 'module' | 'submodule' | 'feature';
  name: string;
  label: string;
  description?: string;
  isActive: boolean;
  isPremium?: boolean;
  children?: ProductHierarchyNode[];
  isAssigned?: boolean;
  canAssign?: boolean;
}

interface ProductTreeDndProps {
  productId: string;
  onNodeSelect?: (node: ProductHierarchyNode) => void;
  onAssignmentChange?: (moduleId: string, subModuleId: string | null, assigned: boolean) => void;
  onReorder?: (nodeId: string, newIndex: number) => void;
  showActions?: boolean;
}

const SortableTreeNode: React.FC<{
  node: ProductHierarchyNode;
  level: number;
  onSelect?: (node: ProductHierarchyNode) => void;
  onAssignmentChange?: (moduleId: string, subModuleId: string | null, assigned: boolean) => void;
  showActions?: boolean;
}> = ({ node, level, onSelect, onAssignmentChange, showActions }) => {
  const [isExpanded, setIsExpanded] = useState(level < 2);
  
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: node.id });
  
  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
  };
  
  const hasChildren = node.children && node.children.length > 0;
  
  const handleToggle = () => {
    if (hasChildren) {
      setIsExpanded(!isExpanded);
    }
    onSelect?.(node);
  };
  
  const handleAssignmentToggle = (e: React.MouseEvent) => {
    e.stopPropagation();
    let moduleId = node.id;
    let subModuleId: string | null = null;
    
    if (node.type === 'submodule' || node.type === 'feature') {
      subModuleId = node.type === 'submodule' ? node.id : null;
    }
    
    onAssignmentChange?.(moduleId, subModuleId, !node.isAssigned);
  };
  
  const getNodeIcon = () => {
    switch (node.type) {
      case 'product':
        return <div className="w-4 h-4 rounded-full bg-blue-500 flex items-center justify-center text-white text-xs">P</div>;
      case 'module':
        return <div className="w-4 h-4 rounded-full bg-green-500 flex items-center justify-center text-white text-xs">M</div>;
      case 'submodule':
        return <div className="w-4 h-4 rounded-full bg-purple-500 flex items-center justify-center text-white text-xs">S</div>;
      case 'feature':
        return <div className="w-4 h-4 rounded-full bg-orange-500 flex items-center justify-center text-white text-xs">F</div>;
      default:
        return <div className="w-4 h-4 rounded-full bg-gray-500 flex items-center justify-center text-white text-xs">?</div>;
    }
  };
  
  return (
    <div ref={setNodeRef} style={style} className="ml-4">
      <div 
        className={`flex items-center gap-2 p-2 rounded-lg hover:bg-accent cursor-pointer transition-colors ${
          level === 0 ? 'font-semibold' : ''
        } ${isDragging ? 'bg-accent/50' : ''}`}
        onClick={handleToggle}
        style={{ marginLeft: `${level * 16}px` }}
      >
        {/* Drag handle */}
        <div 
          {...attributes}
          {...listeners}
          className="cursor-grab active:cursor-grabbing"
        >
          <GripVertical className="h-3 w-3 text-muted-foreground" />
        </div>
        
        {hasChildren && (
          <Button variant="ghost" size="icon" className="h-4 w-4">
            {isExpanded ? <ChevronDown className="h-3 w-3" /> : <ChevronRight className="h-3 w-3" />}
          </Button>
        )}
        
        {!hasChildren && <div className="w-4 h-4" />}
        
        {getNodeIcon()}
        
        <div className="flex-1 flex items-center gap-2">
          <span className={node.isActive ? '' : 'text-muted-foreground line-through'}>
            {node.label}
          </span>
          
          {node.isPremium && (
            <Badge variant="secondary" className="bg-yellow-100 text-yellow-800">Premium</Badge>
          )}
          
          {node.children && (
            <Badge variant="outline" className="text-xs">{node.children.length}</Badge>
          )}
        </div>
        
        {showActions && node.canAssign !== undefined && (
          <Button
            variant={node.isAssigned ? "default" : "outline"}
            size="sm"
            onClick={handleAssignmentToggle}
            className="h-6 w-6 p-0"
          >
            {node.isAssigned ? <Check className="h-3 w-3" /> : <Plus className="h-3 w-3" />}
          </Button>
        )}
        
        {showActions && onSelect && (
          <Button variant="ghost" size="sm" className="h-6 w-6 p-0">
            <Settings className="h-3 w-3" />
          </Button>
        )}
      </div>
      
      {isExpanded && hasChildren && (
        <div>
          {node.children!.map(child => (
            <SortableTreeNode
              key={child.id}
              node={child}
              level={level + 1}
              onSelect={onSelect}
              onAssignmentChange={onAssignmentChange}
              showActions={showActions}
            />
          ))}
        </div>
      )}
    </div>
  );
};

export const ProductTreeDnd: React.FC<ProductTreeDndProps> = ({ 
  productId, 
  onNodeSelect, 
  onAssignmentChange, 
  onReorder,
  showActions = true 
}) => {
  const [hierarchy, setHierarchy] = useState<ProductHierarchyNode | null>(null);
  const [loading, setLoading] = useState(true);
  const [productData, setProductData] = useState<ProductResponse | null>(null);
  
  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );
  
  // Load product hierarchy
  React.useEffect(() => {
    const loadHierarchy = async () => {
      // Skip if productId is empty
      if (!productId) {
        setLoading(false);
        return;
      }
      
      try {
        setLoading(true);
        const [productHierarchy, productDetails] = await Promise.all([
          productsApi.getHierarchy(productId),
          productsApi.get(productId)
        ]);
        
        setProductData(productDetails);
        
        // Transform API response ke tree structure
        const treeNode: ProductHierarchyNode = {
          id: productDetails.id,
          type: 'product',
          name: productDetails.name,
          label: productDetails.name,
          description: productDetails.description || '',
          isActive: productDetails.is_active,
          children: productHierarchy.modules?.map((module: ModuleResponse) => ({
            id: module.id,
            type: 'module',
            name: module.name,
            label: module.label,
            description: module.description || '',
            isActive: module.is_active,
            isAssigned: true,
            canAssign: false,
            children: module.sub_modules?.map((subModule: SubModuleResponse) => ({
              id: subModule.id,
              type: 'submodule',
              name: subModule.name,
              label: subModule.label,
              description: subModule.description || '',
              isActive: subModule.is_active,
              isAssigned: true,
              canAssign: true,
              children: subModule.features?.map((feature: FeatureResponse) => ({
                id: feature.id,
                type: 'feature',
                name: feature.name,
                label: feature.label,
                description: feature.description || '',
                isActive: feature.is_active,
                isPremium: feature.is_premium,
                isAssigned: true,
                canAssign: true,
              })) || []
            })) || []
          })) || []
        };
        
        setHierarchy(treeNode);
      } catch (error) {
        console.error('Error loading product hierarchy:', error);
      } finally {
        setLoading(false);
      }
    };
    
    loadHierarchy();
  }, [productId]);
  
  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    
    if (!over || active.id === over.id) {
      return;
    }
    
    // Find the active node and its parent
    const findNodeAndParent = (node: ProductHierarchyNode, targetId: string): { node: ProductHierarchyNode, parent: ProductHierarchyNode | null } | null => {
      if (node.id === targetId) {
        return { node, parent: null };
      }
      
      if (node.children) {
        for (const child of node.children) {
          if (child.id === targetId) {
            return { node: child, parent: node };
          }
          
          const result = findNodeAndParent(child, targetId);
          if (result) {
            return result;
          }
        }
      }
      
      return null;
    };
    
    const activeNodeInfo = hierarchy ? findNodeAndParent(hierarchy, active.id as string) : null;
    const overNodeInfo = hierarchy ? findNodeAndParent(hierarchy, over.id as string) : null;
    
    if (activeNodeInfo && overNodeInfo && activeNodeInfo.parent && overNodeInfo.parent) {
      // Both nodes have the same parent, reorder within parent
      if (activeNodeInfo.parent.id === overNodeInfo.parent.id) {
        const parent = activeNodeInfo.parent;
        const oldIndex = parent.children!.findIndex(child => child.id === active.id);
        const newIndex = parent.children!.findIndex(child => child.id === over.id);
        
        if (oldIndex !== -1 && newIndex !== -1) {
          const newChildren = arrayMove(parent.children!, oldIndex, newIndex);
          parent.children = newChildren;
          setHierarchy({...hierarchy});
          
          onReorder?.(active.id as string, newIndex);
        }
      }
    }
  };
  
  const handleAssignmentChange = async (moduleId: string, subModuleId: string | null, assigned: boolean) => {
    console.log(`Assignment change: module ${moduleId}, submodule ${subModuleId} -> ${assigned}`);
    onAssignmentChange?.(moduleId, subModuleId, assigned);
  };
  
  if (loading) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="flex items-center justify-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
          </div>
        </CardContent>
      </Card>
    );
  }
  
  if (!hierarchy) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="text-center text-muted-foreground">
            Failed to load product hierarchy
          </div>
        </CardContent>
      </Card>
    );
  }
  
  return (
    <Card>
      <CardHeader>
        <CardTitle>Product Hierarchy (Drag & Drop)</CardTitle>
        <CardDescription>
          Drag to reorder modules and sub-modules for {productData?.name || 'this product'}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <DndContext
          sensors={sensors}
          collisionDetection={closestCenter}
          onDragEnd={handleDragEnd}
        >
          <SortableContext items={hierarchy.children?.map(child => child.id) || []}>
            <SortableTreeNode
              node={hierarchy}
              level={0}
              onSelect={onNodeSelect}
              onAssignmentChange={handleAssignmentChange}
              showActions={showActions}
            />
          </SortableContext>
        </DndContext>
        
        <div className="mt-4 p-3 bg-muted rounded-lg">
          <div className="flex items-center gap-2 text-sm">
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full bg-blue-500"></div>
              <span>Product</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full bg-green-500"></div>
              <span>Module</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full bg-purple-500"></div>
              <span>Sub-Module</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full bg-orange-500"></div>
              <span>Feature</span>
            </div>
            <div className="flex items-center gap-1 ml-4">
              <GripVertical className="h-3 w-3 text-muted-foreground" />
              <span>Drag handle</span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};