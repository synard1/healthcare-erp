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
import { useCreateStaff, useUpdateStaff } from '@/lib/api/staff';
import { useDepartments } from '@/lib/api/departments';
import type { StaffCreate, StaffUpdate, Staff } from '@/lib/types/staff';
import { useAuth } from '@/auth/context/auth-context';

const staffSchema = z.object({
  user_id: z.string().uuid('UUID tidak valid').optional().nullable(),
  full_name: z.string().min(1, 'Nama lengkap wajib diisi'),
  nip: z.string().optional().or(z.literal('')),
  department_id: z.string().uuid('UUID tidak valid').optional().nullable(),
  position: z.string().optional().or(z.literal('')),
  phone: z.string().optional().or(z.literal('')),
  email: z.string().email('Email tidak valid').optional().or(z.literal('')),
  address: z.string().optional().or(z.literal('')),
  hire_date: z.string().optional().or(z.literal('')),
  is_active: z.boolean().default(true),
  hospital_id: z.string().uuid('UUID tidak valid'),
});

type StaffFormData = z.infer<typeof staffSchema>;

interface StaffDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  staff?: Staff | null;
}

export function StaffDialog({ open, onOpenChange, mode, staff }: StaffDialogProps) {
  const createMutation = useCreateStaff();
  const updateMutation = useUpdateStaff();
  const { data: departments } = useDepartments({ hospital_id: undefined });
  const { user } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    setValue,
    watch,
  } = useForm<StaffFormData>({
    resolver: zodResolver(staffSchema),
    defaultValues: {
      user_id: staff?.user_id || undefined,
      full_name: staff?.full_name || '',
      nip: staff?.nip || '',
      department_id: staff?.department_id || undefined,
      position: staff?.position || '',
      phone: staff?.phone || '',
      email: staff?.email || '',
      address: staff?.address || '',
      hire_date: staff?.hire_date?.slice(0, 10) || '',
      is_active: staff?.is_active ?? true,
      hospital_id: staff?.hospital_id || user?.hospital_id || '',
    },
  });

  useEffect(() => {
    if (open) {
      const hospitalId = staff?.hospital_id || user?.hospital_id || '';
      setValue('hospital_id', hospitalId);
    }
  }, [open, staff, user, setValue]);

  const onSubmit = async (data: StaffFormData) => {
    try {
      if (mode === 'create') {
        const createData: StaffCreate = {
          ...data,
          hospital_id: data.hospital_id,
          hire_date: data.hire_date || undefined,
        };
        await createMutation.mutateAsync(createData);
      } else if (staff) {
        const updateData: StaffUpdate = {
          ...data,
          hire_date: data.hire_date || undefined,
        };
        await updateMutation.mutateAsync({ id: staff.id, data: updateData });
      }
      onOpenChange(false);
      reset();
    } catch (error) {
      console.error('Error submitting staff:', error);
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
            {mode === 'create' ? 'Tambah Pegawai Baru' : 'Edit Pegawai'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Tambahkan data pegawai baru ke sistem'
              : 'Edit informasi pegawai'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="font-medium">Data Pegawai</h3>

              <div>
                <Label htmlFor="full_name">Nama Lengkap *</Label>
                <Input
                  id="full_name"
                  {...register('full_name')}
                  placeholder="Nama pegawai"
                />
                {errors.full_name && (
                  <p className="text-sm text-red-500 mt-1">{errors.full_name.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="nip">NIP / Nomor Pegawai</Label>
                <Input
                  id="nip"
                  {...register('nip')}
                  placeholder="Nomor identitas pegawai"
                />
              </div>

              <div>
                <Label htmlFor="position">Jabatan</Label>
                <Input
                  id="position"
                  {...register('position')}
                  placeholder="Contoh: Dokter, Perawat, dll"
                />
              </div>

              <div>
                <Label htmlFor="phone">Nomor Telepon</Label>
                <Input
                  id="phone"
                  {...register('phone')}
                  placeholder="Nomor HP"
                />
              </div>

              <div>
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  {...register('email')}
                  placeholder="email@example.com"
                />
                {errors.email && (
                  <p className="text-sm text-red-500 mt-1">{errors.email.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-4">
              <h3 className="font-medium">Organisasi & Status</h3>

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

              <div>
                <Label htmlFor="hire_date">Tanggal Bergabung</Label>
                <Input
                  id="hire_date"
                  type="date"
                  {...register('hire_date')}
                />
              </div>

              <div>
                <Label htmlFor="address">Alamat</Label>
                <Textarea
                  id="address"
                  {...register('address')}
                  placeholder="Alamat lengkap"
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
