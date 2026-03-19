'use client';

import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { Plus, Edit, Trash2, Loader2, Copy } from 'lucide-react';

import { rolesApi, RoleResponse } from '@/api/users';
import { PermissionGuard } from '@/components/auth/PermissionGuard';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { PermissionMatrix } from '@/components/admin/PermissionMatrix';

export const RoleManagementPage = () => {
  const queryClient = useQueryClient();
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [selectedRole, setSelectedRole] = useState<RoleResponse | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [copyFromRoleId, setCopyFromRoleId] = useState<string>('');
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    permissionIds: [] as string[],
  });

  // Fetch roles
  const { data: roles = [], isLoading } = useQuery({
    queryKey: ['roles'],
    queryFn: () => rolesApi.list(),
  });

  // Fetch role for editing/duplication
  const { data: roleForEdit } = useQuery({
    queryKey: ['role', selectedRole?.id],
    queryFn: () => {
      if (!selectedRole?.id) return null;
      return rolesApi.get(selectedRole.id);
    },
    enabled: !!selectedRole?.id && editOpen,
  });

  // Fetch role for duplication
  const { data: roleToCopy } = useQuery({
    queryKey: ['role', copyFromRoleId],
    queryFn: () => {
      if (!copyFromRoleId) return null;
      return rolesApi.get(copyFromRoleId);
    },
    enabled: !!copyFromRoleId,
  });

  // Create role mutation
  const createRole = useMutation({
    mutationFn: (data: { name: string; description?: string; permission_ids: string[] }) =>
      rolesApi.create({
        name: data.name,
        description: data.description,
        permission_ids: data.permissionIds,
      }),
    onSuccess: () => {
      toast.success('Role created successfully');
      setEditOpen(false);
      resetForm();
      queryClient.invalidateQueries({ queryKey: ['roles'] });
    },
    onError: (error: Error) => {
      toast.error(`Failed to create role: ${error.message}`);
    },
  });

  // Update role mutation
  const updateRole = useMutation({
    mutationFn: (data: { roleId: string; name: string; description?: string; permission_ids: string[] }) =>
      rolesApi.update(data.roleId, {
        name: data.name,
        description: data.description,
        permission_ids: data.permissionIds,
      }),
    onSuccess: () => {
      toast.success('Role updated successfully');
      setEditOpen(false);
      setSelectedRole(null);
      resetForm();
      queryClient.invalidateQueries({ queryKey: ['roles'] });
    },
    onError: (error: Error) => {
      toast.error(`Failed to update role: ${error.message}`);
    },
  });

  // Delete role mutation
  const deleteRole = useMutation({
    mutationFn: (roleId: string) => rolesApi.delete(roleId),
    onSuccess: () => {
      toast.success('Role deleted successfully');
      setDeleteOpen(false);
      setSelectedRole(null);
      queryClient.invalidateQueries({ queryKey: ['roles'] });
    },
    onError: (error: Error) => {
      toast.error(`Failed to delete role: ${error.message}`);
    },
  });

  const resetForm = () => {
    setFormData({ name: '', description: '', permissionIds: [] });
    setCopyFromRoleId('');
  };

  const handleCreate = () => {
    setSelectedRole(null);
    resetForm();
    setEditOpen(true);
  };

  const handleEdit = (role: RoleResponse) => {
    setSelectedRole(role);
    setFormData({
      name: role.name,
      description: role.description || '',
      permissionIds: role.permissions.map(p => p.id),
    });
    setEditOpen(true);
  };

  const handleDelete = (role: RoleResponse) => {
    setSelectedRole(role);
    setDeleteOpen(true);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.name.trim()) {
      toast.error('Role name is required');
      return;
    }

    if (selectedRole) {
      // Update existing role
      updateRole.mutate({
        roleId: selectedRole.id,
        name: formData.name,
        description: formData.description || undefined,
        permission_ids: formData.permissionIds,
      });
    } else {
      // Create new role
      createRole.mutate({
        name: formData.name,
        description: formData.description || undefined,
        permissionIds: formData.permissionIds,
      });
    }
  };

  const handleCopyFromRole = (roleId: string) => {
    setCopyFromRoleId(roleId);
  };

  // When role to copy is selected, pre-fill form
  useEffect(() => {
    if (roleToCopy) {
      setFormData({
        name: `Copy of ${roleToCopy.name}`,
        description: roleToCopy.description || '',
        permissionIds: roleToCopy.permissions.map(p => p.id),
      });
    }
  }, [roleToCopy]);

  const handleCancel = () => {
    setEditOpen(false);
    setSelectedRole(null);
    setCopyFromRoleId('');
    resetForm();
  };

  const handleDeleteConfirm = () => {
    if (selectedRole) {
      deleteRole.mutate(selectedRole.id);
    }
  };

  // Filter roles based on search query
  const filteredRoles = roles.filter(role =>
    role.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    role.description?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <PermissionGuard permission={['roles:read', 'rbac:read']} requireAll={false}>
      <div className="space-y-6">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Role Management</CardTitle>
                <CardDescription>
                  Create and manage roles with granular permissions
                </CardDescription>
              </div>
              <Button onClick={handleCreate}>
                <Plus className="mr-2 h-4 w-4" />
                Create Role
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-4 mb-4">
              <div className="relative flex-1">
                <Input
                  placeholder="Search roles..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-9"
                />
              </div>
            </div>

            {isLoading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-8 w-8 animate-spin text-primary" />
              </div>
            ) : (
              <ScrollArea className="h-[400px]">
                <div className="space-y-2">
                  {filteredRoles.map(role => (
                    <div key={role.id} className="flex items-center justify-between p-4 border rounded-lg">
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <span className="font-medium">{role.name}</span>
                          {role.is_system && (
                            <span className="text-xs bg-secondary text-secondary-foreground px-2 py-0.5 rounded">
                              System
                            </span>
                          )}
                        </div>
                        {role.description && (
                          <div className="text-sm text-muted-foreground mt-1">{role.description}</div>
                        )}
                        <div className="text-xs text-muted-foreground mt-2">
                          {role.permissions.length} permissions
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleEdit(role)}
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(role)}
                          disabled={role.is_system}
                          className={!role.is_system ? 'text-destructive hover:text-destructive' : ''}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  ))}
                  {filteredRoles.length === 0 && (
                    <div className="text-center py-8 text-muted-foreground">
                      No roles found
                    </div>
                  )}
                </div>
              </ScrollArea>
            )}
          </CardContent>
        </Card>

        {/* Create/Edit Dialog */}
        <Dialog open={editOpen} onOpenChange={(open) => !open && handleCancel()}>
          <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>{selectedRole ? 'Edit Role' : 'Create Role'}</DialogTitle>
              <DialogDescription>
                {selectedRole ? 'Modify role details and permissions' : 'Create a new role with specific permissions'}
              </DialogDescription>
            </DialogHeader>

            <form onSubmit={handleSubmit}>
              <div className="grid gap-4 py-4">
                {/* Role Name */}
                <div className="flex flex-col gap-2">
                  <Label htmlFor="roleName">Role Name *</Label>
                  <Input
                    id="roleName"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    placeholder="e.g., senior_doctor, billing_manager"
                    required
                  />
                </div>

                {/* Description */}
                <div className="flex flex-col gap-2">
                  <Label htmlFor="roleDescription">Description</Label>
                  <Textarea
                    id="roleDescription"
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    placeholder="Describe this role's purpose and responsibilities"
                    rows={3}
                  />
                </div>

                {/* Copy From Dropdown */}
                <div className="flex flex-col gap-2">
                  <Label htmlFor="copyFrom">Copy From Existing Role</Label>
                  <Select value={copyFromRoleId} onValueChange={handleCopyFromRole}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select a role to copy permissions from..." />
                    </SelectTrigger>
                    <SelectContent>
                      {roles.map(role => (
                        <SelectItem key={role.id} value={role.id}>
                          {role.name} ({role.permissions.length} permissions)
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {copyFromRoleId && roleToCopy && (
                    <div className="text-sm text-muted-foreground">
                      Copied {roleToCopy.permissions.length} permissions from {roleToCopy.name}
                    </div>
                  )}
                </div>

                {/* Permission Matrix */}
                <div className="flex flex-col gap-2">
                  <Label>Permissions *</Label>
                  <PermissionMatrix
                    initialPermissions={formData.permissionIds}
                    onPermissionsChange={(permissionIds) => setFormData({ ...formData, permissionIds })}
                  />
                </div>
              </div>

              <DialogFooter className="mt-6">
                <Button type="button" variant="outline" onClick={handleCancel}>
                  Cancel
                </Button>
                <Button
                  type="submit"
                  disabled={createRole.isPending || updateRole.isPending || formData.permissionIds.length === 0}
                >
                  {createRole.isPending || updateRole.isPending ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      {selectedRole ? 'Updating...' : 'Creating...'}
                    </>
                  ) : (
                    selectedRole ? 'Save Changes' : 'Create Role'
                  )}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>

        {/* Delete Confirmation Dialog */}
        <Dialog open={deleteOpen} onOpenChange={setDeleteOpen}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Delete Role</DialogTitle>
              <DialogDescription>
                Are you sure you want to delete the role &quot;{selectedRole?.name}&quot;? This action cannot be undone.
              </DialogDescription>
            </DialogHeader>
            <DialogFooter>
              <Button variant="outline" onClick={() => setDeleteOpen(false)}>
                Cancel
              </Button>
              <Button variant="destructive" onClick={handleDeleteConfirm} disabled={deleteRole.isPending}>
                {deleteRole.isPending ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Deleting...
                  </>
                ) : (
                  'Delete Role'
                )}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>
    </PermissionGuard>
  );
};

export default RoleManagementPage;
