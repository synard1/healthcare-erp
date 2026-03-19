import { useEffect } from 'react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Switch } from '@/components/ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useCreateRoom, useUpdateRoom, useRoomTypes } from '@/lib/api/rooms';
import { useDepartments } from '@/lib/api/departments';
import type { RoomCreate, RoomUpdate, Room } from '@/lib/types/room';
import { useAuth } from '@/auth/context/auth-context';

const roomSchema = z.object({
  name: z.string().min(1, 'Nama ruang wajib diisi'),
  code: z.string().min(1, 'Kode ruang wajib diisi'),
  room_type: z.string().min(1, 'Tipe ruang wajib dipilih'),
  capacity: z.number().int().positive().optional().nullable(),
  location: z.string().optional(),
  department_id: z.string().uuid('UUID tidak valid').optional().nullable(),
  is_active: z.boolean().default(true),
  hospital_id: z.string().uuid('UUID tidak valid'),
});

type RoomFormData = z.infer<typeof roomSchema>;

interface RoomDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  room?: Room | null;
}

export function RoomDialog({ open, onOpenChange, mode, room }: RoomDialogProps) {
  const createMutation = useCreateRoom();
  const updateMutation = useUpdateRoom();
  const { data: roomTypes } = useRoomTypes();
  const { data: departments } = useDepartments({ hospital_id: undefined });
  const { user } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    setValue,
    watch,
  } = useForm<RoomFormData>({
    resolver: zodResolver(roomSchema),
    defaultValues: {
      name: room?.name || '',
      code: room?.code || '',
      room_type: room?.room_type || '',
      capacity: room?.capacity || undefined,
      location: room?.location || '',
      department_id: room?.department_id || undefined,
      is_active: room?.is_active ?? true,
      hospital_id: room?.hospital_id || user?.hospital_id || '',
    },
  });

  useEffect(() => {
    if (open) {
      const hospitalId = room?.hospital_id || user?.hospital_id || '';
      setValue('hospital_id', hospitalId);
    }
  }, [open, room, user, setValue]);

  const onSubmit = async (data: RoomFormData) => {
    try {
      if (mode === 'create') {
        const createData: RoomCreate = {
          ...data,
          hospital_id: data.hospital_id,
        };
        await createMutation.mutateAsync(createData);
      } else if (room) {
        const updateData: RoomUpdate = {
          ...data,
        };
        await updateMutation.mutateAsync({ id: room.id, data: updateData });
      }
      onOpenChange(false);
      reset();
    } catch (error) {
      console.error('Error submitting room:', error);
    }
  };

  const handleOpenChange = (open: boolean) => {
    onOpenChange(open);
    if (!open) {
      reset();
    }
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>
            {mode === 'create' ? 'Tambah Ruang Baru' : 'Edit Ruang'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Tambahkan ruang/kamar baru ke sistem'
              : 'Edit informasi ruang yang sudah ada'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="font-medium">Informasi Ruang</h3>

              <div>
                <Label htmlFor="name">Nama Ruang *</Label>
                <Input
                  id="name"
                  {...register('name')}
                  placeholder="Contoh: Ruang Konsultasi 1"
                />
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="code">Kode Ruang *</Label>
                <Input
                  id="code"
                  {...register('code')}
                  placeholder="Contoh: RK1"
                />
                {errors.code && (
                  <p className="text-sm text-red-500 mt-1">{errors.code.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="room_type">Tipe Ruang *</Label>
                <Select
                  value={watch('room_type')}
                  onValueChange={(value) => setValue('room_type', value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Pilih tipe ruang" />
                  </SelectTrigger>
                  <SelectContent>
                    {roomTypes?.map((type) => (
                      <SelectItem key={type.value} value={type.value}>
                        {type.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {errors.room_type && (
                  <p className="text-sm text-red-500 mt-1">{errors.room_type.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="capacity">Kapasitas</Label>
                <Input
                  id="capacity"
                  type="number"
                  min="1"
                  {...register('capacity', { valueAsNumber: true })}
                  placeholder="Jumlah pasien/place"
                />
              </div>
            </div>

            <div className="space-y-4">
              <h3 className="font-medium">Lokasi & Status</h3>

              <div>
                <Label htmlFor="location">Lokasi</Label>
                <Input
                  id="location"
                  {...register('location')}
                  placeholder="Contoh: Lantai 2, Gedung A"
                />
              </div>

              <div>
                <Label htmlFor="department_id">Departemen</Label>
                <Select
                  value={watch('department_id') || undefined}
                  onValueChange={(value) => setValue('department_id', value === 'none' ? undefined : value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Pilih departemen (opsional)" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">- Tidak ada departemen -</SelectItem>
                    {departments?.map((dept) => (
                      <SelectItem key={dept.id} value={dept.id}>
                        {dept.name} ({dept.code})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="flex items-center gap-2">
                <Switch
                  checked={watch('is_active')}
                  onCheckedChange={(checked) => setValue('is_active', checked)}
                />
                <Label htmlFor="is_active">Aktif</Label>
              </div>
            </div>
          </div>

          <div className="flex justify-end gap-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
            >
              Batal
            </Button>
            <Button type="submit" disabled={createMutation.isPending || updateMutation.isPending}>
              {mode === 'create' ? 'Tambah' : 'Simpan'}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
