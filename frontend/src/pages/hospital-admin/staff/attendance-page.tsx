'use client';

import { Fragment, useState } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useAttendance, useDeleteAttendance } from '@/lib/api/attendance';
import { useStaff } from '@/lib/api/staff';
import { useAuth } from '@/auth/context/auth-context';
import type { Attendance } from '@/lib/types/attendance';
import { AttendanceDialog } from './components/attendance-dialog';
import { ContentLoader } from '@/components/common/content-loader';
import { toast } from 'sonner';
import { Plus, Search, MoreHorizontal, Calendar, User, Filter } from 'lucide-react';

export function StaffAttendancePage() {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [dateFrom, setDateFrom] = useState<string>('');
  const [dateTo, setDateTo] = useState<string>('');
  const [selectedAttendance, setSelectedAttendance] = useState<Attendance | null>(null);
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);

  const { user } = useAuth();

  const { data: staffList } = useStaff({ hospital_id: user?.hospital_id || undefined });

  const { data, isLoading, error } = useAttendance({
    search: search || undefined,
    status: statusFilter === 'all' ? undefined : statusFilter,
    date_from: dateFrom || undefined,
    date_to: dateTo || undefined,
    hospital_id: user?.hospital_id || undefined,
  });

  const deleteMutation = useDeleteAttendance();

  const handleDelete = async (attendance: Attendance) => {
    if (confirm(`Yakin ingin menghapus catatan absensi tanggal ${attendance.date}?`)) {
      try {
        await deleteMutation.mutateAsync(attendance.id);
        toast.success('Data absensi berhasil dihapus');
      } catch (error) {
        toast.error('Gagal menghapus data absensi');
      }
    }
  };

  const getStaffName = (staffId: string) => {
    const staff = staffList?.find((s) => s.id === staffId);
    return staff?.full_name || '-';
  };

  const getStatusBadge = (status: string) => {
    const variants: Record<string, any> = {
      present: 'default',
      absent: 'destructive',
      late: 'secondary',
      leave: 'outline',
      sick: 'destructive',
    };
    return variants[status] || 'outline';
  };

  const ATTENDANCE_STATUSES = [
    { value: 'all', label: 'Semua Status' },
    { value: 'present', label: 'Hadir' },
    { value: 'absent', label: 'Absen' },
    { value: 'late', label: 'Terlambat' },
    { value: 'leave', label: 'Cuti' },
    { value: 'sick', label: 'Sakit' },
  ];

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-foreground">
                  Absensi Pegawai
                </h1>
                <p className="text-muted-foreground">
                  Kelola catatan kehadiran pegawai
                </p>
              </div>
              <Button onClick={() => setIsCreateDialogOpen(true)}>
                <Plus className="size-4 mr-2" />
                Tambah Absensi
              </Button>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Filter Absensi</CardTitle>
              <CardDescription>Filter berdasarkan pencarian, status, atau rentang tanggal</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="relative">
                  <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
                  <Input
                    placeholder="Cari pegawai..."
                    className="pl-9"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>
                <div>
                  <select
                    className="w-full p-2 border rounded-md"
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                  >
                    {ATTENDANCE_STATUSES.map((s) => (
                      <option key={s.value} value={s.value}>
                        {s.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <Label htmlFor="date_from">Dari Tanggal</Label>
                  <Input
                    id="date_from"
                    type="date"
                    value={dateFrom}
                    onChange={(e) => setDateFrom(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="date_to">Sampai Tanggal</Label>
                  <Input
                    id="date_to"
                    type="date"
                    value={dateTo}
                    onChange={(e) => setDateTo(e.target.value)}
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Absensi</CardTitle>
              <CardDescription>
                {data?.length || 0} catatan absensi ditemukan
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
                  <Calendar className="size-12 mx-auto mb-4 opacity-50" />
                  <p>Belum ada data absensi</p>
                  <p className="text-sm mt-2">Klik "Tambah Absensi" untuk mencatat kehadiran</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {data?.map((attendance) => (
                    <div
                      key={attendance.id}
                      className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                    >
                      <div className="flex items-center gap-4">
                        <div className="size-10 rounded-lg bg-primary/10 flex items-center justify-center">
                          <User className="size-5 text-primary" />
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="font-medium">{getStaffName(attendance.staff_id)}</h3>
                            <Badge variant={getStatusBadge(attendance.status)}>
                              {attendance.status}
                            </Badge>
                          </div>
                          <p className="text-sm text-muted-foreground">
                            Tanggal: {attendance.date}
                            {attendance.check_in && ` • Masuk: ${attendance.check_in}`}
                            {attendance.check_out && ` • Keluar: ${attendance.check_out}`}
                          </p>
                          {attendance.notes && (
                            <p className="text-xs text-muted-foreground italic">
                              {attendance.notes}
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
                            setSelectedAttendance(attendance);
                            setIsEditDialogOpen(true);
                          }}>
                            Edit
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            onClick={() => handleDelete(attendance)}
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

      <AttendanceDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
      />

      <AttendanceDialog
        open={isEditDialogOpen}
        onOpenChange={setIsEditDialogOpen}
        mode="edit"
        attendance={selectedAttendance}
      />
    </Fragment>
  );
}
