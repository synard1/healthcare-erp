import React, { useState, useMemo } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Plus, Edit, Trash2, Search, RefreshCw, Loader2, Filter } from 'lucide-react';
import { permissionsApi, modulesApi, permissionGroupsApi } from '@/api/users';
import { PermissionResponse, PermissionCreate, PermissionUpdate, ModuleResponse, PermissionGroupResponse } from '@/api/users';

export function Permissions() {
  const [permissions, setPermissions] = useState<PermissionResponse[]>([]);
  const [modules, setModules] = useState<ModuleResponse[]>([]);
  const [permissionGroups, setPermissionGroups] = useState<PermissionGroupResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedModule, setSelectedModule] = useState<string>('all');
  const [selectedGroup, setSelectedGroup] = useState<string>('all');
  const [isCreating, setIsCreating] = useState(false);
  const [editingPermission, setEditingPermission] = useState<PermissionResponse | null>(null);
  const [syncing, setSyncing] = useState(false);

  // Form state
  const [formData, setFormData] = useState<PermissionCreate>({
    name: '',
    description: '',
    module: '',
    category_name: '',
    permission_group: '',
    module_id: '',
    permission_group_id: ''
  });

  const loadData = async (signal?: AbortSignal) => {
    setLoading(true);
    try {
      const moduleId = selectedModule === 'all' ? undefined : selectedModule;
      
      // Fetch all data concurrently
      const [modulesData, groupsData, permissionsData] = await Promise.all([
        modulesApi.list(),
        permissionGroupsApi.list(moduleId),
        permissionsApi.list()
      ]);
      
      if (signal?.aborted) return;
      
      setModules(modulesData);
      setPermissionGroups(groupsData);
      setPermissions(permissionsData);
    } catch (error) {
      if (signal?.aborted) return;
      console.error('Error loading data:', error);
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  };

  React.useEffect(() => {
    const controller = new AbortController();
    loadData(controller.signal);
    return () => controller.abort();
  }, [selectedModule, selectedGroup]);

  const handleSync = async () => {
    setSyncing(true);
    try {
      await permissionsApi.sync();
      await loadData();
    } catch (error) {
      console.error('Error syncing permissions:', error);
    } finally {
      setSyncing(false);
    }
  };

  const filteredPermissions = useMemo(() => {
    return permissions.filter(perm => {
      const matchesSearch = !searchTerm || 
        perm.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        perm.module?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        perm.description?.toLowerCase().includes(searchTerm.toLowerCase());
      
      const matchesModule = selectedModule === 'all' || perm.module_id === selectedModule;
      const matchesGroup = selectedGroup === 'all' || perm.permission_group_id === selectedGroup;
      
      return matchesSearch && matchesModule && matchesGroup;
    });
  }, [permissions, searchTerm, selectedModule, selectedGroup]);

  // Group permissions by module for display
  const groupedPermissions = useMemo(() => {
    const groups: Record<string, PermissionResponse[]> = {};
    filteredPermissions.forEach(perm => {
      const key = perm.module || 'Other';
      if (!groups[key]) groups[key] = [];
      groups[key].push(perm);
    });
    return groups;
  }, [filteredPermissions]);

  const handleCreate = async () => {
    try {
      await permissionsApi.create(formData);
      setIsCreating(false);
      setFormData({
        name: '',
        description: '',
        module: '',
        category_name: '',
        permission_group: '',
        module_id: '',
        permission_group_id: ''
      });
      loadData();
    } catch (error) {
      console.error('Error creating permission:', error);
    }
  };

  const handleUpdate = async () => {
    if (!editingPermission) return;
    
    try {
      const updateData: PermissionUpdate = {
        name: formData.name,
        description: formData.description,
        module: formData.module,
        category_name: formData.category_name,
        permission_group: formData.permission_group,
        module_id: formData.module_id,
        permission_group_id: formData.permission_group_id
      };
      
      await permissionsApi.update(editingPermission.id, updateData);
      setEditingPermission(null);
      setFormData({
        name: '',
        description: '',
        module: '',
        category_name: '',
        permission_group: '',
        module_id: '',
        permission_group_id: ''
      });
      loadData();
    } catch (error) {
      console.error('Error updating permission:', error);
    }
  };

  const handleDelete = async (permissionId: string) => {
    if (!confirm('Are you sure you want to delete this permission?')) return;
    
    try {
      await permissionsApi.delete(permissionId);
      loadData();
    } catch (error) {
      console.error('Error deleting permission:', error);
    }
  };

  const startEdit = (perm: PermissionResponse) => {
    setEditingPermission(perm);
    setFormData({
      name: perm.name,
      description: perm.description || '',
      module: perm.module || '',
      category_name: perm.category_name || '',
      permission_group: perm.permission_group || '',
      module_id: perm.module_id || '',
      permission_group_id: perm.permission_group_id || ''
    });
  };

  const cancelForm = () => {
    setIsCreating(false);
    setEditingPermission(null);
    setFormData({
      name: '',
      description: '',
      module: '',
      category_name: '',
      permission_group: '',
      module_id: '',
      permission_group_id: ''
    });
  };

  const handleModuleChange = (moduleId: string) => {
    const module = modules.find(m => m.id === moduleId);
    setFormData(prev => ({
      ...prev,
      module_id: moduleId,
      module: module?.label || '',
      permission_group_id: '' // Reset group when module changes
    }));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold">Permissions</h1>
          <p className="text-muted-foreground">
            Manage system permissions and their relationships
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={handleSync} disabled={syncing}>
            {syncing ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <RefreshCw className="w-4 h-4 mr-2" />}
            Sync FK
          </Button>
          <Button onClick={() => setIsCreating(true)}>
            <Plus className="w-4 h-4 mr-2" />
            New Permission
          </Button>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-lg flex items-center gap-2">
            <Filter className="w-4 h-4" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-2">
              <Label htmlFor="search">Search</Label>
              <div className="relative">
                <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  id="search"
                  placeholder="Search permissions..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-8"
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="moduleFilter">Module</Label>
              <Select value={selectedModule} onValueChange={setSelectedModule}>
                <SelectTrigger>
                  <SelectValue placeholder="All modules" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All modules</SelectItem>
                  {modules.map(module => (
                    <SelectItem key={module.id} value={module.id}>
                      {module.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="groupFilter">Permission Group</Label>
              <Select value={selectedGroup} onValueChange={setSelectedGroup}>
                <SelectTrigger>
                  <SelectValue placeholder="All groups" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All groups</SelectItem>
                  {permissionGroups.map(group => (
                    <SelectItem key={group.id} value={group.id}>
                      {group.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <div className="mt-4 text-sm text-muted-foreground">
            {filteredPermissions.length} permission(s) found
          </div>
        </CardContent>
      </Card>

      {/* Create/Edit Form */}
      {(isCreating || editingPermission) && (
        <Card>
          <CardHeader>
            <CardTitle>
              {editingPermission ? 'Edit Permission' : 'Create New Permission'}
            </CardTitle>
            <CardDescription>
              Define a permission with its module and group associations
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2 md:col-span-2">
                <Label htmlFor="name">Permission Name *</Label>
                <Input
                  id="name"
                  placeholder="e.g., billing:invoices:read"
                  value={formData.name}
                  onChange={(e) => setFormData({...formData, name: e.target.value})}
                />
                <p className="text-xs text-muted-foreground">
                  Format: module:group:action (e.g., billing:invoices:read)
                </p>
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="module_id">Module (FK)</Label>
                <Select 
                  value={formData.module_id} 
                  onValueChange={handleModuleChange}
                  disabled={!!editingPermission}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select module" />
                  </SelectTrigger>
                  <SelectContent>
                    {modules.map(module => (
                      <SelectItem key={module.id} value={module.id}>
                        {module.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="permission_group_id">Permission Group (FK)</Label>
                <Select 
                  value={formData.permission_group_id} 
                  onValueChange={(value) => {
                    const group = permissionGroups.find(g => g.id === value);
                    setFormData({
                      ...formData, 
                      permission_group_id: value,
                      permission_group: group?.name || ''
                    });
                  }}
                  disabled={!!editingPermission || !formData.module_id}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select group" />
                  </SelectTrigger>
                  <SelectContent>
                    {permissionGroups
                      .filter(g => !formData.module_id || g.module_id === formData.module_id)
                      .map(group => (
                      <SelectItem key={group.id} value={group.id}>
                        {group.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="module">Module Name (Legacy)</Label>
                <Input
                  id="module"
                  placeholder="e.g., Billing"
                  value={formData.module}
                  onChange={(e) => setFormData({...formData, module: e.target.value})}
                />
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="permission_group">Permission Group (Legacy)</Label>
                <Input
                  id="permission_group"
                  placeholder="e.g., invoices"
                  value={formData.permission_group}
                  onChange={(e) => setFormData({...formData, permission_group: e.target.value})}
                />
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="category_name">Category</Label>
                <Input
                  id="category_name"
                  placeholder="e.g., Finance"
                  value={formData.category_name || ''}
                  onChange={(e) => setFormData({...formData, category_name: e.target.value})}
                />
              </div>
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="description">Description</Label>
              <Textarea
                id="description"
                placeholder="Describe what this permission allows..."
                value={formData.description || ''}
                onChange={(e) => setFormData({...formData, description: e.target.value})}
                rows={3}
              />
            </div>
            
            <div className="flex gap-2">
              <Button onClick={editingPermission ? handleUpdate : handleCreate}>
                {editingPermission ? 'Update' : 'Create'} Permission
              </Button>
              <Button variant="outline" onClick={cancelForm}>
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Permissions Table */}
      <Card>
        <CardHeader>
          <CardTitle>Permissions</CardTitle>
          <CardDescription>
            View and manage all system permissions
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Module</TableHead>
                <TableHead>Group</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>FK Linked</TableHead>
                <TableHead>Description</TableHead>
                <TableHead>Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredPermissions.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} className="text-center py-8">
                    No permissions found
                  </TableCell>
                </TableRow>
              ) : (
                filteredPermissions.map(perm => (
                  <TableRow key={perm.id}>
                    <TableCell className="font-mono text-sm">{perm.name}</TableCell>
                    <TableCell>
                      <Badge variant="outline">
                        {perm.module_ref?.label || perm.module || '-'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">
                        {perm.permission_group_ref?.label || perm.permission_group || '-'}
                      </Badge>
                    </TableCell>
                    <TableCell>{perm.category_name || '-'}</TableCell>
                    <TableCell>
                      {perm.module_id && perm.permission_group_id ? (
                        <Badge className="bg-green-500">Linked</Badge>
                      ) : (
                        <Badge variant="secondary">Legacy</Badge>
                      )}
                    </TableCell>
                    <TableCell className="max-w-xs truncate">
                      {perm.description || '-'}
                    </TableCell>
                    <TableCell>
                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => startEdit(perm)}
                        >
                          <Edit className="w-4 h-4" />
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleDelete(perm.id)}
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
