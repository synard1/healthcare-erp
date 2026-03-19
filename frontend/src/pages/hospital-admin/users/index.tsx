'use client';

import { Fragment, useState } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useUsers } from '@/lib/api/users';
import { useRoles, useAssignRolesToUser, useRemoveRoleFromUser } from '@/lib/api/roles';
import { useAuth } from '@/auth/context/auth-context';
import type { User } from '@/lib/types/user';
import { UserDialog } from './components/user-dialog';
import { ContentLoader } from '@/components/common/content-loader';
import { toast } from 'sonner';
import { Plus, Search, MoreHorizontal, UserCog, Shield, X } from 'lucide-react';
import { useState } from 'react';

export function UsersPage() {
  const [search, setSearch] = useState('');
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);
  const [roleManagementUser, setRoleManagementUser] = useState<User | null>(null);
  const [selectedRoles, setSelectedRoles] = useState<string[]>([]);

  const { user: currentUser } = useAuth();

  const { data: users, isLoading, error } = useUsers({
    search: search || undefined,
    hospital_id: currentUser?.hospital_id || undefined,
  });

  const assignRolesMutation = useAssignRolesToUser();
  const removeRoleMutation = useRemoveRoleFromUser();

  const handleAssignRoles = async (userId: string) => {
    try {
      await assignRolesMutation.mutateAsync({
        userId,
        roleIds: selectedRoles.map(id => id),
      });
      toast.success('Roles assigned successfully');
      setRoleManagementUser(null);
      setSelectedRoles([]);
    } catch (error) {
      toast.error('Failed to assign roles');
    }
  };

  const handleRemoveRole = async (userId: string, roleId: string) => {
    try {
      await removeRoleMutation.mutateAsync({ userId, roleId });
      toast.success('Role removed successfully');
    } catch (error) {
      toast.error('Failed to remove role');
    }
  };

  const getRoleBadgeColor = (roleName: string) => {
    switch (roleName) {
      case 'superadmin':
        return 'destructive';
      case 'doctor':
        return 'default';
      case 'nurse':
        return 'secondary';
      default:
        return 'outline';
    }
  };

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-foreground">
                  User Management
                </h1>
                <p className="text-muted-foreground">
                  Manage users, roles, and permissions for your hospital
                </p>
              </div>
              <Button onClick={() => setIsCreateDialogOpen(true)}>
                <Plus className="size-4 mr-2" />
                Add User
              </Button>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Users</CardTitle>
              <CardDescription>
                View and manage all users in your organization
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-center gap-4 mb-4">
                <div className="relative flex-1">
                  <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                  <Input
                    placeholder="Search by name or email..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    className="pl-8"
                  />
                </div>
              </div>

              {isLoading && <ContentLoader />}

              {error && (
                <div className="text-red-500 text-center py-4">
                  Failed to load users: {error.message}
                </div>
              )}

              {!isLoading && !error && users && users.length === 0 && (
                <div className="text-center py-8 text-muted-foreground">
                  No users found. Create your first user to get started.
                </div>
              )}

              {!isLoading && !error && users && users.length > 0 && (
                <div className="rounded-md border">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b bg-muted/50">
                        <th className="p-3 text-left font-medium text-sm">Name</th>
                        <th className="p-3 text-left font-medium text-sm">Email</th>
                        <th className="p-3 text-left font-medium text-sm">Department</th>
                        <th className="p-3 text-left font-medium text-sm">Roles</th>
                        <th className="p-3 text-left font-medium text-sm">Status</th>
                        <th className="p-3 text-right font-medium text-sm">Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {users.map((user) => (
                        <tr key={user.id} className="border-b">
                          <td className="p-3">{user.full_name}</td>
                          <td className="p-3">{user.email}</td>
                          <td className="p-3">{user.department || '-'}</td>
                          <td className="p-3">
                            <div className="flex flex-wrap gap-1">
                              {user.roles && user.roles.length > 0 ? (
                                user.roles.map((role) => (
                                  <Badge key={role.id} variant={getRoleBadgeColor(role.name) as any}>
                                    {role.name}
                                  </Badge>
                                ))
                              ) : (
                                <span className="text-muted-foreground text-sm">No roles</span>
                              )}
                            </div>
                          </td>
                          <td className="p-3">
                            <Badge variant={user.is_active ? 'default' : 'secondary'}>
                              {user.is_active ? 'Active' : 'Inactive'}
                            </Badge>
                          </td>
                          <td className="p-3 text-right">
                            <DropdownMenu>
                              <DropdownMenuTrigger asChild>
                                <Button variant="ghost" size="sm">
                                  <MoreHorizontal className="h-4 w-4" />
                                </Button>
                              </DropdownMenuTrigger>
                              <DropdownMenuContent align="end">
                                <DropdownMenuItem onClick={() => { setSelectedUser(user); setIsEditDialogOpen(true); }}>
                                  Edit User
                                </DropdownMenuItem>
                                <DropdownMenuItem onClick={() => { setRoleManagementUser(user); setSelectedRoles(user.roles?.map(r => r.id) || []); }}>
                                  <UserCog className="h-4 w-4 mr-2" />
                                  Manage Roles
                                </DropdownMenuItem>
                              </DropdownMenuContent>
                            </DropdownMenu>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </Container>

      {/* Create User Dialog */}
      <UserDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
        onSuccess={() => {
          setIsCreateDialogOpen(false);
          toast.success('User created successfully');
        }}
      />

      {/* Edit User Dialog */}
      {selectedUser && (
        <UserDialog
          open={isEditDialogOpen}
          onOpenChange={(open) => {
            setIsEditDialogOpen(open);
            if (!open) setSelectedUser(null);
          }}
          mode="edit"
          userId={selectedUser.id}
          onSuccess={() => {
            setIsEditDialogOpen(false);
            setSelectedUser(null);
            toast.success('User updated successfully');
          }}
        />
      )}

      {/* Role Management Dialog */}
      {roleManagementUser && (
        <RoleManagementDialog
          open={!!roleManagementUser}
          onOpenChange={(open) => {
            if (!open) {
              setRoleManagementUser(null);
              setSelectedRoles([]);
            }
          }}
          userId={roleManagementUser.id}
          userName={roleManagementUser.full_name}
          currentRoles={roleManagementUser.roles?.map(r => r.id) || []}
          availableRoles={[]} // Will be loaded from API
          selectedRoles={selectedRoles}
          onRolesChange={setSelectedRoles}
          onAssign={handleAssignRoles}
          onRemoveRole={(roleId) => handleRemoveRole(roleManagementUser.id, roleId)}
        />
      )}
    </Fragment>
  );
}

// ==================== ROLE MANAGEMENT DIALOG ====================

interface RoleManagementDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  userId: string;
  userName: string;
  currentRoles: string[];
  availableRoles: any[];
  selectedRoles: string[];
  onRolesChange: (roles: string[]) => void;
  onAssign: () => Promise<void>;
  onRemoveRole: (roleId: string) => Promise<void>;
}

function RoleManagementDialog({
  open,
  onOpenChange,
  userId,
  userName,
  currentRoles,
  availableRoles,
  selectedRoles,
  onRolesChange,
  onAssign,
  onRemoveRole,
}: RoleManagementDialogProps) {
  const { data: rolesData } = useRoles();

  const handleToggleRole = (roleId: string) => {
    if (selectedRoles.includes(roleId)) {
      onRolesChange(selectedRoles.filter(id => id !== roleId));
    } else {
      onRolesChange([...selectedRoles, roleId]);
    }
  };

  const handleAssign = async () => {
    await onAssign();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-background rounded-lg shadow-lg w-full max-w-lg p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold">Manage Roles</h2>
            <p className="text-sm text-muted-foreground">
              Assign roles to {userName}
            </p>
          </div>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)}>
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="space-y-4">
          <div>
            <label className="text-sm font-medium mb-2 block">Available Roles</label>
            <div className="space-y-2 max-h-64 overflow-y-auto border rounded-md p-2">
              {rolesData?.map((role) => (
                <div key={role.id} className="flex items-center justify-between p-2 hover:bg-muted rounded">
                  <div className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      id={`role-${role.id}`}
                      checked={selectedRoles.includes(role.id)}
                      onChange={() => handleToggleRole(role.id)}
                      className="rounded"
                    />
                    <label htmlFor={`role-${role.id}`} className="text-sm">
                      {role.name}
                      {role.description && (
                        <span className="text-muted-foreground"> - {role.description}</span>
                      )}
                    </label>
                  </div>
                  {currentRoles.includes(role.id) && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => onRemoveRole(role.id)}
                      className="h-7 px-2"
                    >
                      <X className="h-3 w-3" />
                    </Button>
                  )}
                </div>
              )) || (
                <div className="text-center py-4 text-muted-foreground">
                  No roles available
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-2 pt-4">
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={handleAssign} disabled={assignRolesMutation.isPending}>
            {assignRolesMutation.isPending ? 'Saving...' : 'Save Changes'}
          </Button>
        </div>
      </div>
    </div>
  );
}
