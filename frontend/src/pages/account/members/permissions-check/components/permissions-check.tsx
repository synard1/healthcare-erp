import React, { useState, useMemo, useRef, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import {
  Card, CardContent, CardFooter, CardHeader, CardTitle,
} from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Dialog, DialogBody, DialogClose, DialogContent, DialogDescription,
  DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { rolesApi, permissionsApi } from '@/api/users';
import { 
  PERMISSIONS, 
  type PermissionModule 
} from '@/config/permissions';
import { 
  Loader2, 
  ChevronDown, 
  ChevronRight, 
  Shield,
  Settings,
  Stethoscope,
  Pill,
  TestTube,
  Activity,
  Wallet,
  Users,
  FileText,
  Package,
  Calendar,
  DollarSign,
  Building,
  LayoutDashboard,
  ScrollText
} from 'lucide-react';

interface PermissionGroupItem {
  key: string;
  label: string;
  permissions: string[];
}

interface PermissionModuleItem {
  module: PermissionModule;
  label: string;
  category: string;
  groups: PermissionGroupItem[];
}

const moduleIcons: Record<string, React.ElementType> = {
  'Dashboard & Analytics': LayoutDashboard,
  'User Management': Users,
  'Role Management': Shield,
  'Permission Management': Shield,
  'Hospital / Tenant Management': Building,
  'Patient Records (EMR)': Stethoscope,
  'Radiology (RIS/PACS)': Activity,
  'Pharmacy': Pill,
  'Laboratory': TestTube,
  'Billing': DollarSign,
  'Appointments': Calendar,
  'Finance': Wallet,
  'Human Resources': Users,
  'Inventory': Package,
  'Reports': FileText,
  'Settings': Settings,
  'Audit Logs': ScrollText,
};

const categoryColors: Record<string, string> = {
  System: 'text-blue-600 bg-blue-50 dark:text-blue-400 dark:bg-blue-950/40',
  Administration: 'text-purple-600 bg-purple-50 dark:text-purple-400 dark:bg-purple-950/40',
  Clinical: 'text-emerald-600 bg-emerald-50 dark:text-emerald-400 dark:bg-emerald-950/40',
  Operational: 'text-amber-600 bg-amber-50 dark:text-amber-400 dark:bg-amber-950/40',
  Finance: 'text-orange-600 bg-orange-50 dark:text-orange-400 dark:bg-orange-950/40',
};

const AddPermissionDialog = ({ open, onOpenChange }: { open: boolean; onOpenChange: (v: boolean) => void }) => (
  <Dialog open={open} onOpenChange={onOpenChange}>
    <DialogContent className="max-w-lg">
      <DialogHeader>
        <DialogTitle>Add Custom Permission</DialogTitle>
        <DialogDescription>Create a new hierarchical permission.</DialogDescription>
      </DialogHeader>
      <DialogBody>
        <div className="space-y-4">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="permModule">Module *</Label>
            <Input id="permModule" placeholder="e.g., billing" />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="permGroup">Group *</Label>
            <Input id="permGroup" placeholder="e.g., refunds" />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="permActions">Actions (comma separated) *</Label>
            <Input id="permActions" placeholder="e.g., read, create, approve" />
            <span className="text-xs text-muted-foreground">
              Available: read, create, update, delete, export, print, send, approve, reject, process, refund, cancel, view, manage
            </span>
          </div>
        </div>
      </DialogBody>
      <DialogFooter>
        <DialogClose asChild><Button variant="outline">Cancel</Button></DialogClose>
        <Button>Create Permission</Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
);

const PermissionsCheck = () => {
  const [selectedRole, setSelectedRole] = useState<string | undefined>(undefined);
  const [addOpen, setAddOpen] = useState(false);
  const [expandedModules, setExpandedModules] = useState<Set<string>>(new Set());
  const [selectedPermissions, setSelectedPermissions] = useState<Set<string>>(new Set());
  const [hasChanges, setHasChanges] = useState(false);
  const roleJustSelected = useRef(false);
  const queryClient = useQueryClient();

  const { data: roles = [], isLoading: rolesLoading } = useQuery({
    queryKey: ['roles'],
    queryFn: () => rolesApi.list(),
  });

  const { data: allPermissions = [], isLoading: permsLoading } = useQuery({
    queryKey: ['permissions'],
    queryFn: () => permissionsApi.list(),
  });

  const allPermissionSet = useMemo(() => {
    return new Set(allPermissions.map(p => p.name));
  }, [allPermissions]);

  const data: PermissionModuleItem[] = useMemo(() => {
    const modules: Record<string, PermissionModuleItem> = {};
    
    Object.entries(PERMISSIONS).forEach(([moduleKey, config]) => {
      modules[config.label] = {
        module: moduleKey as PermissionModule,
        label: config.label,
        category: config.description,
        groups: config.groups.map(g => ({
          key: g.key,
          label: g.label,
          permissions: g.actions.map(a => `${moduleKey}:${g.key}:${a}`),
        })),
      };
    });
    
    Object.values(modules).forEach(mod => {
      mod.groups.forEach(group => {
        group.permissions = group.permissions.filter(perm => allPermissionSet.has(perm));
      });
    });
    
    return Object.values(modules).filter(m => m.groups.length > 0);
  }, [allPermissionSet]);

  const handleRoleChange = (roleId: string) => {
    setSelectedRole(roleId || undefined);
    roleJustSelected.current = true;
  };

  // Load role-specific permissions when a role is selected
  const { data: rolePermissions = [], isLoading: rolePermsLoading } = useQuery({
    queryKey: ['role-permissions', selectedRole],
    queryFn: () => rolesApi.getPermissions(selectedRole!),
    enabled: !!selectedRole,
  });

  // Update selectedPermissions when role permissions load
  useEffect(() => {
    if (selectedRole && rolePermissions.length >= 0 && !rolePermsLoading) {
      setSelectedPermissions(new Set(rolePermissions.map(p => p.name)));
      setHasChanges(false);
    }
  }, [selectedRole, rolePermissions, rolePermsLoading]);

  // Save mutation
  const saveMutation = useMutation({
    mutationFn: async () => {
      if (!selectedRole) return;
      // Find permission IDs for selected permission names
      const selectedIds = allPermissions
        .filter(p => selectedPermissions.has(p.name))
        .map(p => p.id);
      return rolesApi.assignPermissions(selectedRole, selectedIds);
    },
    onSuccess: () => {
      setHasChanges(false);
      queryClient.invalidateQueries({ queryKey: ['role-permissions', selectedRole] });
      queryClient.invalidateQueries({ queryKey: ['roles'] });
    },
  });

  const toggleModule = (moduleLabel: string) => {
    const newExpanded = new Set(expandedModules);
    if (newExpanded.has(moduleLabel)) {
      newExpanded.delete(moduleLabel);
    } else {
      newExpanded.add(moduleLabel);
    }
    setExpandedModules(newExpanded);
  };

  const expandAll = () => {
    setExpandedModules(new Set(data.map(d => d.label)));
  };

  const collapseAll = () => {
    setExpandedModules(new Set());
  };

  const handlePermissionToggle = (permission: string, actionType: string) => {
    const newSelected = new Set(selectedPermissions);
    
    data.forEach(mod => {
      mod.groups.forEach(group => {
        if (group.permissions.some(p => p === permission)) {
          group.permissions.forEach(perm => {
            if (perm.endsWith(`:${actionType}`) || 
                (actionType === 'view' && perm.endsWith(':view')) ||
                (actionType === 'read' && perm.endsWith(':read'))) {
              if (newSelected.has(perm)) {
                newSelected.delete(perm);
              } else {
                newSelected.add(perm);
              }
            }
          });
        }
      });
    });
    
    setSelectedPermissions(newSelected);
    setHasChanges(true);
  };


  const countPermissions = (group: PermissionGroupItem): { total: number; granted: number } => {
    const total = group.permissions.length;
    const granted = group.permissions.filter(p => selectedPermissions.has(p)).length;
    return { total, granted };
  };

  const isLoading = rolesLoading || permsLoading || rolePermsLoading;

  const formatRoleName = (name: string) => {
    return name.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
  };

  const getModuleIcon = (moduleLabel: string) => {
    return moduleIcons[moduleLabel] || Shield;
  };

  const handleSave = () => {
    saveMutation.mutate();
  };

  const handleRestoreDefaults = () => {
    if (rolePermissions.length > 0) {
      setSelectedPermissions(new Set(rolePermissions.map(p => p.name)));
    }
    setHasChanges(false);
  };

  return (
    <>
      <Card>
        <CardHeader className="gap-2 flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Shield className="size-5" />
            <span>Permissions Matrix</span>
            <Select value={selectedRole || ''} onValueChange={handleRoleChange}>
              <SelectTrigger className="w-64 h-8">
                <SelectValue placeholder="Select a role..." />
              </SelectTrigger>
              <SelectContent>
                {roles.map(r => (
                  <SelectItem key={r.id} value={r.id}>{formatRoleName(r.name)}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </CardTitle>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={expandAll}>Expand All</Button>
            <Button variant="outline" size="sm" onClick={collapseAll}>Collapse All</Button>
            <Button variant="outline" onClick={() => setAddOpen(true)}>Add Custom</Button>
          </div>
        </CardHeader>
        <CardContent className="p-0">
          <div className="kt-scrollable-y max-h-[600px]">
            {isLoading ? (
              <div className="flex flex-col items-center justify-center h-64 gap-2">
                <Loader2 className="size-8 animate-spin text-primary" />
                <span className="text-sm text-muted-foreground">Loading permission matrix...</span>
              </div>
            ) : data.length === 0 ? (
              <div className="h-64 text-center text-muted-foreground flex items-center justify-center">
                No permissions found. Please run the RBAC seeder.
              </div>
            ) : !selectedRole ? (
              <div className="h-64 text-center text-muted-foreground flex items-center justify-center">
                Select a role to view and manage permissions.
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow className="bg-accent/60 sticky top-0">
                    <TableHead className="text-start text-secondary-foreground font-normal h-10 w-[300px]">Module / Group</TableHead>
                    <TableHead className="text-center text-secondary-foreground font-normal h-10 w-[80px]">Read</TableHead>
                    <TableHead className="text-center text-secondary-foreground font-normal h-10 w-[80px]">Create</TableHead>
                    <TableHead className="text-center text-secondary-foreground font-normal h-10 w-[80px]">Update</TableHead>
                    <TableHead className="text-center text-secondary-foreground font-normal h-10 w-[80px]">Delete</TableHead>
                    <TableHead className="text-center text-secondary-foreground font-normal h-10 w-[80px]">Export</TableHead>
                    <TableHead className="text-center text-secondary-foreground font-normal h-10 w-[80px]">Other</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody className="font-medium">
                  {data.map((mod) => {
                    const IconComponent = getModuleIcon(mod.label);
                    const isExpanded = expandedModules.has(mod.label);
                    
                    return (
                      <React.Fragment key={mod.label}>
                        <TableRow className="bg-muted/50 cursor-pointer hover:bg-muted">
                          <TableCell className="py-3!" onClick={() => toggleModule(mod.label)}>
                            <div className="flex items-center gap-2">
                              {isExpanded ? <ChevronDown className="size-4 text-muted-foreground" /> : <ChevronRight className="size-4 text-muted-foreground" />}
                              <IconComponent className="size-4 text-primary" />
                              <span className="font-semibold">{mod.label}</span>
                              <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded w-fit ${categoryColors[mod.category] || ''}`}>
                                {mod.category}
                              </span>
                            </div>
                          </TableCell>
                          <TableCell colSpan={5} className="py-3!">
                            <span className="text-xs text-muted-foreground">{mod.groups.length} group{mod.groups.length !== 1 ? 's' : ''}</span>
                          </TableCell>
                          <TableCell className="py-3! text-center">
                            <Button variant="ghost" size="sm" className="size-6 p-0">{isExpanded ? '-' : '+'}</Button>
                          </TableCell>
                        </TableRow>
                        
                        {isExpanded && mod.groups.map((group) => {
                          const { total, granted } = countPermissions(group);
                          const readPerms = group.permissions.filter(p => p.endsWith(':read') || p.endsWith(':view'));
                          const createPerms = group.permissions.filter(p => p.endsWith(':create'));
                          const updatePerms = group.permissions.filter(p => p.endsWith(':update'));
                          const deletePerms = group.permissions.filter(p => p.endsWith(':delete'));
                          const exportPerms = group.permissions.filter(p => p.endsWith(':export'));
                          const otherPerms = group.permissions.filter(p => !p.endsWith(':read') && !p.endsWith(':view') && !p.endsWith(':create') && !p.endsWith(':update') && !p.endsWith(':delete') && !p.endsWith(':export'));

                          const hasRead = readPerms.length > 0 && readPerms.some(p => selectedPermissions.has(p));
                          const hasCreate = createPerms.length > 0 && createPerms.some(p => selectedPermissions.has(p));
                          const hasUpdate = updatePerms.length > 0 && updatePerms.some(p => selectedPermissions.has(p));
                          const hasDelete = deletePerms.length > 0 && deletePerms.some(p => selectedPermissions.has(p));
                          const hasExport = exportPerms.length > 0 && exportPerms.some(p => selectedPermissions.has(p));
                          const hasOther = otherPerms.length > 0 && otherPerms.some(p => selectedPermissions.has(p));

                          return (
                            <TableRow key={`${mod.label}-${group.key}`} className="hover:bg-muted/30">
                              <TableCell className="py-2! pl-10">
                                <div className="flex flex-col">
                                  <span className="text-sm">{group.label}</span>
                                  <span className="text-xs text-muted-foreground">{granted}/{total} permissions</span>
                                </div>
                              </TableCell>
                              <TableCell className="py-2! text-center relative">
                                {readPerms.length > 0 ? <Checkbox checked={hasRead} onCheckedChange={() => handlePermissionToggle(readPerms[0], readPerms[0].endsWith(':view') ? 'view' : 'read')} /> : <div className="flex justify-center w-full h-full items-center"><Checkbox checked={false} onCheckedChange={() => window.alert('Hak akses ini tidak tersedia dalam blueprint modul ini.')} className="opacity-80 border-primary/40 shadow-none hover:border-primary transition-colors" title="Hak akses tidak tersedia" /></div>}
                              </TableCell>
                              <TableCell className="py-2! text-center relative">
                                {createPerms.length > 0 ? <Checkbox checked={hasCreate} onCheckedChange={() => handlePermissionToggle(createPerms[0], 'create')} /> : <div className="flex justify-center w-full h-full items-center"><Checkbox checked={false} onCheckedChange={() => window.alert('Hak akses ini tidak tersedia dalam blueprint modul ini.')} className="opacity-80 border-primary/40 shadow-none hover:border-primary transition-colors" title="Hak akses tidak tersedia" /></div>}
                              </TableCell>
                              <TableCell className="py-2! text-center relative">
                                {updatePerms.length > 0 ? <Checkbox checked={hasUpdate} onCheckedChange={() => handlePermissionToggle(updatePerms[0], 'update')} /> : <div className="flex justify-center w-full h-full items-center"><Checkbox checked={false} onCheckedChange={() => window.alert('Hak akses ini tidak tersedia dalam blueprint modul ini.')} className="opacity-80 border-primary/40 shadow-none hover:border-primary transition-colors" title="Hak akses tidak tersedia" /></div>}
                              </TableCell>
                              <TableCell className="py-2! text-center relative">
                                {deletePerms.length > 0 ? <Checkbox checked={hasDelete} onCheckedChange={() => handlePermissionToggle(deletePerms[0], 'delete')} /> : <div className="flex justify-center w-full h-full items-center"><Checkbox checked={false} onCheckedChange={() => window.alert('Hak akses ini tidak tersedia dalam blueprint modul ini.')} className="opacity-80 border-primary/40 shadow-none hover:border-primary transition-colors" title="Hak akses tidak tersedia" /></div>}
                              </TableCell>
                              <TableCell className="py-2! text-center relative">
                                {exportPerms.length > 0 ? <Checkbox checked={hasExport} onCheckedChange={() => handlePermissionToggle(exportPerms[0], 'export')} /> : <div className="flex justify-center w-full h-full items-center"><Checkbox checked={false} onCheckedChange={() => window.alert('Hak akses ini tidak tersedia dalam blueprint modul ini.')} className="opacity-80 border-primary/40 shadow-none hover:border-primary transition-colors" title="Hak akses tidak tersedia" /></div>}
                              </TableCell>
                              <TableCell className="py-2! text-center relative">
                                {otherPerms.length > 0 ? <Checkbox checked={hasOther} onCheckedChange={() => handlePermissionToggle(otherPerms[0], otherPerms[0].split(':').pop() || '')} /> : <div className="flex justify-center w-full h-full items-center"><Checkbox checked={false} onCheckedChange={() => window.alert('Hak akses ini tidak tersedia dalam blueprint modul ini.')} className="opacity-80 border-primary/40 shadow-none hover:border-primary transition-colors" title="Hak akses tidak tersedia" /></div>}
                              </TableCell>
                            </TableRow>
                          );
                        })}
                      </React.Fragment>
                    );
                  })}
                </TableBody>
              </Table>
            )}
          </div>
        </CardContent>
        <CardFooter className="justify-end py-4 gap-2.5">
          <div className="text-sm text-muted-foreground mr-auto">
            {!selectedRole && 'Select a role to view permissions'}
            {selectedRole && `${selectedPermissions.size} permissions assigned`}
          </div>
          <Button variant="outline" onClick={handleRestoreDefaults} disabled={!selectedRole || saveMutation.isPending}>Restore Defaults</Button>
          <Button onClick={handleSave} disabled={!selectedRole || !hasChanges || saveMutation.isPending}>
            {saveMutation.isPending ? 'Saving...' : 'Save Changes'}
          </Button>
        </CardFooter>
      </Card>
      <AddPermissionDialog open={addOpen} onOpenChange={setAddOpen} />
    </>
  );
};

export { PermissionsCheck };
