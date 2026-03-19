'use client';

import { Fragment, useEffect, useState, useMemo } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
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
import { Separator } from '@/components/ui/separator';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { UserPlus, Search, MoreHorizontal, Mail, Building2, Shield, Users as UsersIcon, Crown, Building, Edit2, Trash2, Users, Power } from 'lucide-react';
import { ContentLoader } from '@/components/common/content-loader';
import { useUsers } from '@/lib/api/users';
import { useDeleteUser, useToggleUserStatus } from '@/lib/api/users';
import { useAuth } from '@/auth/context/auth-context';
import { toast } from 'sonner';
import { UserDialog } from './components/user-dialog';

interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  hospital_id: string | null;
  hospital_name: string | null;
  department: string | null;
  created_at: string;
  roles: Array<{ id: string; name: string }>;
}

type RoleType = 'superadmin' | 'hospital_admin' | 'staff' | 'other';

const getRoleType = (roles: Array<{ name: string }>): RoleType => {
  if (roles.some(r => r.name === 'superadmin')) return 'superadmin';
  if (roles.some(r => r.name === 'hospital_admin')) return 'hospital_admin';
  if (roles.some(r => r.name === 'staff')) return 'staff';
  return 'other';
};

const getRoleBadgeVariant = (roles: Array<{ name: string }>) => {
  if (roles.some(r => r.name === 'superadmin')) return 'destructive';
  if (roles.some(r => r.name === 'hospital_admin')) return 'default';
  return 'secondary';
};

const getRoleIcon = (roles: Array<{ name: string }>) => {
  if (roles.some(r => r.name === 'superadmin')) return <Crown className="w-3 h-3 mr-1" />;
  if (roles.some(r => r.name === 'hospital_admin')) return <Building className="w-3 h-3 mr-1" />;
  return <Shield className="w-3 h-3 mr-1" />;
};

const getInitials = (name: string) => {
  return name
    .split(' ')
    .map(n => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);
};

const formatDate = (dateString: string) => {
  const date = new Date(dateString);
  return new Intl.DateTimeFormat('id-ID', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date);
};

export function SettingsUsersPage() {
  const { user } = useAuth();
  const { data: users = [], isLoading, refetch } = useUsers({
    hospital_id: user?.hospital_id || undefined,
  });
  const deleteMutation = useDeleteUser();
  const toggleStatusMutation = useToggleUserStatus();

  // Determine if current user is superadmin
  const isCurrentUserSuperadmin = useMemo(() => {
    return user?.is_admin === true ||
           user?.role_names?.includes('superadmin') ||
           user?.roles?.some((r: any) => r.name === 'superadmin');
  }, [user]);

  const [searchQuery, setSearchQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [userToDelete, setUserToDelete] = useState<User | null>(null);

  // Filter users by search query, role, and status
  const filteredUsers = useMemo(() => {
    let filtered = users.filter(u => {
      const matchesSearch =
        u.full_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        u.email.toLowerCase().includes(searchQuery.toLowerCase());

      const matchesRole = roleFilter === 'all' || u.roles.some(r => r.name === roleFilter);

      const matchesStatus = statusFilter === 'all' || u.is_active === (statusFilter === 'active');

      return matchesSearch && matchesRole && matchesStatus;
    });

    // Hide superadmin users from non-superadmin viewers (defense in depth)
    if (!isCurrentUserSuperadmin) {
      filtered = filtered.filter(u => !u.roles.some(r => r.name === 'superadmin'));
    }

    return filtered;
  }, [users, searchQuery, roleFilter, statusFilter, isCurrentUserSuperadmin]);

  const getRoleNames = (roles: Array<{ name: string }>) => {
    if (roles.length === 0) return ['No Role'];
    return roles.map(r => r.name);
  };

  // Get unique roles for filter (exclude superadmin for non-superadmin users)
  const allRoles = useMemo(() => {
    const roles = new Set<string>();
    users.forEach(u => {
      u.roles.forEach(r => {
        // Non-superadmin users should not see superadmin role in filter
        if (!isCurrentUserSuperadmin && r.name === 'superadmin') {
          return;
        }
        roles.add(r.name);
      });
    });
    return Array.from(roles).sort();
  }, [users, isCurrentUserSuperadmin]);

  const handleCreateSuccess = () => {
    setIsCreateDialogOpen(false);
    refetch();
  };

  const handleEditSuccess = () => {
    setIsEditDialogOpen(false);
    setSelectedUser(null);
    refetch();
  };

  const handleDeleteClick = (user: User) => {
    setUserToDelete(user);
    setDeleteConfirmOpen(true);
  };

  const handleDeleteConfirm = async () => {
    if (!userToDelete) return;

    try {
      await deleteMutation.mutateAsync(userToDelete.id);
      toast.success('Pengguna berhasil dihapus');
      setDeleteConfirmOpen(false);
      setUserToDelete(null);
    } catch (error: any) {
      const message = error?.response?.data?.detail || 'Gagal menghapus pengguna';
      toast.error(message);
    }
  };

  const handleToggleStatus = async (user: User) => {
    try {
      await toggleStatusMutation.mutateAsync(user.id);
      toast.success(`Pengguna berhasil ${user.is_active ? 'dinonaktifkan' : 'diaktifkan'}`);
    } catch (error: any) {
      const message = error?.response?.data?.detail || 'Gagal mengubah status';
      toast.error(message);
    }
  };

  if (isLoading) {
    return (
      <Container>
        <ContentLoader />
      </Container>
    );
  }

  return (
    <Fragment>
      <Container>
        <div className="space-y-6">
          {/* Header Section */}
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <UsersIcon className="w-6 h-6 text-primary" />
                <h1 className="text-2xl font-semibold tracking-tight">Pengguna</h1>
              </div>
              <p className="text-sm text-muted-foreground">
                Kelola pengguna dan akses di rumah sakit
              </p>
            </div>
            <Button onClick={() => setIsCreateDialogOpen(true)} className="w-full sm:w-auto">
              <UserPlus className="w-4 h-4 mr-2" />
              Tambah User
            </Button>
          </div>

          {/* Filters Card */}
          <Card>
            <CardHeader className="pb-4">
              <CardTitle>Daftar Pengguna</CardTitle>
              <CardDescription>
                Menampilkan {filteredUsers.length} dari {users.length} total pengguna
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex flex-col lg:flex-row gap-4">
                {/* Search Input */}
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <Input
                    placeholder="Cari nama atau email pengguna..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="pl-9 h-10"
                  />
                </div>

                {/* Role Filter */}
                <Select value={roleFilter} onValueChange={setRoleFilter}>
                  <SelectTrigger className="w-full lg:w-48 h-10">
                    <SelectValue placeholder="Filter peran" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">Semua Peran</SelectItem>
                    {allRoles.map(role => (
                      <SelectItem key={role} value={role}>
                        {role.charAt(0).toUpperCase() + role.slice(1).replace('_', ' ')}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                {/* Status Filter */}
                <Select value={statusFilter} onValueChange={setStatusFilter}>
                  <SelectTrigger className="w-full lg:w-48 h-10">
                    <SelectValue placeholder="Filter status" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">Semua Status</SelectItem>
                    <SelectItem value="active">Aktif</SelectItem>
                    <SelectItem value="inactive">Nonaktif</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          {/* Users Table */}
          {filteredUsers.length === 0 ? (
            <Card>
              <CardContent className="py-16">
                <div className="flex flex-col items-center justify-center text-center space-y-4">
                  <div className="rounded-full bg-muted p-4">
                    <UsersIcon className="w-10 h-10 text-muted-foreground/60" />
                  </div>
                  <div className="space-y-2">
                    <h3 className="font-medium text-lg">
                      {searchQuery || roleFilter !== 'all' || statusFilter !== 'all'
                        ? 'Tidak ada pengguna yang sesuai'
                        : 'Belum ada pengguna terdaftar'}
                    </h3>
                    <p className="text-sm text-muted-foreground max-w-sm">
                      {searchQuery || roleFilter !== 'all' || statusFilter !== 'all'
                        ? 'Coba ubah filter atau kata kunci pencarian Anda'
                        : 'Mulai dengan menambahkan pengguna pertama ke sistem'}
                    </p>
                  </div>
                  <Button onClick={() => setIsCreateDialogOpen(true)}>
                    <UserPlus className="w-4 h-4 mr-2" />
                    Tambah User
                  </Button>
                </div>
              </CardContent>
            </Card>
          ) : (
            <Card>
              <CardContent className="p-0">
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b bg-muted/50">
                        <th className="h-12 px-6 text-left align-middle font-medium text-sm text-muted-foreground w-[300px]">
                          Pengguna
                        </th>
                        <th className="h-12 px-6 text-left align-middle font-medium text-sm text-muted-foreground">
                          Kontak
                        </th>
                        <th className="h-12 px-6 text-left align-middle font-medium text-sm text-muted-foreground hidden md:table-cell">
                          Departemen
                        </th>
                        <th className="h-12 px-6 text-left align-middle font-medium text-sm text-muted-foreground">
                          Peran
                        </th>
                        <th className="h-12 px-6 text-left align-middle font-medium text-sm text-muted-foreground">
                          Status
                        </th>
                        <th className="h-12 px-6 text-right align-middle font-medium text-sm text-muted-foreground w-[100px]">
                          Aksi
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredUsers.map((u, idx) => (
                        <tr
                          key={u.id}
                          className={`border-b transition-colors hover:bg-muted/30 ${
                            idx % 2 === 0 ? 'bg-background' : 'bg-muted/5'
                          }`}
                        >
                          <td className="p-4">
                            <div className="flex items-center gap-3">
                              <Avatar className="h-9 w-9 border">
                                <AvatarImage src={`https://avatar.vercel.sh/${u.email}`} alt={u.full_name} />
                                <AvatarFallback className="bg-primary/10 text-primary text-xs font-medium">
                                  {getInitials(u.full_name)}
                                </AvatarFallback>
                              </Avatar>
                              <div>
                                <p className="font-medium text-sm">{u.full_name}</p>
                                <p className="text-xs text-muted-foreground truncate max-w-[200px]">
                                  {u.email}
                                </p>
                              </div>
                            </div>
                          </td>
                          <td className="p-4">
                            <div className="flex items-center gap-2 text-sm text-muted-foreground">
                              <Mail className="w-4 h-4" />
                              <span className="truncate">{u.email}</span>
                            </div>
                          </td>
                          <td className="p-4 hidden md:table-cell">
                            <div className="flex items-center gap-2 text-sm">
                              <Building2 className="w-4 h-4 text-muted-foreground" />
                              <span>{u.department || '-'}</span>
                            </div>
                          </td>
                          <td className="p-4">
                            <div className="flex flex-wrap gap-1">
                              {getRoleNames(u.roles).map((role, i) => (
                                <Badge
                                  key={i}
                                  variant={getRoleBadgeVariant(u.roles)}
                                  className="text-xs font-normal px-2 py-0.5"
                                >
                                  {getRoleIcon(u.roles)}
                                  {role.charAt(0).toUpperCase() + role.slice(1).replace('_', ' ')}
                                </Badge>
                              ))}
                            </div>
                          </td>
                          <td className="p-4">
                            <Badge
                              variant={u.is_active ? 'default' : 'destructive'}
                              className={
                                u.is_active
                                  ? 'bg-green-500/10 text-green-600 hover:bg-green-500/20 border-green-500/20'
                                  : 'bg-red-500/10 text-red-600 hover:bg-red-500/20 border-red-500/20'
                              }
                            >
                              {u.is_active ? 'Aktif' : 'Nonaktif'}
                            </Badge>
                          </td>
                          <td className="p-4 text-right">
                            <DropdownMenu>
                              <DropdownMenuTrigger asChild>
                                <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                                  <MoreHorizontal className="w-4 h-4" />
                                </Button>
                              </DropdownMenuTrigger>
                              <DropdownMenuContent align="end">
                                <DropdownMenuItem onClick={() => setSelectedUser(u) || setIsEditDialogOpen(true)}>
                                  <Edit2 className="w-4 h-4 mr-2" />
                                  Edit Profil
                                </DropdownMenuItem>
                                <DropdownMenuItem onClick={() => handleToggleStatus(u)}>
                                  <Power className="w-4 h-4 mr-2" />
                                  {u.is_active ? 'Nonaktifkan' : 'Aktifkan'}
                                </DropdownMenuItem>
                                <Separator className="my-1" />
                                <DropdownMenuItem
                                  className="text-red-600"
                                  onClick={() => handleDeleteClick(u)}
                                >
                                  <Trash2 className="w-4 h-4 mr-2" />
                                  Hapus
                                </DropdownMenuItem>
                              </DropdownMenuContent>
                            </DropdownMenu>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </Container>

      {/* Create User Dialog */}
      <UserDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
        onSuccess={handleCreateSuccess}
      />

      {/* Edit User Dialog */}
      <UserDialog
        open={isEditDialogOpen}
        onOpenChange={setIsEditDialogOpen}
        mode="edit"
        user={selectedUser}
        onSuccess={handleEditSuccess}
      />

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={deleteConfirmOpen} onOpenChange={setDeleteConfirmOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Hapus Pengguna?</AlertDialogTitle>
            <AlertDialogDescription>
              Tindakan ini akan menghapus pengguna "{userToDelete?.full_name}" permanen. Tidak dapat dibatalkan.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Batal</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDeleteConfirm}
              className="bg-red-600 hover:bg-red-700"
              disabled={deleteMutation.isPending}
            >
              {deleteMutation.isPending ? 'Menghapus...' : 'Hapus'}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </Fragment>
  );
}
