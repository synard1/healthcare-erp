import {
  LayoutGrid, List, Plus, Search, X, MoreHorizontal,
  Edit, Eye, Trash2, Loader2, Settings, Building, Stethoscope,
  Activity, Pill, FlaskConical, Wallet, Users, Package, BarChart,
  Fingerprint, Calculator, Calendar, Shield, Power
} from 'lucide-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { modulesApi, ModuleResponse, ModuleCreate, ModuleUpdate } from '@/api/users';
import { Badge } from '@/components/ui/badge';
import {
  ColumnDef, getCoreRowModel, getFilteredRowModel, getPaginationRowModel,
  getSortedRowModel, PaginationState, SortingState, useReactTable,
} from '@tanstack/react-table';
import {
  Card, CardFooter, CardTable
} from '@/components/ui/card';
import { DataGrid } from '@/components/ui/data-grid';
import { DataGridColumnHeader } from '@/components/ui/data-grid-column-header';
import { DataGridPagination } from '@/components/ui/data-grid-pagination';
import { DataGridTable } from '@/components/ui/data-grid-table';
import { ScrollArea, ScrollBar } from '@/components/ui/scroll-area';
import { ReactNode, useState, useMemo, useEffect } from 'react';
import { Link } from 'react-router';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Dialog, DialogBody, DialogClose, DialogContent, DialogDescription,
  DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';
import { Switch } from '@/components/ui/switch';
import { HexagonBadge } from '@/partials/common/hexagon-badge';
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';

interface BadgeConfig { size: string; badge: ReactNode; fill: string; stroke: string; }
interface IModulesItem { 
  badge: BadgeConfig; 
  title: string; 
  subTitle: string; 
  description: string; 
  groupsCount: string; 
  path: string; 
  id?: string; 
  sub_modules?: any[]; 
  is_active?: boolean; 
  name?: string;
  icon?: string;
  feature_key?: string;
  sort_order?: number;
}
type IModulesItems = Array<IModulesItem>;

// Icon mapping for modules
const iconComponents: Record<string, ReactNode> = {
  dashboard: <LayoutGrid className="text-xl text-blue-500" />,
  users: <Users className="text-xl text-green-500" />,
  roles: <Shield className="text-xl text-red-500" />,
  permissions: <Fingerprint className="text-xl text-purple-500" />,
  hospitals: <Building className="text-xl text-orange-500" />,
  patients: <Stethoscope className="text-xl text-emerald-500" />,
  radiology: <Activity className="text-xl text-indigo-500" />,
  pharmacy: <Pill className="text-xl text-amber-500" />,
  lab: <FlaskConical className="text-xl text-cyan-500" />,
  billing: <Wallet className="text-xl text-orange-500" />,
  appointments: <Calendar className="text-xl text-pink-500" />,
  finance: <Calculator className="text-xl text-teal-500" />,
  hr: <Users className="text-xl text-green-500" />,
  inventory: <Package className="text-xl text-brown-500" />,
  reports: <BarChart className="text-xl text-blue-500" />,
  settings: <Settings className="text-xl text-gray-500" />,
  audit: <Fingerprint className="text-xl text-muted-foreground" />,
};

// Add/Edit Module Dialog
const ModuleFormDialog = ({ open, onOpenChange, module }: {
  open: boolean; 
  onOpenChange: (v: boolean) => void; 
  module?: IModulesItem | null;
}) => {
  const queryClient = useQueryClient();
  const isEdit = !!module;
  
  const [formData, setFormData] = useState({
    name: '',
    label: '',
    description: '',
    icon: '',
    feature_key: '',
    is_active: true,
    sort_order: 0,
  });

  // Sync form data when module changes or dialog opens
  useEffect(() => {
    if (open) {
      if (module) {
        setFormData({
          name: module.name || '',
          label: module.title || '',
          description: module.description || '',
          icon: module.icon || '',
          feature_key: module.feature_key || '',
          is_active: module.is_active !== undefined ? module.is_active : true,
          sort_order: module.sort_order || 0,
        });
      } else {
        // Reset for new module
        setFormData({
          name: '',
          label: '',
          description: '',
          icon: '',
          feature_key: '',
          is_active: true,
          sort_order: 0,
        });
      }
    }
  }, [module, open]);
  
  // Mutation for saving module
  const createMutation = useMutation({
    mutationFn: (data: ModuleCreate) => modulesApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['modules'] });
      onOpenChange(false);
    },
  });
  
  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: ModuleUpdate }) => modulesApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['modules'] });
      onOpenChange(false);
    },
  });
  
  const handleSubmit = async () => {
    if (!formData.name.trim() || !formData.label.trim() || !formData.feature_key.trim()) return;
    
    const moduleData = {
      name: formData.name.trim().toLowerCase(),
      label: formData.label.trim(),
      description: formData.description.trim(),
      icon: formData.icon.trim() || undefined,
      feature_key: formData.feature_key.trim(),
      is_active: formData.is_active,
      sort_order: formData.sort_order,
    };
    
    if (isEdit && module?.id) {
      await updateMutation.mutateAsync({ id: module.id, data: moduleData });
    } else {
      await createMutation.mutateAsync(moduleData as ModuleCreate);
    }
  };
  
  const isSaving = createMutation.isPending || updateMutation.isPending;
  
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit Module' : 'Create New Module'}</DialogTitle>
          <DialogDescription>
            {isEdit
              ? `Update the configuration for "${module?.title}" module.`
              : 'Define a new module with its feature key and settings.'}
          </DialogDescription>
        </DialogHeader>
        <DialogBody className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="moduleName">Module Name *</Label>
              <Input 
                id="moduleName" 
                placeholder="e.g., dashboard" 
                value={formData.name}
                onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              />
            </div>
            
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="moduleLabel">Display Label *</Label>
              <Input 
                id="moduleLabel" 
                placeholder="e.g., Dashboard & Analytics" 
                value={formData.label}
                onChange={(e) => setFormData(prev => ({ ...prev, label: e.target.value }))}
              />
            </div>
            
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="featureKey">Feature Key *</Label>
              <Input 
                id="featureKey" 
                placeholder="e.g., dashboard" 
                value={formData.feature_key}
                onChange={(e) => setFormData(prev => ({ ...prev, feature_key: e.target.value }))}
              />
            </div>
            
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="moduleIcon">Icon Name</Label>
              <Input 
                id="moduleIcon" 
                placeholder="e.g., LayoutGrid" 
                value={formData.icon}
                onChange={(e) => setFormData(prev => ({ ...prev, icon: e.target.value }))}
              />
            </div>
            
            <div className="flex flex-col gap-1.5 md:col-span-2">
              <Label htmlFor="moduleDesc">Description</Label>
              <Textarea 
                id="moduleDesc" 
                placeholder="Describe the module functionality..." 
                rows={3}
                value={formData.description}
                onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              />
            </div>
            
            <div className="flex items-center gap-2">
              <Switch
                checked={formData.is_active}
                onCheckedChange={(checked) => setFormData(prev => ({ ...prev, is_active: checked }))}
              />
              <Label htmlFor="isActive">Active</Label>
            </div>
            
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="sortOrder">Sort Order</Label>
              <Input 
                id="sortOrder" 
                type="number"
                placeholder="0" 
                value={formData.sort_order}
                onChange={(e) => setFormData(prev => ({ ...prev, sort_order: parseInt(e.target.value) || 0 }))}
              />
            </div>
          </div>
        </DialogBody>
        <DialogFooter>
          <DialogClose asChild><Button variant="outline" disabled={isSaving}>Cancel</Button></DialogClose>
          <Button onClick={handleSubmit} disabled={isSaving || !formData.name.trim() || !formData.label.trim() || !formData.feature_key.trim()}>
            {isSaving && <Loader2 className="size-4 mr-2 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Module'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// Delete Module Dialog
const DeleteModuleDialog = ({ open, onOpenChange, module, onConfirm, isDeleting }: {
  open: boolean; onOpenChange: (v: boolean) => void; module: IModulesItem | null;
  onConfirm?: () => void; isDeleting?: boolean;
}) => {
  if (!module) return null;
  
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Delete Module</DialogTitle>
          <DialogDescription>
            Are you sure you want to delete the <strong>{module.title}</strong> module?
          </DialogDescription>
        </DialogHeader>
        <DialogBody>
          <div className="rounded-lg border border-destructive/20 bg-destructive/5 p-4 text-sm text-destructive">
            <strong>Warning:</strong> This will also delete all permission groups and permissions associated with this module.
          </div>
             <div className="mt-4 p-3 rounded-lg bg-muted/50 text-sm">
             <div className="flex items-center justify-between">
               <span className="text-muted-foreground">Permission Groups:</span>
               <span className="font-medium">{module.sub_modules?.length || 0}</span>
             </div>
           </div>
        </DialogBody>
        <DialogFooter>
          <DialogClose asChild><Button variant="outline" disabled={isDeleting}>Cancel</Button></DialogClose>
          <Button 
            variant="destructive" 
            onClick={onConfirm}
            disabled={isDeleting}
          >
            {isDeleting && <Loader2 className="size-4 mr-2 animate-spin" />}
            Delete Module
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// Module Card Component
const ModuleCard = ({ item, onEdit, onDelete, onToggleStatus }: {
  item: IModulesItem;
  onEdit: (item: IModulesItem) => void;
  onDelete: (item: IModulesItem) => void;
  onToggleStatus: (item: IModulesItem) => void;
}) => {
  return (
    <Card className="flex flex-col gap-5 p-5 lg:p-7.5">
      <div className="flex items-center flex-wrap justify-between gap-1">
        <div className="flex items-center gap-2.5">
          <HexagonBadge {...item.badge} />
          <div className="flex flex-col">
            <Link
              to={item.path}
              className="text-base font-medium text-mono hover:text-primary-active mb-px"
            >
              {item.title}
            </Link>
            <span className="text-sm text-secondary-foreground">{item.subTitle}</span>
          </div>
        </div>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" mode="icon">
              <MoreHorizontal />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent className="w-[180px]" side="bottom" align="end">
            <DropdownMenuItem onClick={() => onEdit(item)}>
              <Edit className="size-4" />
              <span>Edit Module</span>
            </DropdownMenuItem>
            <DropdownMenuItem asChild>
               <Link to={`/permission-groups?module=${item.id}`}>
                <Eye className="size-4" />
                <span>View Groups</span>
              </Link>
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => onToggleStatus(item)}>
              <Power className="size-4" />
              <span>{item.is_active ? 'Deactivate Module' : 'Activate Module'}</span>
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem
              className="text-destructive focus:text-destructive"
              onClick={() => onDelete(item)}
            >
              <Trash2 className="size-4" />
              <span>Delete Module</span>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      <p className="text-sm text-secondary-foreground">{item.description}</p>
      <div className="flex items-center justify-between">
        <span className="text-sm text-foreground">{item.groupsCount}</span>
        {!item.is_active && <Badge variant="secondary">Inactive</Badge>}
      </div>
    </Card>
  );
};

// Add New Card Component
const AddNewCard = ({ onClick }: { onClick: () => void }) => (
  <Card
    className="flex flex-col items-center justify-center gap-3 p-5 lg:p-7.5 border-dashed cursor-pointer hover:border-primary/50 hover:bg-primary/5 transition-colors min-h-[180px]"
    onClick={onClick}
  >
    <div className="size-[60px] rounded-full bg-primary/10 flex items-center justify-center">
      <span className="text-xl text-primary font-bold">+</span>
    </div>
    <div className="text-center">
      <div className="text-sm font-medium text-mono">Add New Module</div>
      <div className="text-xs text-secondary-foreground">Define new system modules</div>
    </div>
  </Card>
);

// Main Modules Component
export const Modules = () => {
  const queryClient = useQueryClient();
  const [layout, setLayout] = useState<'grid' | 'table'>('grid');
  const [searchQuery, setSearchQuery] = useState('');
  const [addOpen, setAddOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [selectedModule, setSelectedModule] = useState<IModulesItem | null>(null);

  // Table State
  const [pagination, setPagination] = useState<PaginationState>({ pageIndex: 0, pageSize: 12 });
  const [sorting, setSorting] = useState<SortingState>([]);

  // Fetch modules from API
  const { data: apiModules = [], isLoading } = useQuery({
    queryKey: ['modules'],
    queryFn: () => modulesApi.list(),
  });

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (moduleId: string) => modulesApi.delete(moduleId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['modules'] });
      setDeleteOpen(false);
      setSelectedModule(null);
    },
  });

  // Toggle mutation
  const toggleMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) => modulesApi.update(id, { is_active }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['modules'] });
    },
  });


  // Map API response to UI items
  const items = useMemo<IModulesItems>(() => {
    return apiModules.map((module: ModuleResponse) => {
      const color = module.is_active ? 'blue' : 'gray';
      
      const colorClasses: Record<string, { stroke: string; fill: string }> = {
        blue: { stroke: 'stroke-blue-200 dark:stroke-blue-950', fill: 'fill-blue-50 dark:fill-blue-950/30' },
        green: { stroke: 'stroke-green-200 dark:stroke-green-950', fill: 'fill-green-50 dark:fill-green-950/30' },
        red: { stroke: 'stroke-red-200 dark:stroke-red-950', fill: 'fill-red-50 dark:fill-red-950/30' },
        orange: { stroke: 'stroke-orange-200 dark:stroke-orange-950', fill: 'fill-orange-50 dark:fill-orange-950/30' },
        purple: { stroke: 'stroke-purple-200 dark:stroke-purple-950', fill: 'fill-purple-50 dark:fill-purple-950/30' },
        gray: { stroke: 'stroke-gray-200 dark:stroke-gray-950', fill: 'fill-gray-50 dark:fill-gray-950/30' }
      };

      const selectedColors = colorClasses[color] || colorClasses.blue;

      return {
        id: module.id,
        badge: {
          size: 'size-[44px]',
          badge: iconComponents[module.name] || iconComponents.settings,
          stroke: selectedColors.stroke,
          fill: selectedColors.fill,
        },
        title: module.label,
        subTitle: module.feature_key,
        description: module.description || '',
         groupsCount: `${module.sub_modules?.length || 0} permission groups`,
          path: `/permission-groups?module=${module.id}`,
         is_active: module.is_active,
         sub_modules: module.sub_modules || [],
         name: module.name,
         icon: module.icon || '',
         feature_key: module.feature_key,
         sort_order: module.sort_order,
      };
    });
  }, [apiModules]);

  const filteredItems = useMemo(() => {
    if (!searchQuery) return items;
    const q = searchQuery.toLowerCase();
    return items.filter(i => 
      i.title.toLowerCase().includes(q) || 
      i.subTitle.toLowerCase().includes(q) || 
      i.description.toLowerCase().includes(q)
    );
  }, [searchQuery, items]);

  const handleEdit = (item: IModulesItem) => {
    setSelectedModule(item);
    setEditOpen(true);
  };

  const handleDelete = (item: IModulesItem) => {
    setSelectedModule(item);
    setDeleteOpen(true);
  };

  const handleConfirmDelete = async () => {
    if (selectedModule?.id) {
      await deleteMutation.mutateAsync(selectedModule.id);
    }
  };

  const handleToggleStatus = (item: IModulesItem) => {
    if (item.id) {
      toggleMutation.mutate({ id: item.id, is_active: !item.is_active });
    }
  };

  // Table Columns
  const columns = useMemo<ColumnDef<IModulesItem>[]>(
    () => [
      {
        id: 'title',
        accessorFn: (row) => row.title,
        header: ({ column }) => <DataGridColumnHeader title="Module Name" column={column} />,
        cell: ({ row }) => (
          <div className="flex items-center gap-2.5">
            <HexagonBadge {...row.original.badge} size="size-[32px]" />
            <div className="flex flex-col">
              <span className="font-medium text-mono">{row.original.title}</span>
              <span className="text-xs text-secondary-foreground">{row.original.subTitle}</span>
            </div>
          </div>
        ),
        size: 250,
      },
      {
        id: 'description',
        accessorFn: (row) => row.description,
        header: ({ column }) => <DataGridColumnHeader title="Description" column={column} />,
        cell: ({ row }) => <span className="text-sm text-secondary-foreground line-clamp-1">{row.original.description}</span>,
        size: 400,
      },
       {
         id: 'groups',
         accessorFn: (row) => row.sub_modules?.length || 0,
         header: ({ column }) => <DataGridColumnHeader title="Groups" column={column} />,
         cell: ({ row }) => <Badge variant="outline">{row.original.sub_modules?.length || 0}</Badge>,
         size: 100,
       },
      {
        id: 'status',
        accessorFn: (row) => row.is_active,
        header: ({ column }) => <DataGridColumnHeader title="Status" column={column} />,
        cell: ({ row }) => row.original.is_active ? <Badge>Active</Badge> : <Badge variant="secondary">Inactive</Badge>,
        size: 100,
      },
      {
        id: 'actions',
        header: () => <span className="text-sm font-medium">Actions</span>,
        enableSorting: false,
        cell: ({ row }) => (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                <MoreHorizontal className="size-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => handleEdit(row.original)}>
                <Edit className="size-3.5 mr-2" />
                Edit Module
              </DropdownMenuItem>
              <DropdownMenuItem asChild>
                 <Link to={`/permission-groups?module=${row.original.id}`}>
                  <Eye className="size-3.5 mr-2" />
                  View Groups
                </Link>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={() => handleToggleStatus(row.original)}>
                <Power className="size-3.5 mr-2" />
                {row.original.is_active ? 'Deactivate Module' : 'Activate Module'}
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem className="text-destructive focus:text-destructive" onClick={() => handleDelete(row.original)}>
                <Trash2 className="size-3.5 mr-2" />
                Delete Module
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        ),
        size: 80,
      },
    ],
    []
  );

  const table = useReactTable({
    columns,
    data: filteredItems,
    pageCount: Math.ceil(filteredItems.length / pagination.pageSize),
    state: { pagination, sorting },
    onPaginationChange: setPagination,
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  return (
    <>
      <div className="flex flex-col gap-5 lg:gap-7.5">
        {/* Layout Switcher & Header */}
        <div className="flex items-center justify-between flex-wrap gap-4 mb-2">
          <div className="flex items-center gap-2.5">
            <div className="relative">
              <Search className="size-4 text-muted-foreground absolute start-3 top-1/2 -translate-y-1/2" />
              <Input
                placeholder="Search modules..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-64 ps-9"
              />
              {searchQuery && (
                <button
                  className="absolute end-3 top-1/2 -translate-y-1/2"
                  onClick={() => setSearchQuery('')}
                >
                  <X className="size-3.5 text-muted-foreground" />
                </button>
              )}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <div className="flex border rounded-lg p-1 bg-muted/30">
              <Button 
                variant={layout === 'grid' ? 'secondary' : 'ghost'} 
                size="sm" 
                className="size-8 p-0" 
                onClick={() => setLayout('grid')}
              >
                <LayoutGrid className="size-4" />
              </Button>
              <Button 
                variant={layout === 'table' ? 'secondary' : 'ghost'} 
                size="sm" 
                className="size-8 p-0" 
                onClick={() => setLayout('table')}
              >
                <List className="size-4" />
              </Button>
            </div>
            <Button size="sm" onClick={() => setAddOpen(true)}>
              <Plus className="size-4" />
              Add Module
            </Button>
          </div>
        </div>

        {isLoading ? (
          <div className="flex flex-col items-center justify-center min-h-[400px] gap-3">
            <Loader2 className="size-10 text-primary animate-spin" />
            <span className="text-sm text-muted-foreground">Loading modules from API...</span>
          </div>
        ) : layout === 'grid' ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-5 lg:gap-7.5">
            {filteredItems.map((item, index) => (
              <ModuleCard key={index} item={item} onEdit={handleEdit} onDelete={handleDelete} onToggleStatus={handleToggleStatus} />
            ))}
            <AddNewCard onClick={() => setAddOpen(true)} />
          </div>
        ) : (
          <DataGrid table={table} recordCount={filteredItems.length}>
            <Card>
              <CardTable>
                <ScrollArea>
                  <DataGridTable />
                  <ScrollBar orientation="horizontal" />
                </ScrollArea>
              </CardTable>
              <CardFooter>
                <DataGridPagination />
              </CardFooter>
            </Card>
          </DataGrid>
        )}
      </div>

      <ModuleFormDialog open={addOpen} onOpenChange={setAddOpen} />
      <ModuleFormDialog open={editOpen} onOpenChange={setEditOpen} module={selectedModule || undefined} />
      <DeleteModuleDialog 
        open={deleteOpen} 
        onOpenChange={setDeleteOpen} 
        module={selectedModule}
        onConfirm={handleConfirmDelete}
        isDeleting={deleteMutation.isPending}
      />
    </>
  );
};