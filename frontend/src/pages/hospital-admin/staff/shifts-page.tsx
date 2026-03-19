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
import { useShifts, useDeleteShift, useToggleShiftStatus } from '@/lib/api/shifts';
import type { Shift } from '@/lib/types/shift';
import { ShiftDialog } from './components/shift-dialog';
import { ContentLoader } from '@/components/common/content-loader';
import { toast } from 'sonner';
import { Plus, Search, MoreHorizontal, Clock } from 'lucide-react';

export function StaffShiftsPage() {
  const [search, setSearch] = useState('');
  const [selectedShift, setSelectedShift] = useState<Shift | null>(null);
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);

  const { data, isLoading, error } = useShifts({
    search: search || undefined,
    is_active: undefined, // show all by default
  });

  const deleteMutation = useDeleteShift();
  const toggleStatusMutation = useToggleShiftStatus();

  const handleDelete = async (shift: Shift) => {
    if (confirm(`Yakin ingin menghapus shift "${shift.name}"?`)) {
      try {
        await deleteMutation.mutateAsync(shift.id);
        toast.success('Shift berhasil dihapus');
      } catch (error) {
        toast.error('Gagal menghapus shift');
      }
    }
  };

  const handleToggleStatus = async (shift: Shift) => {
    try {
      await toggleStatusMutation.mutateAsync(shift.id);
      toast.success('Status shift berhasil diubah');
    } catch (error) {
      toast.error('Gagal mengubah status shift');
    }
  };

  const formatTime = (time: string) => {
    // Assuming time is stored as "HH:MM:SS" or "HH:MM"
    return time.slice(0, 5);
  };

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-foreground">
                  Jadwal Shift
                </h1>
                <p className="text-muted-foreground">
                  Kelola definisi jadwal shift pegawai
                </p>
              </div>
              <Button onClick={() => setIsCreateDialogOpen(true)}>
                <Plus className="size-4 mr-2" />
                Buat Shift
              </Button>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Shift</CardTitle>
              <CardDescription>
                {data?.length || 0} shift template ditemukan
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {/* Search */}
                <div className="relative">
                  <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
                  <Input
                    placeholder="Cari shift..."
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
                    <Clock className="size-12 mx-auto mb-4 opacity-50" />
                    <p>Belum ada shift yang terdaftar</p>
                    <p className="text-sm mt-2">Klik "Buat Shift" untuk membuat template shift baru</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {data?.map((shift) => (
                      <div
                        key={shift.id}
                        className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                      >
                        <div className="flex items-center gap-4">
                          <div className="size-10 rounded-lg bg-primary/10 flex items-center justify-center">
                            <Clock className="size-5 text-primary" />
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h3 className="font-medium">{shift.name}</h3>
                              {shift.is_night_shift && (
                                <Badge variant="outline">Malam</Badge>
                              )}
                              <Badge variant={shift.is_active ? "default" : "destructive"}>
                                {shift.is_active ? 'Aktif' : 'Nonaktif'}
                              </Badge>
                            </div>
                            <p className="text-sm text-muted-foreground">
                              {formatTime(shift.start_time)} - {formatTime(shift.end_time)}
                              {shift.is_night_shift && ' • Shift Malam'}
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
                              setSelectedShift(shift);
                              setIsEditDialogOpen(true);
                            }}>
                              Edit
                            </DropdownMenuItem>
                            <DropdownMenuItem onClick={() => handleToggleStatus(shift)}>
                              {shift.is_active ? 'Nonaktifkan' : 'Aktifkan'}
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={() => handleDelete(shift)}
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

      <ShiftDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
      />

      <ShiftDialog
        open={isEditDialogOpen}
        onOpenChange={setIsEditDialogOpen}
        mode="edit"
        shift={selectedShift}
      />
    </Fragment>
  );
}
