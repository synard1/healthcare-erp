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
import { useStaff, useDeleteStaff } from '@/lib/api/staff';
import { useDepartments } from '@/lib/api/departments';
import { useAuth } from '@/auth/context/auth-context';
import type { Staff } from '@/lib/types/staff';
import { StaffDialog } from './components/staff-dialog';
import { ContentLoader } from '@/components/common/content-loader';
import { toast } from 'sonner';
import { Plus, Search, MoreHorizontal, Users } from 'lucide-react';

export function StaffPage() {
  const [search, setSearch] = useState('');
  const [departmentFilter, setDepartmentFilter] = useState<string>('all');
  const [selectedStaff, setSelectedStaff] = useState<Staff | null>(null);
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);

  const { user } = useAuth();
  const { data: departments } = useDepartments({ hospital_id: user?.hospital_id || undefined });

  const { data, isLoading, error } = useStaff({
    search: search || undefined,
    department_id: departmentFilter === 'all' ? undefined : departmentFilter,
    hospital_id: user?.hospital_id || undefined,
  });

  const deleteMutation = useDeleteStaff();

  const handleDelete = async (staff: Staff) => {
    if (confirm(`Yakin ingin menghapus data pegawai "${staff.full_name}"?`)) {
      try {
        await deleteMutation.mutateAsync(staff.id);
        toast.success('Data pegawai berhasil dihapus');
      } catch (error) {
        toast.error('Gagal menghapus data pegawai');
      }
    }
  };

  const getDepartmentName = (departmentId?: string) => {
    if (!departmentId) return '-';
    const dept = departments?.find((d) => d.id === departmentId);
    return dept?.name || '-';
  };

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-foreground">
                  Pegawai
                </h1>
                <p className="text-muted-foreground">
                  Kelola data pegawai rumah sakit
                </p>
              </div>
              <Button onClick={() => setIsCreateDialogOpen(true)}>
                <Plus className="size-4 mr-2" />
                Tambah Pegawai
              </Button>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Cari Pegawai</CardTitle>
              <CardDescription>Cari pegawai berdasarkan nama, NIP, atau email</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="relative">
                  <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
                  <Input
                    placeholder="Ketik nama, NIP, atau email..."
                    className="pl-9"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>
                <div>
                  <select
                    className="w-full p-2 border rounded-md"
                    value={departmentFilter}
                    onChange={(e) => setDepartmentFilter(e.target.value)}
                  >
                    <option value="all">Semua Departemen</option>
                    {departments?.map((dept) => (
                      <option key={dept.id} value={dept.id}>
                        {dept.name} ({dept.code})
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Pegawai</CardTitle>
              <CardDescription>
                {data?.length || 0} pegawai ditemukan
              </CardDescription>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <ContentLoader />
              ) : error ? (
                <div className="text-center py-8">
                  <p className="text-red-500">Error: {error.message}</p>
                </div>
              ) : data?.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <Users className="size-12 mx-auto mb-4 opacity-50" />
                  <p>Belum ada data pegawai</p>
                  <p className="text-sm mt-2">Klik "Tambah Pegawai" untuk membuat data pegawai baru</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {data?.map((staff) => (
                    <div
                      key={staff.id}
                      className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                    >
                      <div className="flex items-center gap-4">
                        <div className="size-10 rounded-lg bg-primary/10 flex items-center justify-center">
                          <Users className="size-5 text-primary" />
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="font-medium">{staff.full_name}</h3>
                            {staff.nip && (
                              <Badge variant="outline">NIP: {staff.nip}</Badge>
                            )}
                            <Badge variant={staff.is_active ? "default" : "destructive"}>
                              {staff.is_active ? 'Aktif' : 'Nonaktif'}
                            </Badge>
                          </div>
                          <p className="text-sm text-muted-foreground">
                            {staff.position && `${staff.position} • `}
                            {getDepartmentName(staff.department_id)}
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {staff.email || staff.phone || 'Tidak ada kontak'}
                          </p>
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
                            setSelectedStaff(staff);
                            setIsEditDialogOpen(true);
                          }}>
                            Edit
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            onClick={() => handleDelete(staff)}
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
            </CardContent>
          </Card>
        </div>
      </Container>

      <StaffDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
      />

      <StaffDialog
        open={isEditDialogOpen}
        onOpenChange={setIsEditDialogOpen}
        mode="edit"
        staff={selectedStaff}
      />
    </Fragment>
  );
}
