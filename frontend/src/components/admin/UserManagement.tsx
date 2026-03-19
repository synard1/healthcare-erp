'use client';

import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { Plus, Search, Edit, Trash2, Loader2, Mail, Building2, Shield, User, Power, Key } from 'lucide-react';

import { usersApi, rolesApi, hospitalsApi, productsApi, UserCreate, UserUpdate } from '@/api/users';
import { useCreateUser, useUpdateUser, useDeleteUser, useResetPassword } from '@/hooks/use-users';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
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
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Separator } from '@/components/ui/separator';

// ===== MultiSelect Components =====
interface MultiSelectProps<T extends { id: string; name: string }> {
  value: string[];
  onChange: (values: string[]) => void;
  items: T[];
  getLabel?: (item: T) => string;
  placeholder?: string;
  searchPlaceholder?: string;
  disabled?: boolean;
}

function MultiSelect<T extends { id: string; name: string }>({
  value,
  onChange,
  items,
  getLabel = (item) => item.name,
  placeholder = "Select items...",
  searchPlaceholder = "Search...",
  disabled = false,
}: MultiSelectProps<T>) {
  const [open, setOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const filteredItems = items.filter(item =>
    getLabel(item).toLowerCase().includes(searchQuery.toLowerCase())
  );

  const selectedItems = items.filter(item => value.includes(item.id));

  const toggleItem = (itemId: string) => {
    if (value.includes(itemId)) {
      onChange(value.filter(id => id !== itemId));
    } else {
      onChange([...value, itemId]);
    }
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <div className="relative">
          <Input
            placeholder={placeholder}
            value={selectedItems.map(getLabel).join(', ')}
            readOnly
            className="cursor-pointer"
            onClick={() => !disabled && setOpen(true)}
          />
        </div>
      </PopoverTrigger>
      <PopoverContent className="w-[300px] p-0" align="start">
        <div className="p-2">
          <Input
            placeholder={searchPlaceholder}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="mb-2"
          />
        </div>
        <Separator />
        <ScrollArea className="max-h-[250px]">
          <div className="p-2 space-y-1">
            {filteredItems.length === 0 ? (
              <div className="text-center text-sm text-muted-foreground py-4">
                No items found
              </div>
            ) : (
              filteredItems.map(item => {
                const isSelected = value.includes(item.id);
                return (
                  <div
                    key={item.id}
                    className={`flex items-center gap-3 p-2 rounded-md cursor-pointer transition-colors ${
                      isSelected ? 'bg-primary/10' : 'hover:bg-muted'
                    }`}
                    onClick={() => toggleItem(item.id)}
                  >
                    <Checkbox
                      checked={isSelected}
                      onCheckedChange={() => toggleItem(item.id)}
                      onClick={(e) => e.stopPropagation()}
                    />
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium truncate">
                        {getLabel(item)}
                      </div>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </ScrollArea>
      </PopoverContent>
    </Popover>
  );
}

interface RoleMultiSelectProps {
  value: string[];
  onChange: (roles: string[]) => void;
  roles: RoleResponse[];
}

const RoleMultiSelect = ({ value, onChange, roles }: RoleMultiSelectProps) => {
  return (
    <MultiSelect
      value={value}
      onChange={onChange}
      items={roles}
      getLabel={(role) => role.name.replace(/_/g, ' ')}
      placeholder="Select roles..."
      searchPlaceholder="Search roles..."
    />
  );
};

interface ProductMultiSelectProps {
  value: string[];
  onChange: (products: string[]) => void;
  products: ProductResponse[];
  disabled?: boolean;
}

const ProductMultiSelect = ({ value, onChange, products, disabled }: ProductMultiSelectProps) => {
  return (
    <MultiSelect
      value={value}
      onChange={onChange}
      items={products}
      getLabel={(product) => product.name}
      placeholder="Select products..."
      searchPlaceholder="Search products..."
      disabled={disabled}
    />
  );
};

// ===== User Dialog Component =====
interface UserDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  user?: any;
  isSuperadmin?: boolean;
  availableHospitals?: Array<{ id: string; name: string }>;
  initialHospitalId?: string;
  showProductAccess?: boolean;
}

export const UserDialog = ({
  open,
  onOpenChange,
  mode,
  user,
  isSuperadmin = false,
  availableHospitals = [],
  initialHospitalId = '',
  showProductAccess = true,
}: UserDialogProps) => {
  const queryClient = useQueryClient();
  const [formData, setFormData] = useState({
    email: '',
    full_name: '',
    password: '',
    role_names: [] as string[],
    hospital_id: initialHospitalId,
    department: '',
    product_ids: [] as string[],
  });

  const { data: roles = [] } = useQuery({
    queryKey: ['roles'],
    queryFn: () => rolesApi.list(),
    enabled: open,
  });

  const { data: products = [] } = useQuery({
    queryKey: ['products'],
    queryFn: () => productsApi.list(),
    enabled: open && showProductAccess,
  });

  const { data: hospitals = [] } = useQuery({
    queryKey: ['hospitals'],
    queryFn: () => hospitalsApi.list(),
    enabled: open && isSuperadmin,
  });

  const createUser = useCreateUser();
  const updateUser = useUpdateUser();

  useEffect(() => {
    if (user && mode === 'edit') {
      setFormData({
        email: user.email || '',
        full_name: user.full_name || '',
        password: '',
        role_names: user.roles?.map((r: any) => r.name) || [],
        hospital_id: user.hospital_id || '',
        department: user.department || '',
        product_ids: [], // Would need user licenses API
      });
    } else {
      setFormData({
        email: '',
        full_name: '',
        password: '',
        role_names: [],
        hospital_id: initialHospitalId,
        department: '',
        product_ids: [],
      });
    }
  }, [user, mode, initialHospitalId]);

  const isSubmitting = createUser.isPending || updateUser.isPending;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Only validate password for create mode
    if (mode === 'create' && !formData.password) {
      toast.error('Password is required for new users');
      return;
    }

    try {
      const payload: UserCreate | UserUpdate = {
        email: formData.email,
        full_name: formData.full_name,
        role_names: formData.role_names,
        hospital_id: formData.hospital_id || undefined,
        department: formData.department || undefined,
      };

      if (mode === 'create') {
        payload.password = formData.password;
        payload.product_ids = formData.product_ids;
      } else {
        // For edit, only include password if provided
        if (formData.password) {
          (payload as UserUpdate).password = formData.password;
        }
        (payload as UserUpdate).product_ids = formData.product_ids;
      }

      if (mode === 'create') {
        await createUser.mutateAsync(payload as UserCreate);
        toast.success('User created successfully');
      } else {
        await updateUser.mutateAsync({ id: user.id, ...payload });
        toast.success('User updated successfully');
      }

      onOpenChange(false);
      queryClient.invalidateQueries({ queryKey: ['users'] });
    } catch (error: any) {
      console.error('User save error:', error);
      const message = error?.response?.data?.detail || 'Failed to save user';
      toast.error(message);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[600px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>
            {mode === 'create' ? 'Create New User' : 'Edit User'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Add a new user to the system. Assign roles and permissions.'
              : 'Update user information and permissions.'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            {/* Email */}
            <div className="space-y-2">
              <Label htmlFor="email">Email *</Label>
              <Input
                id="email"
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                placeholder="user@example.com"
                required
              />
            </div>

            {/* Full Name */}
            <div className="space-y-2">
              <Label htmlFor="full_name">Full Name *</Label>
              <Input
                id="full_name"
                value={formData.full_name}
                onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                placeholder="John Doe"
                required
              />
            </div>
          </div>

          {/* Password */}
          <div className="space-y-2">
            <Label htmlFor="password">
              {mode === 'create' ? 'Password *' : 'New Password (leave blank to keep current)'}
            </Label>
            <Input
              id="password"
              type="password"
              value={formData.password}
              onChange={(e) => setFormData({ ...formData, password: e.target.value })}
              placeholder={mode === 'create' ? 'Enter password' : 'Enter new password to change'}
              required={mode === 'create'}
              minLength={8}
            />
            {mode === 'edit' && (
              <p className="text-xs text-muted-foreground">
                Leave blank to keep the current password.
              </p>
            )}
          </div>

          {/* Roles */}
          <div className="space-y-2">
            <Label>Roles *</Label>
            <RoleMultiSelect
              value={formData.role_names}
              onChange={(role_names) => setFormData({ ...formData, role_names })}
              roles={roles}
            />
            <p className="text-xs text-muted-foreground">
              Select one or more roles for this user.
            </p>
          </div>

          {/* Hospital (Superadmin only) */}
          {isSuperadmin && (
            <div className="space-y-2">
              <Label>Hospital</Label>
              <Select
                value={formData.hospital_id}
                onValueChange={(hospital_id) => setFormData({ ...formData, hospital_id })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select a hospital (optional)" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">No hospital (platform-wide access)</SelectItem>
                  {hospitals.map((h: any) => (
                    <SelectItem key={h.id} value={h.id}>
                      {h.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-muted-foreground">
                Assign a hospital to restrict user access to that hospital only.
              </p>
            </div>
          )}

          {/* Department */}
          <div className="space-y-2">
            <Label htmlFor="department">Department</Label>
            <Input
              id="department"
              value={formData.department}
              onChange={(e) => setFormData({ ...formData, department: e.target.value })}
              placeholder="e.g., Cardiology, Emergency, Pharmacy"
            />
          </div>

          {/* Product Access (Superadmin only) */}
          {showProductAccess && (
            <div className="space-y-2">
              <Label>Product Licenses</Label>
              <ProductMultiSelect
                value={formData.product_ids}
                onChange={(product_ids) => setFormData({ ...formData, product_ids })}
                products={products}
                disabled={mode === 'edit'} // Edit mode disabled - would need separate API
              />
              <p className="text-xs text-muted-foreground">
                Assign product licenses to this user.
              </p>
            </div>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  {mode === 'create' ? 'Creating...' : 'Saving...'}
                </>
              ) : (
                mode === 'create' ? 'Create User' : 'Save Changes'
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};

// ===== Main User Management Component =====
interface UserManagementProps {
  isSuperadmin?: boolean;
  availableHospitals?: Array<{ id: string; name: string }>;
  initialHospitalId?: string;
  showProductAccess?: boolean;
  onUserCreated?: () => void;
  onUserUpdated?: () => void;
}

export const UserManagement: React.FC<UserManagementProps> = ({
  isSuperadmin = false,
  availableHospitals = [],
  initialHospitalId = '',
  showProductAccess = true,
  onUserCreated,
  onUserUpdated,
}) => {
  const queryClient = useQueryClient();
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedHospitalFilter, setSelectedHospitalFilter] = useState(initialHospitalId);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [dialogMode, setDialogMode] = useState<'create' | 'edit'>('create');
  const [selectedUser, setSelectedUser] = useState<any>(null);

  // Fetch users with filters
  const { data: users = [], isLoading: usersLoading } = useQuery({
    queryKey: ['users', selectedHospitalFilter],
    queryFn: () => usersApi.list({ hospital_id: selectedHospitalFilter || undefined }),
    enabled: true,
  });

  // Fetch roles for display
  const { data: roles = [] } = useQuery({
    queryKey: ['roles'],
    queryFn: () => rolesApi.list(),
  });

  const deleteUser = useDeleteUser();
  const resetPassword = useResetPassword();

  // Filter by search query
  const filteredUsers = useMemo(() => {
    if (!searchQuery.trim()) return users;

    const query = searchQuery.toLowerCase();
    return users.filter((user: any) =>
      user.email?.toLowerCase().includes(query) ||
      user.full_name?.toLowerCase().includes(query) ||
      user.department?.toLowerCase().includes(query)
    );
  }, [users, searchQuery]);

  const handleCreateUser = () => {
    setDialogMode('create');
    setSelectedUser(null);
    setDialogOpen(true);
  };

  const handleEditUser = (user: any) => {
    setDialogMode('edit');
    setSelectedUser(user);
    setDialogOpen(true);
  };

  const handleDeleteUser = async (user: any) => {
    if (!confirm(`Are you sure you want to delete user "${user.email}"?`)) {
      return;
    }

    try {
      await deleteUser.mutateAsync(user.id);
      toast.success('User deleted successfully');
      queryClient.invalidateQueries({ queryKey: ['users'] });
    } catch (error: any) {
      const message = error?.response?.data?.detail || 'Failed to delete user';
      toast.error(message);
    }
  };

  const handleResetPassword = async (user: any) => {
    if (!confirm(`Send password reset email to ${user.email}?`)) {
      return;
    }

    try {
      const result = await resetPassword.mutateAsync(user.email);
      toast.success('Password reset email sent');
    } catch (error: any) {
      const message = error?.response?.data?.detail || 'Failed to send reset email';
      toast.error(message);
    }
  };

  const getRoleBadgeVariant = (roleName: string) => {
    if (roleName === 'superadmin') return 'destructive';
    if (roleName === 'hospital_admin') return 'default';
    return 'secondary';
  };

  return (
    <div className="space-y-4">
      {/* Toolbar */}
      <div className="flex flex-col sm:flex-row gap-4 items-start sm:items-center justify-between">
        {/* Search */}
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search users..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-8"
          />
        </div>

        {/* Hospital Filter (Superadmin only) */}
        {isSuperadmin && availableHospitals.length > 0 && (
          <Select
            value={selectedHospitalFilter}
            onValueChange={setSelectedHospitalFilter}
          >
            <SelectTrigger className="w-[200px]">
              <SelectValue placeholder="Filter by hospital" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="">All Hospitals</SelectItem>
              {availableHospitals.map((hospital) => (
                <SelectItem key={hospital.id} value={hospital.id}>
                  {hospital.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        )}

        {/* Create Button */}
        <Button onClick={handleCreateUser}>
          <Plus className="mr-2 h-4 w-4" />
          Add User
        </Button>
      </div>

      {/* Users Table */}
      <Card>
        <CardContent className="p-0">
          {usersLoading ? (
            <div className="flex items-center justify-center p-8">
              <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
          ) : filteredUsers.length === 0 ? (
            <div className="flex flex-col items-center justify-center p-8 text-muted-foreground">
              <User className="h-12 w-12 mb-2" />
              <p>No users found</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b bg-muted/50">
                    <th className="px-4 py-3 text-left text-sm font-medium text-muted-foreground">
                      User
                    </th>
                    <th className="px-4 py-3 text-left text-sm font-medium text-muted-foreground">
                      Roles
                    </th>
                    {isSuperadmin && (
                      <th className="px-4 py-3 text-left text-sm font-medium text-muted-foreground">
                        Hospital
                      </th>
                    )}
                    <th className="px-4 py-3 text-left text-sm font-medium text-muted-foreground">
                      Department
                    </th>
                    <th className="px-4 py-3 text-right text-sm font-medium text-muted-foreground">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {filteredUsers.map((user: any) => (
                    <tr key={user.id} className="border-b hover:bg-muted/30">
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-3">
                          <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center">
                            <User className="h-4 w-4 text-primary" />
                          </div>
                          <div>
                            <div className="font-medium">{user.full_name || 'No name'}</div>
                            <div className="text-sm text-muted-foreground">{user.email}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {user.roles?.map((role: any) => (
                            <Badge key={role.id} variant={getRoleBadgeVariant(role.name)}>
                              {role.name.replace(/_/g, ' ')}
                            </Badge>
                          )) || (
                            <span className="text-sm text-muted-foreground">No roles</span>
                          )}
                        </div>
                      </td>
                      {isSuperadmin && (
                        <td className="px-4 py-3">
                          <span className="text-sm">
                            {user.hospital?.name || (
                              <span className="text-muted-foreground">Platform-wide</span>
                            )}
                          </span>
                        </td>
                      )}
                      <td className="px-4 py-3">
                        <span className="text-sm text-muted-foreground">
                          {user.department || '-'}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-2">
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleEditUser(user)}
                            title="Edit user"
                          >
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleResetPassword(user)}
                            title="Reset password"
                          >
                            <Key className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleDeleteUser(user)}
                            title="Delete user"
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* User Dialog */}
      <UserDialog
        open={dialogOpen}
        onOpenChange={(open) => {
          setDialogOpen(open);
          if (!open) {
            setSelectedUser(null);
          }
        }}
        mode={dialogMode}
        user={selectedUser}
        isSuperadmin={isSuperadmin}
        availableHospitals={availableHospitals}
        initialHospitalId={initialHospitalId}
        showProductAccess={showProductAccess}
      />
    </div>
  );
};

export default UserManagement;
