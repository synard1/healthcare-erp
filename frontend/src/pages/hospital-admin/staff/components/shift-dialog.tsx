import { useEffect } from 'react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useCreateShift, useUpdateShift } from '@/lib/api/shifts';
import type { ShiftCreate, ShiftUpdate, Shift } from '@/lib/types/shift';

const shiftSchema = z.object({
  name: z.string().min(1, 'Nama shift wajib diisi'),
  start_time: z.string().min(1, 'Jam mulai wajib diisi'),
  end_time: z.string().min(1, 'Jam selesai wajib diisi'),
  is_night_shift: z.boolean().default(false),
  is_active: z.boolean().default(true),
});

type ShiftFormData = z.infer<typeof shiftSchema>;

interface ShiftDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  shift?: Shift | null;
}

export function ShiftDialog({ open, onOpenChange, mode, shift }: ShiftDialogProps) {
  const createMutation = useCreateShift();
  const updateMutation = useUpdateShift();

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    setValue,
    watch,
  } = useForm<ShiftFormData>({
    resolver: zodResolver(shiftSchema),
    defaultValues: {
      name: shift?.name || '',
      start_time: shift?.start_time || '',
      end_time: shift?.end_time || '',
      is_night_shift: shift?.is_night_shift || false,
      is_active: shift?.is_active ?? true,
    },
  });

  useEffect(() => {
    if (open && shift) {
      setValue('name', shift.name);
      setValue('start_time', shift.start_time);
      setValue('end_time', shift.end_time);
      setValue('is_night_shift', shift.is_night_shift);
      setValue('is_active', shift.is_active);
    } else if (open && !shift) {
      reset({
        name: '',
        start_time: '',
        end_time: '',
        is_night_shift: false,
        is_active: true,
      });
    }
  }, [open, shift, setValue, reset]);

  const onSubmit = async (data: ShiftFormData) => {
    try {
      if (mode === 'create') {
        await createMutation.mutateAsync(data);
      } else if (shift) {
        await updateMutation.mutateAsync({ id: shift.id, data });
      }
      onOpenChange(false);
      reset();
    } catch (error) {
      console.error('Error submitting shift:', error);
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
            {mode === 'create' ? 'Tambah Shift Baru' : 'Edit Shift'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Buat definisi shift baru untuk penjadwalan'
              : 'Edit informasi shift'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="font-medium">Informasi Shift</h3>

              <div>
                <Label htmlFor="name">Nama Shift *</Label>
                <Input
                  id="name"
                  {...register('name')}
                  placeholder="Contoh: Pagi, Sore, Malam"
                />
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="start_time">Jam Mulai *</Label>
                <Input
                  id="start_time"
                  type="time"
                  {...register('start_time')}
                />
                {errors.start_time && (
                  <p className="text-sm text-red-500 mt-1">{errors.start_time.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="end_time">Jam Selesai *</Label>
                <Input
                  id="end_time"
                  type="time"
                  {...register('end_time')}
                />
                {errors.end_time && (
                  <p className="text-sm text-red-500 mt-1">{errors.end_time.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-4">
              <h3 className="font-medium">Pengaturan</h3>

              <div className="flex items-center gap-2">
                <Switch
                  checked={watch('is_night_shift')}
                  onCheckedChange={(checked) => setValue('is_night_shift', checked)}
                />
                <Label htmlFor="is_night_shift">Shift Malam</Label>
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
