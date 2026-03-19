import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ChevronRight, ChevronDown, Plus, Minus, Check, X, Settings, Trash2 } from 'lucide-react';
import { productsApi } from '@/api/users';
import { ProductResponse, ModuleResponse, SubModuleResponse, FeatureResponse } from '@/api/users';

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

interface ProductTreeProps {
  productId: string;
  onNodeSelect?: (node: ProductHierarchyNode) => void;
  onAssignmentChange?: (moduleId: string, subModuleId: string | null, assigned: boolean) => void;
  showActions?: boolean;
}

const TreeNode: React.FC<{
  node: ProductHierarchyNode;
  level: number;
  onSelect?: (node: ProductHierarchyNode) => void;
  onAssignmentChange?: (moduleId: string, subModuleId: string | null, assigned: boolean) => void;
  showActions?: boolean;
}> = ({ node, level, onSelect, onAssignmentChange, showActions }) => {
  const [isExpanded, setIsExpanded] = useState(level < 2); // Auto-expand first two levels
  
  const hasChildren = node.children && node.children.length > 0;
  
  const handleToggle = () => {
    if (hasChildren) {
      setIsExpanded(!isExpanded);
    }
    onSelect?.(node);
  };
  
  const handleAssignmentToggle = (e: React.MouseEvent) => {
    e.stopPropagation();
    // Determine module ID and submodule ID based on node type
    let moduleId = node.id;
    let subModuleId: string | null = null;
    
    if (node.type === 'submodule' || node.type === 'feature') {
      // For submodules and features, we need to find the parent module
      // This is simplified - in a real implementation, we'd traverse the tree
      subModuleId = node.type === 'submodule' ? node.id : null;
      // For features, we'd need additional logic to find the submodule parent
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
    <div className="ml-4">
      <div 
        className={`flex items-center gap-2 p-2 rounded-lg hover:bg-accent cursor-pointer transition-colors ${
          level === 0 ? 'font-semibold' : ''
        }`}
        onClick={handleToggle}
        style={{ marginLeft: `${level * 16}px` }}
      >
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
            variant={node.isAssigned ? "ghost" : "outline"}
            size="sm"
            onClick={handleAssignmentToggle}
            className="h-6 w-6 p-0"
          >
            {node.isAssigned ? <Trash2 className="h-3 w-3 text-destructive" /> : <Plus className="h-3 w-3" />}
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
            <TreeNode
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

export const ProductTree: React.FC<ProductTreeProps> = ({ 
  productId, 
  onNodeSelect, 
  onAssignmentChange, 
  showActions = true 
}) => {
  const [hierarchy, setHierarchy] = useState<ProductHierarchyNode | null>(null);
  const [loading, setLoading] = useState(true);
  const [productData, setProductData] = useState<ProductResponse | null>(null);
  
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
            isAssigned: true, // Module sudah di-assign ke product
            canAssign: false, // Module level assignment sudah handled di tempat lain
            children: module.sub_modules?.map((subModule: SubModuleResponse) => ({
              id: subModule.id,
              type: 'submodule',
              name: subModule.name,
              label: subModule.label,
              description: subModule.description || '',
              isActive: subModule.is_active,
              isAssigned: true, // Sub-module inherit dari module
              canAssign: true, // Bisa assign/unassign di level sub-module
              children: subModule.features?.map((feature: FeatureResponse) => ({
                id: feature.id,
                type: 'feature',
                name: feature.name,
                label: feature.label,
                description: feature.description || '',
                isActive: feature.is_active,
                isPremium: feature.is_premium,
                isAssigned: true, // Feature inherit dari sub-module
                canAssign: true, // Bisa assign/unassign di level feature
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
  
  const handleAssignmentChange = async (moduleId: string, subModuleId: string | null, assigned: boolean) => {
    // Implement assignment logic di sini
    console.log(`Assignment change: module ${moduleId}, submodule ${subModuleId} -> ${assigned}`);
    onAssignmentChange?.(moduleId, subModuleId, assigned);
    
    // TODO: Implement actual API calls untuk assignment/unassignment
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
        <CardTitle>Product Hierarchy</CardTitle>
        <CardDescription>
          Manage modules, sub-modules, and features for {productData?.name || 'this product'}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <TreeNode
          node={hierarchy}
          level={0}
          onSelect={onNodeSelect}
          onAssignmentChange={handleAssignmentChange}
          showActions={showActions}
        />
        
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
          </div>
        </div>
      </CardContent>
    </Card>
  );
};