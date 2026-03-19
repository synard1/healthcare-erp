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
import { useCreateTariff, useUpdateTariff, useTariffCategories } from '@/lib/api/tariffs';
import type { TariffCreate, TariffUpdate, Tariff } from '@/lib/types/tariff';
import { useAuth } from '@/auth/context/auth-context';

const tariffSchema = z.object({
  code: z.string().min(1, 'Kode tarif wajib diisi'),
  name: z.string().min(1, 'Nama tarif wajib diisi'),
  description: z.string().optional(),
  category: z.string().min(1, 'Kategori wajib dipilih'),
  amount: z.number().min(0, 'Tarif tidak boleh negatif'),
  room_type: z.string().optional(),
  is_active: z.boolean().default(true),
  hospital_id: z.string().uuid('UUID tidak valid'),
});

type TariffFormData = z.infer<typeof tariffSchema>;

interface TariffDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  tariff?: Tariff | null;
}

export function TariffDialog({ open, onOpenChange, mode, tariff }: TariffDialogProps) {
  const createMutation = useCreateTariff();
  const updateMutation = useUpdateTariff();
  const { data: categories } = useTariffCategories();
  const { user } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    setValue,
    watch,
  } = useForm<TariffFormData>({
    resolver: zodResolver(tariffSchema),
    defaultValues: {
      code: tariff?.code || '',
      name: tariff?.name || '',
      description: tariff?.description || '',
      category: tariff?.category || '',
      amount: tariff?.amount || 0,
      room_type: tariff?.room_type || '',
      is_active: tariff?.is_active ?? true,
      hospital_id: tariff?.hospital_id || user?.hospital_id || '',
    },
  });

  useEffect(() => {
    if (open) {
      const hospitalId = tariff?.hospital_id || user?.hospital_id || '';
      setValue('hospital_id', hospitalId);
    }
  }, [open, tariff, user, setValue]);

  const onSubmit = async (data: TariffFormData) => {
    try {
      if (mode === 'create') {
        const createData: TariffCreate = {
          ...data,
          hospital_id: data.hospital_id,
        };
        await createMutation.mutateAsync(createData);
      } else if (tariff) {
        const updateData: TariffUpdate = {
          ...data,
        };
        await updateMutation.mutateAsync({ id: tariff.id, data: updateData });
      }
      onOpenChange(false);
      reset();
    } catch (error) {
      console.error('Error submitting tariff:', error);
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
            {mode === 'create' ? 'Tambah Tarif Baru' : 'Edit Tarif'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Tambahkan tarif pelayanan baru ke sistem'
              : 'Edit informasi tarif yang sudah ada'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="font-medium">Informasi Tarif</h3>

              <div>
                <Label htmlFor="code">Kode Tarif *</Label>
                <Input
                  id="code"
                  {...register('code')}
                  placeholder="Contoh: KONS-001"
                />
                {errors.code && (
                  <p className="text-sm text-red-500 mt-1">{errors.code.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="name">Nama Tarif *</Label>
                <Input
                  id="name"
                  {...register('name')}
                  placeholder="Contoh: Konsultasi Dokter Umum"
                />
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="category">Kategori *</Label>
                <Select
                  value={watch('category')}
                  onValueChange={(value) => setValue('category', value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Pilih kategori" />
                  </SelectTrigger>
                  <SelectContent>
                    {categories?.map((cat) => (
                      <SelectItem key={cat.value} value={cat.value}>
                        {cat.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {errors.category && (
                  <p className="text-sm text-red-500 mt-1">{errors.category.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-4">
              <h3 className="font-medium">Harga & Detail</h3>

              <div>
                <Label htmlFor="amount">Tarif (Rp) *</Label>
                <Input
                  id="amount"
                  type="number"
                  min="0"
                  step="100"
                  {...register('amount', { valueAsNumber: true })}
                  placeholder="Contoh: 150000"
                />
                {errors.amount && (
                  <p className="text-sm text-red-500 mt-1">{errors.amount.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="room_type">Tipe Ruang (Opsional)</Label>
                <Input
                  id="room_type"
                  {...register('room_type')}
                  placeholder="Contoh: VIP, Kelas 1, dll"
                />
              </div>

              <div>
                <Label htmlFor="description">Deskripsi</Label>
                <Textarea
                  id="description"
                  {...register('description')}
                  placeholder="Deskripsi tarif"
                  rows={3}
                />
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
