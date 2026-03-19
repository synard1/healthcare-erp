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
import { useRooms, useDeleteRoom, useToggleRoomStatus } from '@/lib/api/rooms';
import { useDepartments } from '@/lib/api/departments';
import { useAuth } from '@/auth/context/auth-context';
import type { Room } from '@/lib/types/room';
import { RoomDialog } from './components/room-dialog';
import { ContentLoader } from '@/components/common/content-loader';
import { toast } from 'sonner';
import { Plus, Search, MoreHorizontal, Building2 } from 'lucide-react';

export function SettingsRoomsPage() {
  const [search, setSearch] = useState('');
  const [roomTypeFilter, setRoomTypeFilter] = useState<string>('all');
  const [selectedRoom, setSelectedRoom] = useState<Room | null>(null);
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);

  const { user } = useAuth();
  const { data: departments } = useDepartments({ hospital_id: user?.hospital_id || undefined });

  const { data, isLoading, error } = useRooms({
    search: search || undefined,
    room_type: roomTypeFilter === 'all' ? undefined : roomTypeFilter,
    hospital_id: user?.hospital_id || undefined,
  });

  const deleteMutation = useDeleteRoom();
  const toggleStatusMutation = useToggleRoomStatus();

  const handleDelete = async (room: Room) => {
    if (confirm(`Yakin ingin menghapus ruang "${room.name}"?`)) {
      try {
        await deleteMutation.mutateAsync(room.id);
        toast.success('Ruang berhasil dihapus');
      } catch (error) {
        toast.error('Gagal menghapus ruang');
      }
    }
  };

  const handleToggleStatus = async (room: Room) => {
    try {
      await toggleStatusMutation.mutateAsync(room.id);
      toast.success('Status ruang berhasil diubah');
    } catch (error) {
      toast.error('Gagal mengubah status ruang');
    }
  };

  const getRoomTypeLabel = (value: string) => {
    const type = ROOM_TYPES?.find((t) => t.value === value);
    return type?.label || value;
  };

  // Import this constant from backend would be nice, but for now we'll define
  const ROOM_TYPES = [
    { value: 'consultation', label: 'Konsultasi' },
    { value: 'examination', label: 'Pemeriksaan' },
    { value: 'treatment', label: 'Perawatan' },
    { value: 'inpatient', label: 'Inap' },
    { value: 'surgery', label: 'Operasi' },
    { value: 'emergency', label: 'UGD/IGD' },
    { value: 'laboratory', label: 'Laboratorium' },
    { value: 'radiology', label: 'Radiologi' },
  ];

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-foreground">
                  Ruang & Kamar
                </h1>
                <p className="text-muted-foreground">
                  Kelola ruang dan kamar di rumah sakit
                </p>
              </div>
              <Button onClick={() => setIsCreateDialogOpen(true)}>
                <Plus className="size-4 mr-2" />
                Tambah Ruang
              </Button>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Ruang</CardTitle>
              <CardDescription>
                {data?.length || 0} ruang ditemukan
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {/* Search & Filters */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="relative">
                    <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
                    <Input
                      placeholder="Cari ruang..."
                      className="pl-9"
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                    />
                  </div>
                  <div>
                    <select
                      className="w-full p-2 border rounded-md"
                      value={roomTypeFilter}
                      onChange={(e) => setRoomTypeFilter(e.target.value)}
                    >
                      <option value="all">Semua Tipe</option>
                      {ROOM_TYPES.map((type) => (
                        <option key={type.value} value={type.value}>
                          {type.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {isLoading ? (
                  <ContentLoader />
                ) : error ? (
                  <div className="text-center py-8">
                    <p className="text-red-500">Error: {error.message}</p>
                  </div>
                ) : data?.length === 0 ? (
                  <div className="text-center py-12 text-muted-foreground">
                    <Building2 className="size-12 mx-auto mb-4 opacity-50" />
                    <p>Belum ada ruang yang terdaftar</p>
                    <p className="text-sm mt-2">Klik "Tambah Ruang" untuk membuat ruang baru</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {data?.map((room) => (
                      <div
                        key={room.id}
                        className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                      >
                        <div className="flex items-center gap-4">
                          <div className="size-10 rounded-lg bg-primary/10 flex items-center justify-center">
                            <Building2 className="size-5 text-primary" />
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h3 className="font-medium">{room.name}</h3>
                              <Badge variant="outline">{getRoomTypeLabel(room.room_type)}</Badge>
                              <Badge variant={room.is_active ? "default" : "destructive"}>
                                {room.is_active ? 'Aktif' : 'Nonaktif'}
                              </Badge>
                            </div>
                            <p className="text-sm text-muted-foreground">
                              Kode: {room.code} {room.capacity && `• Kapasitas: ${room.capacity}`}
                              {room.location && ` • Lokasi: ${room.location}`}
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
                              setSelectedRoom(room);
                              setIsEditDialogOpen(true);
                            }}>
                              Edit
                            </DropdownMenuItem>
                            <DropdownMenuItem onClick={() => handleToggleStatus(room)}>
                              {room.is_active ? 'Nonaktifkan' : 'Aktifkan'}
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={() => handleDelete(room)}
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

      <RoomDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
      />

      <RoomDialog
        open={isEditDialogOpen}
        onOpenChange={setIsEditDialogOpen}
        mode="edit"
        room={selectedRoom}
      />
    </Fragment>
  );
}
