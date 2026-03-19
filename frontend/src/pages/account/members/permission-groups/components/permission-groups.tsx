import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Plus, Edit, Trash2, Search } from 'lucide-react';
import { permissionGroupsApi } from '@/api/users';
import { modulesApi } from '@/api/users';
import { PermissionGroupResponse, PermissionGroupCreate, PermissionGroupUpdate, FeatureResponse } from '@/api/users';
import { ModuleResponse } from '@/api/users';
import { featuresApi } from '@/api/users';

export function PermissionGroups() {
  const [searchParams] = useSearchParams();
  const moduleId = searchParams.get('module');
  
  const [permissionGroups, setPermissionGroups] = useState<PermissionGroupResponse[]>([]);
  const [modules, setModules] = useState<ModuleResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedModule, setSelectedModule] = useState<string>(moduleId || 'all');
  const [isCreating, setIsCreating] = useState(false);
  const [editingGroup, setEditingGroup] = useState<PermissionGroupResponse | null>(null);
  const [isModuleLocked, setIsModuleLocked] = useState(!!moduleId);
  const [lockedModuleName, setLockedModuleName] = useState<string>('');
  
  // Form state
  const [formData, setFormData] = useState<PermissionGroupCreate>({
    module_id: moduleId || '',
    name: '',
    label: '',
    description: '',
    path: '',
    icon: '',
    sort_order: 0
  });

  const [groupFeatures, setGroupFeatures] = useState<FeatureResponse[]>([]);
  const [loadingFeatures, setLoadingFeatures] = useState(false);

  const loadData = async (signal?: AbortSignal) => {
    setLoading(true);
    try {
      const moduleIdForGroups = selectedModule === 'all' ? undefined : selectedModule;
      
      // Fetch data concurrently
      const [modulesData, groupsData] = await Promise.all([
        modulesApi.list(),
        permissionGroupsApi.list(moduleIdForGroups)
      ]);
      
      if (signal?.aborted) return;
      
      setModules(modulesData);
      setPermissionGroups(groupsData);
      
      if (moduleId) {
        const activeModule = modulesData.find(m => m.id === moduleId);
        if (activeModule) {
          setLockedModuleName(activeModule.label);
        }
      }
    } catch (error) {
      if (signal?.aborted) return;
      console.error('Error loading data:', error);
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  };

  useEffect(() => {
    const controller = new AbortController();
    loadData(controller.signal);
    return () => controller.abort();
  }, [selectedModule]);

  const filteredGroups = permissionGroups.filter(group => 
    group.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    group.label.toLowerCase().includes(searchTerm.toLowerCase()) ||
    group.description?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const handleCreate = async () => {
    try {
      await permissionGroupsApi.create(formData);
      setIsCreating(false);
      setFormData({
        module_id: moduleId || '',
        name: '',
        label: '',
        description: '',
        path: '',
        icon: '',
        sort_order: 0
      });
      loadData();
    } catch (error) {
      console.error('Error creating permission group:', error);
    }
  };

  const handleUpdate = async () => {
    if (!editingGroup) return;
    
    try {
      const updateData: PermissionGroupUpdate = {
        name: formData.name,
        label: formData.label,
        description: formData.description,
        path: formData.path || undefined,
        icon: formData.icon || undefined,
        sort_order: formData.sort_order
      };
      
      await permissionGroupsApi.update(editingGroup.id, updateData);
      setEditingGroup(null);
      setFormData({
        module_id: moduleId || '',
        name: '',
        label: '',
        description: '',
        path: '',
        icon: '',
        sort_order: 0
      });
      loadData();
    } catch (error) {
      console.error('Error updating permission group:', error);
    }
  };

  const handleDelete = async (groupId: string) => {
    if (!confirm('Are you sure you want to delete this permission group?')) return;
    
    try {
      await permissionGroupsApi.delete(groupId);
      loadData();
    } catch (error) {
      console.error('Error deleting permission group:', error);
    }
  };

  const loadGroupFeatures = async (groupId: string) => {
    setLoadingFeatures(true);
    try {
      const features = await featuresApi.list(groupId);
      setGroupFeatures(features);
    } catch (error) {
      console.error('Error loading group features:', error);
    } finally {
      setLoadingFeatures(false);
    }
  };

  const startEdit = (group: PermissionGroupResponse) => {
    setEditingGroup(group);
    setFormData({
      module_id: group.module_id,
      name: group.name,
      label: group.label,
      description: group.description || '',
      path: group.path || '',
      icon: group.icon || '',
      sort_order: group.sort_order
    });
    loadGroupFeatures(group.id);
  };

  const cancelForm = () => {
    setIsCreating(false);
    setEditingGroup(null);
    setFormData({
      module_id: moduleId || '',
      name: '',
      label: '',
      description: '',
      path: '',
      icon: '',
      sort_order: 0
    });
  };

  if (loading) {
    return <div className="p-6">Loading permission groups...</div>;
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold">Permission Groups</h1>
          <p className="text-muted-foreground">
            Manage permission groups within modules
          </p>
        </div>
        <Button onClick={() => setIsCreating(true)}>
          <Plus className="w-4 h-4 mr-2" />
          New Group
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle>Filters</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-2">
              <Label htmlFor="search">Search</Label>
              <div className="relative">
                <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  id="search"
                  placeholder="Search groups..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-8"
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="module">Module</Label>
              <Select value={selectedModule} onValueChange={setSelectedModule} disabled={isModuleLocked}>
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
              {isModuleLocked && (
                <p className="text-xs text-muted-foreground mt-1">
                  Viewing module: {lockedModuleName}
                </p>
              )}
            </div>
            <div className="space-y-2">
              <Label>Results</Label>
              <div className="text-sm text-muted-foreground">
                {filteredGroups.length} group(s) found
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Create/Edit Form */}
      {(isCreating || editingGroup) && (
        <Card>
          <CardHeader>
            <CardTitle>
              {editingGroup ? 'Edit Permission Group' : 'Create New Permission Group'}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {isModuleLocked && (
                <div className="space-y-2">
                  <Label>Module</Label>
                  <div className="p-2 bg-muted rounded-md text-sm">
                    {lockedModuleName}
                  </div>
                </div>
              )}
              {!isModuleLocked && (
                <div className="space-y-2">
                  <Label htmlFor="module_id">Module</Label>
                  <Select 
                    value={formData.module_id} 
                    onValueChange={(value) => setFormData({...formData, module_id: value})}
                    disabled={!!editingGroup}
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
              )}
              <div className="space-y-2">
                <Label htmlFor="name">Name</Label>
                <Input
                  id="name"
                  placeholder="Enter group name"
                  value={formData.name}
                  onChange={(e) => setFormData({...formData, name: e.target.value})}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="label">Label</Label>
                <Input
                  id="label"
                  placeholder="Enter display label"
                  value={formData.label}
                  onChange={(e) => setFormData({...formData, label: e.target.value})}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="path">Path/URL</Label>
                <Input
                  id="path"
                  placeholder="e.g. /patients/triage"
                  value={formData.path || ''}
                  onChange={(e) => setFormData({...formData, path: e.target.value})}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="icon">Icon Name</Label>
                <Input
                  id="icon"
                  placeholder="e.g. Activity"
                  value={formData.icon || ''}
                  onChange={(e) => setFormData({...formData, icon: e.target.value})}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="sort_order">Sort Order</Label>
                <Input
                  id="sort_order"
                  type="number"
                  placeholder="Enter sort order"
                  value={formData.sort_order}
                  onChange={(e) => setFormData({...formData, sort_order: parseInt(e.target.value) || 0})}
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="description">Description</Label>
              <Textarea
                id="description"
                placeholder="Enter group description"
                value={formData.description}
                onChange={(e) => setFormData({...formData, description: e.target.value})}
                rows={3}
              />
            </div>

            {editingGroup && (
              <div className="space-y-4 pt-4 border-t">
                <div className="flex justify-between items-center">
                  <h3 className="text-sm font-semibold text-muted-foreground flex items-center gap-2">
                    <Badge variant="outline" className="rounded-full w-5 h-5 p-0 flex items-center justify-center">F</Badge>
                    Features & Permissions
                  </h3>
                  <Badge variant="secondary">{groupFeatures.length} features</Badge>
                </div>
                
                {loadingFeatures ? (
                  <div className="text-xs text-muted-foreground animate-pulse py-2">Loading features...</div>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {groupFeatures.map(feature => (
                      <div key={feature.id} className="flex items-center justify-between p-2 rounded-lg border bg-muted/30 text-xs">
                        <div className="flex flex-col">
                          <span className="font-medium">{feature.label}</span>
                          <span className="text-[10px] font-mono text-muted-foreground">{feature.name}</span>
                        </div>
                        {feature.is_premium && (
                          <Badge variant="outline" className="text-[8px] h-4 bg-amber-50 text-amber-700 border-amber-200 uppercase">Premium</Badge>
                        )}
                      </div>
                    ))}
                    <Button 
                      variant="ghost" 
                      className="h-auto py-2 border border-dashed text-[10px] gap-2 text-muted-foreground hover:text-primary"
                      onClick={() => window.location.href = `/account/members/products/stack/${editingGroup.module_id}`}
                    >
                      <Plus className="w-3 h-3" />
                      Manage Features in Stack View
                    </Button>
                  </div>
                )}
              </div>
            )}

            <div className="flex gap-2">
              <Button onClick={editingGroup ? handleUpdate : handleCreate}>
                {editingGroup ? 'Update' : 'Create'} Group
              </Button>
              <Button variant="outline" onClick={cancelForm}>
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Permission Groups Table */}
      <Card>
        <CardHeader>
          <CardTitle>Permission Groups</CardTitle>
          <CardDescription>
            Manage permission groups and their settings
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Label</TableHead>
                <TableHead>Module</TableHead>
                <TableHead>Description</TableHead>
                <TableHead>Sort Order</TableHead>
                <TableHead>Permissions</TableHead>
                <TableHead>Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredGroups.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} className="text-center py-8">
                    No permission groups found
                  </TableCell>
                </TableRow>
              ) : (
                filteredGroups.map(group => (
                  <TableRow key={group.id}>
                    <TableCell className="font-medium">{group.name}</TableCell>
                    <TableCell>{group.label}</TableCell>
                    <TableCell>
                      <Badge variant="outline">
                        {group.module?.label || 'Unknown'}
                      </Badge>
                    </TableCell>
                    <TableCell className="max-w-xs truncate">
                      {group.description || '-'}
                    </TableCell>
                    <TableCell>{group.sort_order}</TableCell>
                    <TableCell>
                      <Badge variant="secondary">
                        {group.features?.length || 0} permissions
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => startEdit(group)}
                        >
                          <Edit className="w-4 h-4" />
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleDelete(group.id)}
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