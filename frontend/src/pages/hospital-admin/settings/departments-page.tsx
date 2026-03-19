'use client';

import { Fragment, useState, useMemo } from 'react';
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
import type { Department } from '@/lib/types/department';
import { DepartmentDialog } from './components/department-dialog';
import { ContentLoader } from '@/components/common/content-loader';
import { toast } from 'sonner';
import { Plus, Search, MoreHorizontal, Building } from 'lucide-react';
import { useAuth } from '@/auth/context/auth-context';
import { useDepartments, useDeleteDepartment, useToggleDepartmentStatus } from '@/lib/api/departments';

export function SettingsDepartmentsPage() {
  const [search, setSearch] = useState('');
  const [selectedDepartment, setSelectedDepartment] = useState<Department | null>(null);
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);

  const { user } = useAuth();
  const { data, isLoading, error } = useDepartments({
    search: search || undefined,
    hospital_id: user?.hospital_id || undefined,
  });

  const deleteMutation = useDeleteDepartment();
  const toggleStatusMutation = useToggleDepartmentStatus();

  const handleDelete = async (department: Department) => {
    if (confirm(`Yakin ingin menghapus departemen "${department.name}"?`)) {
      try {
        await deleteMutation.mutateAsync(department.id);
        toast.success('Departamen berhasil dihapus');
      } catch (error) {
        toast.error('Gagal menghapus departemen');
      }
    }
  };

  const handleToggleStatus = async (department: Department) => {
    try {
      await toggleStatusMutation.mutateAsync(department.id);
      toast.success('Status departamen berhasil diubah');
    } catch (error) {
      toast.error('Gagal mengubah status departamen');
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
                  Departemen
                </h1>
                <p className="text-muted-foreground">
                  Kelola departemen di rumah sakit
                </p>
              </div>
              <Button onClick={() => setIsCreateDialogOpen(true)}>
                <Plus className="size-4 mr-2" />
                Tambah Departemen
              </Button>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Departemen</CardTitle>
              <CardDescription>
                {data?.length || 0} departemen ditemukan
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {/* Search */}
                <div className="relative">
                  <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
                  <Input
                    placeholder="Cari departemen..."
                    className="pl-9"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>

                {isLoading ? (
                  <ContentLoader />
                ) : error ? (
                  <div className="text-center py-8">
                    <p className="text-red-500">Error: {error.message}</p>
                  </div>
                ) : data?.length === 0 ? (
                  <div className="text-center py-12 text-muted-foreground">
                    <Building className="size-12 mx-auto mb-4 opacity-50" />
                    <p>Belum ada departemen yang terdaftar</p>
                    <p className="text-sm mt-2">Klik "Tambah Departemen" untuk membuat departemen baru</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {data?.map((department) => (
                      <div
                        key={department.id}
                        className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                      >
                        <div className="flex items-center gap-4">
                          <div className="size-10 rounded-lg bg-primary/10 flex items-center justify-center">
                            <Building className="size-5 text-primary" />
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h3 className="font-medium">{department.name}</h3>
                              <Badge variant={department.is_active ? "default" : "destructive"}>
                                {department.is_active ? 'Aktif' : 'Nonaktif'}
                              </Badge>
                            </div>
                            <p className="text-sm text-muted-foreground">
                              Kode: {department.code}
                            </p>
                            {department.description && (
                              <p className="text-xs text-muted-foreground line-clamp-1">
                                {department.description}
                              </p>
                            )}
                          </div>
                        </div>

                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="sm">
                              <MoreHorizontal className="size-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem onClick={() => {
                              setSelectedDepartment(department);
                              setIsEditDialogOpen(true);
                            }}>
                              Edit
                            </DropdownMenuItem>
                            <DropdownMenuItem onClick={() => handleToggleStatus(department)}>
                              {department.is_active ? 'Nonaktifkan' : 'Aktifkan'}
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={() => handleDelete(department)}
                              className="text-red-600"
                            >
                              Hapus
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>

      <DepartmentDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
      />

      <DepartmentDialog
        open={isEditDialogOpen}
        onOpenChange={setIsEditDialogOpen}
        mode="edit"
        department={selectedDepartment}
      />
    </Fragment>
  );
}
