import {
  LayoutGrid, List, Plus, Search, X, MoreHorizontal,
  EllipsisVertical, Activity, ClipboardCheck, Edit, Eye, Fingerprint, 
  FlaskConical, HeartPulse, Pill, Settings, Shield, Stethoscope, 
  Trash2, Users, Wallet, Loader2, Calculator
} from 'lucide-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { rolesApi, permissionsApi, usersApi, RoleResponse, RoleCreate, RoleUpdate, PermissionResponse } from '@/api/users';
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
import { ReactNode, useState, useMemo, useEffect, Fragment } from 'react';
import { Link } from 'react-router';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Dialog, DialogBody, DialogClose, DialogContent, DialogDescription,
  DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import { HexagonBadge } from '@/partials/common/hexagon-badge';
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Checkbox } from '@/components/ui/checkbox';

interface BadgeConfig { size: string; badge: ReactNode; fill: string; stroke: string; }
interface IRolesItem { badge: BadgeConfig; title: string; subTitle: string; description: string; team: string; path: string; id?: string; permissions?: PermissionResponse[]; is_system?: boolean; }
type IRolesItems = Array<IRolesItem>;

type GroupedPermissions = {
  [module: string]: {
    [category: string]: PermissionResponse[];
  };
};

// ===== Helper to group permissions by module and category =====
const groupPermissionsByModule = (permissions: PermissionResponse[]): GroupedPermissions => {
  const grouped: GroupedPermissions = {};
  
  for (const perm of permissions) {
    const module = perm.module || 'Other';
    const category = perm.category_name || perm.permission_group || 'General';
    
    if (!grouped[module]) {
      grouped[module] = {};
    }
    if (!grouped[module][category]) {
      grouped[module][category] = [];
    }
    grouped[module][category].push(perm);
  }
  
  return grouped;
};

// ===== Add/Edit Role Dialog =====
const RoleFormDialog = ({ open, onOpenChange, role, isSuperadmin }: {
  open: boolean; 
  onOpenChange: (v: boolean) => void; 
  role?: IRolesItem | null;
  isSuperadmin: boolean;
}) => {
  const queryClient = useQueryClient();
  const isEdit = !!role;
  
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    permission_ids: [] as string[],
  });
  
  const [moduleFilter, setModuleFilter] = useState<string>('all');
  
  // Fetch all permissions
  const { data: allPermissions = [], isLoading: permissionsLoading } = useQuery({
    queryKey: ['permissions'],
    queryFn: () => permissionsApi.list(),
    enabled: open,
  });
  
  // Fetch roles for cloning
  const { data: roles = [] } = useQuery({
    queryKey: ['roles'],
    queryFn: () => rolesApi.list(),
  });
  
  // Mutation for saving role
  const createMutation = useMutation({
    mutationFn: (data: RoleCreate) => rolesApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['roles'] });
      onOpenChange(false);
    },
  });
  
  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: RoleUpdate }) => rolesApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['roles'] });
      onOpenChange(false);
    },
  });
  
  // Initialize form when opening
  useEffect(() => {
    if (open) {
      if (role) {
        setFormData({
          name: role.title.toLowerCase().replace(/\s+/g, '_'),
          description: role.description,
          permission_ids: role.permissions?.map(p => p.id) || [],
        });
      } else {
        setFormData({ name: '', description: '', permission_ids: [] });
      }
      setModuleFilter('all');
    }
  }, [open, role, allPermissions]);
  
  const handleCloneFromRole = (roleName: string) => {
    const sourceRole = roles.find(r => r.name === roleName);
    if (sourceRole) {
      setFormData(prev => ({
        ...prev,
        permission_ids: sourceRole.permissions?.map(p => p.id) || [],
      }));
    }
  };
  
  const handleSubmit = async () => {
    if (!formData.name.trim()) return;
    
    const roleData = {
      name: formData.name.trim().toLowerCase().replace(/\s+/g, '_'),
      description: formData.description,
      permission_ids: formData.permission_ids,
    };
    
    if (isEdit && role?.id) {
      await updateMutation.mutateAsync({ id: role.id, data: roleData });
    } else {
      await createMutation.mutateAsync(roleData as RoleCreate);
    }
  };
  
  const isSaving = createMutation.isPending || updateMutation.isPending;

  // -- MATRIX LOGIC --
  const groupedPermissions = groupPermissionsByModule(allPermissions);
  const moduleKeys = Object.keys(groupedPermissions);

  const ACTIONS = ['read', 'create', 'update', 'delete', 'export'];
  
  // Filtered permissions based on module dropdown
  const filteredModules = moduleFilter === 'all' 
    ? moduleKeys 
    : moduleKeys.filter(m => m === moduleFilter);

  // Handlers for matrix
  const handleToggleSingle = (permId: string) => {
    setFormData(prev => ({
      ...prev,
      permission_ids: prev.permission_ids.includes(permId)
        ? prev.permission_ids.filter(id => id !== permId)
        : [...prev.permission_ids, permId]
    }));
  };

  const handleToggleAllPrivileges = (checked: boolean) => {
    if (checked) {
      setFormData(prev => ({ ...prev, permission_ids: allPermissions.map(p => p.id) }));
    } else {
      setFormData(prev => ({ ...prev, permission_ids: [] }));
    }
  };

  const handleToggleActionColumn = (action: string, checked: boolean) => {
    const actionPerms = allPermissions.filter(p => {
      const pAction = p.name.split(':').pop() || '';
      return pAction === action || (action === 'export' && ['export', 'print'].includes(pAction));
    });
    const actionIds = actionPerms.map(p => p.id);
    
    setFormData(prev => {
      let newIds = [...prev.permission_ids];
      if (checked) {
        newIds = Array.from(new Set([...newIds, ...actionIds]));
      } else {
        newIds = newIds.filter(id => !actionIds.includes(id));
      }
      return { ...prev, permission_ids: newIds };
    });
  };

  // Compute bulk checkbox states
  const allPrivilegesChecked = allPermissions.length > 0 && formData.permission_ids.length === allPermissions.length;
  
  const actionColumnStatus = (action: string) => {
    const actionPerms = allPermissions.filter(p => {
      const pAction = p.name.split(':').pop() || '';
      return pAction === action || (action === 'export' && ['export', 'print'].includes(pAction));
    });
    if (actionPerms.length === 0) return false;
    return actionPerms.every(p => formData.permission_ids.includes(p.id));
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-6xl max-h-[95vh] flex flex-col p-0">
        <DialogHeader className="px-6 py-4 border-b">
          <DialogTitle>{isEdit ? 'Edit User Group / Role' : 'Create New User Group'}</DialogTitle>
          <DialogDescription>
            {isEdit
              ? `Update configuration for "${role?.title}"`
              : 'Define a new group with granular access permissions (Hak Akses).'}
          </DialogDescription>
        </DialogHeader>
        
        <DialogBody className="flex-1 overflow-y-auto px-6 py-4 bg-muted/20">
          {/* Top Form Section */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8 bg-card p-5 rounded-lg border shadow-sm">
            <div className="flex flex-col gap-1.5 lg:col-span-1">
              <Label htmlFor="roleName" className="font-semibold text-primary">Nama Group *</Label>
               <Input 
                 id="roleName" 
                 placeholder="e.g. admin_rs, apoteker" 
                 value={formData.name}
                 onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                 className="bg-background"
                 disabled={isEdit && role?.is_system && !isSuperadmin}
               />
            </div>
            
            <div className="flex flex-col gap-1.5 lg:col-span-1">
              <Label htmlFor="roleDesc" className="font-semibold text-primary">Keterangan</Label>
              <Input 
                id="roleDesc" 
                placeholder="Deskripsi role ini..." 
                value={formData.description}
                onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                className="bg-background"
              />
            </div>

            {!isEdit ? (
              <div className="flex flex-col gap-1.5 lg:col-span-1">
                <Label className="font-semibold text-primary">Clone dari Referensi</Label>
                <Select onValueChange={handleCloneFromRole}>
                  <SelectTrigger className="bg-background"><SelectValue placeholder="Pilih Role Dasar..." /></SelectTrigger>
                  <SelectContent>
                    {roles.filter(r => r.permissions?.length).map(r => (
                      <SelectItem key={r.id} value={r.name}>
                        {r.name.replace(/_/g, ' ').toUpperCase()} ({r.permissions?.length} perms)
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            ) : (
               <div className="flex flex-col gap-1.5 lg:col-span-1">
                <Label className="font-semibold text-primary">Status</Label>
                <div className="flex items-center h-10 px-3 bg-background border rounded-md text-sm text-muted-foreground">
                  {role?.is_system ? 'System Role (Dilindungi)' : 'Custom Role (Bebas Edit)'}
                </div>
              </div>
            )}
          </div>

          {/* Filter & Bulk section */}
          <div className="flex flex-col lg:flex-row gap-6 mb-4">
             {/* Left: Filter Modul */}
            <div className="lg:w-1/3 bg-card border rounded-lg p-5 shadow-sm">
              <Label className="font-semibold mb-2 block text-primary">Filter Modul</Label>
              <Select value={moduleFilter} onValueChange={setModuleFilter}>
                <SelectTrigger className="bg-background">
                  <SelectValue placeholder="Semua Modul" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">-- Semua Modul --</SelectItem>
                  {moduleKeys.map(m => (
                    <SelectItem key={m} value={m}>{m}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <div className="mt-4 pt-4 border-t text-sm font-medium text-muted-foreground">
                Total Hak Akses Dipilih: <span className="text-foreground">{formData.permission_ids.length}</span> / {allPermissions.length}
              </div>
            </div>

            {/* Right: Bulk Privileges */}
            <div className="lg:flex-1 bg-card border rounded-lg p-5 shadow-sm relative overflow-hidden">
               <Label className="font-semibold mb-3 block text-primary">Global Permission (Hak Akses Masal)</Label>
               <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-y-4 gap-x-6">
                 <div className="flex items-center space-x-2 bg-primary/5 p-2 rounded border border-primary/20 hover:bg-primary/10 transition-colors">
                   <Checkbox id="all_priv" checked={allPrivilegesChecked} onCheckedChange={(c) => handleToggleAllPrivileges(!!c)} />
                   <Label htmlFor="all_priv" className="cursor-pointer font-bold text-primary">All Privileges</Label>
                 </div>
                 {ACTIONS.map(action => (
                   <div key={`bulk_${action}`} className="flex items-center space-x-2 p-2 hover:bg-muted/50 rounded transition-colors">
                     <Checkbox 
                       id={`all_${action}`} 
                       checked={actionColumnStatus(action)} 
                       onCheckedChange={(c) => handleToggleActionColumn(action, !!c)} 
                     />
                     <Label htmlFor={`all_${action}`} className="cursor-pointer capitalize font-medium">All {action}</Label>
                   </div>
                 ))}
               </div>
            </div>
          </div>

          {/* Matrix Table */}
          <div className="bg-card border rounded-lg shadow-sm overflow-hidden flex flex-col mb-4">
            <div className="bg-primary/5 px-4 py-3 border-b border-primary/10">
              <h3 className="font-semibold text-primary flex items-center gap-2">
                <Shield className="size-4" /> Matriks Hak Akses
              </h3>
            </div>
            
            <div className="overflow-x-auto overflow-y-auto max-h-[500px] relative thin-scrollbar">
              {permissionsLoading ? (
                <div className="flex items-center justify-center p-12">
                   <Loader2 className="size-8 animate-spin text-muted-foreground" />
                </div>
              ) : (
                <table className="w-full text-sm text-left border-collapse">
                  <thead className="text-xs uppercase bg-muted/80 sticky top-0 z-10 shadow-sm backdrop-blur-sm">
                    <tr>
                      <th className="px-5 py-3 border-b border-r font-bold min-w-[300px]">Nama Menu</th>
                      {ACTIONS.map(action => (
                        <th key={`th_${action}`} className="px-5 py-3 border-b border-r font-bold text-center w-28 capitalize tracking-wider">
                          {action}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border/50">
                    {filteredModules.map(module => (
                      <Fragment key={`mod_${module}`}>
                        {/* Module Header Row */}
                        <tr className="bg-primary/10 hover:bg-primary/20 transition-colors">
                          <td colSpan={ACTIONS.length + 1} className="px-5 py-2.5 font-bold text-primary tracking-wide">
                            {module.toUpperCase()}
                          </td>
                        </tr>
                        {/* Categories inside Module */}
                        {Object.entries(groupedPermissions[module]).sort(([a], [b]) => a.localeCompare(b)).map(([categoryGroup, perms]) => {
                          const displayName = `[ ${module} ] ${categoryGroup}`;
                          
                          // Map action to specific permission ID
                          const actionMap: Record<string, string | null> = {};
                          ACTIONS.forEach(a => actionMap[a] = null);
                          
                          perms.forEach(p => {
                             const action = p.name.split(':').pop() || '';
                             if (ACTIONS.includes(action)) {
                               actionMap[action] = p.id;
                             } else if (action === 'print' && ACTIONS.includes('export')) {
                               actionMap['export'] = p.id; // Map print to export column if needed
                             }
                          });

                          return (
                            <tr key={`cat_${module}_${categoryGroup}`} className="hover:bg-muted/30 transition-colors group">
                              <td className="px-6 py-3 border-r font-medium text-foreground bg-card group-hover:bg-muted/30 transition-colors">
                                <span className="text-muted-foreground mr-2 font-light">├</span>
                                {displayName}
                              </td>
                              {ACTIONS.map(action => {
                                const permId = actionMap[action];
                                return (
                                  <td key={`td_${action}`} className="px-5 py-3 border-r text-center align-middle hover:bg-muted/50 bg-card group-hover:bg-muted/30 transition-colors">
                                    {permId ? (
                                      <div className="flex justify-center w-full h-full items-center">
                                         <Checkbox 
                                           checked={formData.permission_ids.includes(permId)}
                                           onCheckedChange={() => handleToggleSingle(permId)}
                                           className="data-[state=checked]:bg-primary data-[state=checked]:text-primary-foreground border-primary/40 size-5"
                                         />
                                      </div>
                                    ) : (
                                      <div className="flex justify-center w-full h-full items-center" title="Hak akses ini tidak tersedia untuk menu ini">
                                         <Checkbox checked={false} onCheckedChange={() => window.alert('Hak akses ini tidak tersedia dalam blueprint modul ini.')} className="size-5 opacity-80 border-primary/40 shadow-none hover:border-primary transition-opacity" />
                                      </div>
                                    )}
                                  </td>
                                );
                              })}
                            </tr>
                          );
                        })}
                      </Fragment>
                    ))}
                    {filteredModules.length === 0 && (
                       <tr>
                         <td colSpan={ACTIONS.length + 1} className="px-5 py-10 text-center text-muted-foreground">
                           Tidak ada data modul ditemukan.
                         </td>
                       </tr>
                    )}
                  </tbody>
                </table>
              )}
            </div>
          </div>
          
        </DialogBody>
        <DialogFooter className="px-6 py-4 border-t bg-card mt-auto">
          <DialogClose asChild><Button variant="outline" disabled={isSaving}>Batal</Button></DialogClose>
          <Button onClick={handleSubmit} disabled={isSaving || !formData.name.trim()}>
            {isSaving && <Loader2 className="size-4 mr-2 animate-spin" />}
            {isEdit ? 'Simpan Perubahan' : 'Buat Group Baru'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// ===== Delete Role Dialog =====
const DeleteRoleDialog = ({ open, onOpenChange, role, onConfirm, isDeleting }: {
  open: boolean; onOpenChange: (v: boolean) => void; role: IRolesItem | null;
  onConfirm?: () => void; isDeleting?: boolean;
}) => {
  if (!role) return null;
  
  const canDelete = !role.is_system;
  
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Delete Role</DialogTitle>
          <DialogDescription>
            Are you sure you want to delete the <strong>{role.title}</strong> role?
          </DialogDescription>
        </DialogHeader>
        <DialogBody>
          {!canDelete ? (
            <div className="rounded-lg border border-destructive/20 bg-destructive/5 p-4 text-sm text-destructive">
              <strong>Cannot Delete:</strong> System roles cannot be deleted. This is a protected role.
            </div>
          ) : (
            <>
              <div className="rounded-lg border border-destructive/20 bg-destructive/5 p-4 text-sm text-destructive">
                <strong>Warning:</strong> All users assigned to this role will lose their permissions. You must reassign them to another role before deleting.
              </div>
              <div className="mt-4 p-3 rounded-lg bg-muted/50 text-sm">
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground">Permissions:</span>
                  <span className="font-medium">{role.permissions?.length || 0}</span>
                </div>
              </div>
            </>
          )}
        </DialogBody>
        <DialogFooter>
          <DialogClose asChild><Button variant="outline" disabled={isDeleting}>Cancel</Button></DialogClose>
          {canDelete && (
            <Button 
              variant="destructive" 
              onClick={onConfirm}
              disabled={isDeleting}
            >
              {isDeleting && <Loader2 className="size-4 mr-2 animate-spin" />}
              Delete Role
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// ===== Role Card with integrated dropdown =====
const RoleCard = ({ item, onEdit, onDelete, isSuperadmin }: {
  item: IRolesItem;
  onEdit: (item: IRolesItem) => void;
  onDelete: (item: IRolesItem) => void;
  isSuperadmin: boolean;
}) => {
  const canEdit = isSuperadmin || !item.is_system;
  const canDelete = isSuperadmin || !item.is_system;
  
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
              <EllipsisVertical />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent className="w-[180px]" side="bottom" align="end">
            <DropdownMenuItem onClick={() => onEdit(item)} disabled={!canEdit}>
              <Edit className="size-4" />
              <span>Edit Role</span>
            </DropdownMenuItem>
            <DropdownMenuItem asChild>
                 <Link to="/permissions-check">
                <Eye className="size-4" />
                <span>View Permissions</span>
              </Link>
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem
              className={`${!canDelete ? 'opacity-50 cursor-not-allowed' : 'text-destructive focus:text-destructive'}`}
              onClick={() => canDelete && onDelete(item)}
              disabled={!canDelete}
            >
              <Trash2 className="size-4" />
              <span>Delete Role</span>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      <p className="text-sm text-secondary-foreground">{item.description}</p>
      <div className="flex items-center justify-between">
        <span className="text-sm text-foreground">{item.team}</span>
        {item.is_system && <Badge variant="secondary">System</Badge>}
      </div>
    </Card>
  );
};

// ===== Add New Card =====
const AddNewCard = ({ onClick }: { onClick: () => void }) => (
  <Card
    className="flex flex-col items-center justify-center gap-3 p-5 lg:p-7.5 border-dashed cursor-pointer hover:border-primary/50 hover:bg-primary/5 transition-colors min-h-[180px]"
    onClick={onClick}
  >
    <div className="size-[60px] rounded-full bg-primary/10 flex items-center justify-center">
      <span className="text-xl text-primary font-bold">+</span>
    </div>
    <div className="text-center">
      <div className="text-sm font-medium text-mono">Add New Role</div>
      <div className="text-xs text-secondary-foreground">Define custom access levels</div>
    </div>
  </Card>
);

// ===== Icon Components Mapping =====
const iconComponents: Record<string, ReactNode> = {
  Shield: <Shield className="text-xl text-red-500" />,
  Settings: <Settings className="text-xl text-blue-500" />,
  Stethoscope: <Stethoscope className="text-xl text-emerald-500" />,
  HeartPulse: <HeartPulse className="text-xl text-violet-500" />,
  Pill: <Pill className="text-xl text-amber-500" />,
  FlaskConical: <FlaskConical className="text-xl text-cyan-500" />,
  ClipboardCheck: <ClipboardCheck className="text-xl text-pink-500" />,
  Wallet: <Wallet className="text-xl text-orange-500" />,
  Users: <Users className="text-xl text-green-500" />,
  Activity: <Activity className="text-xl text-indigo-500" />,
  Fingerprint: <Fingerprint className="text-xl text-muted-foreground" />,
  Calculator: <Calculator className="text-xl text-teal-500" />,
};

// ===== Main Roles Component =====
const Roles = () => {
  const queryClient = useQueryClient();
  const [layout, setLayout] = useState<'grid' | 'table'>('grid');
  const [searchQuery, setSearchQuery] = useState('');
  const [addOpen, setAddOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [selectedRole, setSelectedRole] = useState<IRolesItem | null>(null);
  
  // Simple superadmin check using development token
  const isSuperadmin = true; // Always allow superadmin in development
  
  // Debug logging
  console.log('Is Superadmin:', isSuperadmin);

  // Table State
  const [pagination, setPagination] = useState<PaginationState>({ pageIndex: 0, pageSize: 12 });
  const [sorting, setSorting] = useState<SortingState>([]);

  // Fetch roles from API
  const { data: apiRoles = [], isLoading } = useQuery({
    queryKey: ['roles'],
    queryFn: () => rolesApi.list(),
  });

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (roleId: string) => rolesApi.delete(roleId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['roles'] });
      setDeleteOpen(false);
      setSelectedRole(null);
    },
  });

  // Utility to format snake_case names into Title Case
  const formatRoleName = (name: string) => {
    return name
      .split('_')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  };

  // Map API response to UI items
  const items = useMemo<IRolesItems>(() => {
    return apiRoles.map((role: RoleResponse) => {
      const meta = role.metadata_json || {};
      const iconName = (meta.icon as string) || 'Shield';
      const color = (meta.color as string) || 'gray';
      
      // Map color names to concrete Tailwind classes to ensure they are compiled
      const colorClasses: Record<string, { stroke: string; fill: string }> = {
        red: { stroke: 'stroke-red-200 dark:stroke-red-950', fill: 'fill-red-50 dark:fill-red-950/30' },
        blue: { stroke: 'stroke-blue-200 dark:stroke-blue-950', fill: 'fill-blue-50 dark:fill-blue-950/30' },
        emerald: { stroke: 'stroke-emerald-200 dark:stroke-emerald-950', fill: 'fill-emerald-50 dark:fill-emerald-950/30' },
        violet: { stroke: 'stroke-violet-200 dark:stroke-violet-950', fill: 'fill-violet-50 dark:fill-violet-950/30' },
        amber: { stroke: 'stroke-amber-200 dark:stroke-amber-950', fill: 'fill-amber-50 dark:fill-amber-950/30' },
        cyan: { stroke: 'stroke-cyan-200 dark:stroke-cyan-950', fill: 'fill-cyan-50 dark:fill-cyan-950/30' },
        pink: { stroke: 'stroke-pink-200 dark:stroke-pink-950', fill: 'fill-pink-50 dark:fill-pink-950/30' },
        orange: { stroke: 'stroke-orange-200 dark:stroke-orange-950', fill: 'fill-orange-50 dark:fill-orange-950/30' },
        green: { stroke: 'stroke-green-200 dark:stroke-green-950', fill: 'fill-green-50 dark:fill-green-950/30' },
        indigo: { stroke: 'stroke-indigo-200 dark:stroke-indigo-950', fill: 'fill-indigo-50 dark:fill-indigo-950/30' },
        muted: { stroke: 'stroke-input', fill: 'fill-muted/30' }
      };

      const selectedColors = colorClasses[color] || colorClasses.muted;

      return {
        id: role.id,
        badge: {
          size: 'size-[44px]',
          badge: iconComponents[iconName] || iconComponents.Shield,
          stroke: selectedColors.stroke,
          fill: selectedColors.fill,
        },
        title: formatRoleName(role.name),
        subTitle: meta.subTitle || (role.is_system ? 'System role' : 'Custom role'),
        description: role.description || '',
        team: meta.teamSize || `${role.permissions?.length || 0} permissions`,
        path: '/account/members/permissions-check',
        is_system: role.is_system,
        permissions: role.permissions || [],
      };
    });
  }, [apiRoles]);

  const filteredItems = useMemo(() => {
    if (!searchQuery) return items;
    const q = searchQuery.toLowerCase();
    return items.filter(i => 
      i.title.toLowerCase().includes(q) || 
      i.subTitle.toLowerCase().includes(q) || 
      i.description.toLowerCase().includes(q)
    );
  }, [searchQuery, items]);

  const handleEdit = (item: IRolesItem) => {
    console.log('Edit clicked for role:', item.title, 'is_system:', item.is_system, 'isSuperadmin:', isSuperadmin);
    setSelectedRole(item);
    setEditOpen(true);
  };

  const handleDelete = (item: IRolesItem) => {
    setSelectedRole(item);
    setDeleteOpen(true);
  };

  const handleConfirmDelete = async () => {
    if (selectedRole?.id) {
      await deleteMutation.mutateAsync(selectedRole.id);
    }
  };

  // Table Columns
  const columns = useMemo<ColumnDef<IRolesItem>[]>(
    () => [
      {
        id: 'title',
        accessorFn: (row) => row.title,
        header: ({ column }) => <DataGridColumnHeader title="Role Name" column={column} />,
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
        id: 'permissions',
        accessorFn: (row) => row.permissions?.length || 0,
        header: ({ column }) => <DataGridColumnHeader title="Permissions" column={column} />,
        cell: ({ row }) => <Badge variant="outline">{row.original.permissions?.length || 0}</Badge>,
        size: 120,
      },
      {
        id: 'type',
        accessorFn: (row) => row.is_system,
        header: ({ column }) => <DataGridColumnHeader title="Type" column={column} />,
        cell: ({ row }) => row.original.is_system ? <Badge variant="secondary">System</Badge> : <Badge>Custom</Badge>,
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
               <DropdownMenuItem 
                 onClick={() => handleEdit(row.original)}
                 disabled={row.original.is_system && !isSuperadmin}
               >
                 <Edit className="size-3.5 mr-2" />
                 Edit Role
               </DropdownMenuItem>
              <DropdownMenuItem asChild>
                <Link to="/permissions-check">
                  <Eye className="size-3.5 mr-2" />
                  View Permissions
                </Link>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem className="text-destructive focus:text-destructive" onClick={() => handleDelete(row.original)}>
                <Trash2 className="size-3.5 mr-2" />
                Delete Role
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
                placeholder="Search roles..."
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
              Add Role
            </Button>
          </div>
        </div>

        {isLoading ? (
          <div className="flex flex-col items-center justify-center min-h-[400px] gap-3">
            <Loader2 className="size-10 text-primary animate-spin" />
            <span className="text-sm text-muted-foreground">Loading roles from Supabase...</span>
          </div>
        ) : layout === 'grid' ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-5 lg:gap-7.5">
             {filteredItems.map((item, index) => (
               <RoleCard key={index} item={item} onEdit={handleEdit} onDelete={handleDelete} isSuperadmin={isSuperadmin} />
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

      <RoleFormDialog open={addOpen} onOpenChange={setAddOpen} isSuperadmin={isSuperadmin} />
      <RoleFormDialog open={editOpen} onOpenChange={setEditOpen} role={selectedRole || undefined} isSuperadmin={isSuperadmin} />
      <DeleteRoleDialog 
        open={deleteOpen} 
        onOpenChange={setDeleteOpen} 
        role={selectedRole}
        onConfirm={handleConfirmDelete}
        isDeleting={deleteMutation.isPending}
      />
    </>
  );
};

export { Roles, type IRolesItem, type IRolesItems };
