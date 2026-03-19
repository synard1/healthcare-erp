import { useState, useEffect } from 'react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Switch } from '@/components/ui/switch';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useCreateDepartment, useUpdateDepartment } from '@/lib/api/departments';
import type { DepartmentCreate, DepartmentUpdate, Department } from '@/lib/types/department';
import { useAuth } from '@/auth/context/auth-context';

const departmentSchema = z.object({
  name: z.string().min(1, 'Nama departemen wajib diisi'),
  code: z.string().min(1, 'Kode departemen wajib diisi'),
  description: z.string().optional(),
  is_active: z.boolean().default(true),
  hospital_id: z.string().uuid('UUID tidak valid'),
});

type DepartmentFormData = z.infer<typeof departmentSchema>;

interface DepartmentDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  department?: Department | null;
}

export function DepartmentDialog({ open, onOpenChange, mode, department }: DepartmentDialogProps) {
  const createMutation = useCreateDepartment();
  const updateMutation = useUpdateDepartment();
  const { user } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    setValue,
    watch,
  } = useForm<DepartmentFormData>({
    resolver: zodResolver(departmentSchema),
    defaultValues: {
      name: department?.name || '',
      code: department?.code || '',
      description: department?.description || '',
      is_active: department?.is_active ?? true,
      hospital_id: department?.hospital_id || user?.hospital_id || '',
    },
  });

  // Set hospital_id when user changes or dialog opens
  useEffect(() => {
    if (open) {
      const hospitalId = department?.hospital_id || user?.hospital_id || '';
      setValue('hospital_id', hospitalId);
    }
  }, [open, department, user, setValue]);

  const onSubmit = async (data: DepartmentFormData) => {
    try {
      if (mode === 'create') {
        const createData: DepartmentCreate = {
          ...data,
          hospital_id: data.hospital_id,
        };
        await createMutation.mutateAsync(createData);
      } else if (department) {
        const updateData: DepartmentUpdate = {
          ...data,
        };
        await updateMutation.mutateAsync({ id: department.id, data: updateData });
      }
      onOpenChange(false);
      reset();
    } catch (error) {
      console.error('Error submitting department:', error);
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
            {mode === 'create' ? 'Tambah Departemen Baru' : 'Edit Departemen'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Tambahkan departemen baru ke sistem'
              : 'Edit informasi departemen yang sudah ada'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="font-medium">Informasi Departemen</h3>

              <div>
                <Label htmlFor="name">Nama Departemen *</Label>
                <Input
                  id="name"
                  {...register('name')}
                  placeholder="Contoh: Kardinal"
                />
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="code">Kode Departemen *</Label>
                <Input
                  id="code"
                  {...register('code')}
                  placeholder="Contoh: KARD"
                />
                {errors.code && (
                  <p className="text-sm text-red-500 mt-1">{errors.code.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="description">Deskripsi</Label>
                <Textarea
                  id="description"
                  {...register('description')}
                  placeholder="Deskripsi singkat tentang departemen"
                  rows={3}
                />
              </div>
            </div>

            <div className="space-y-4">
              <h3 className="font-medium">Status</h3>

              <div className="flex items-center gap-2">
                <Switch
                  checked={watch('is_active')}
                  onCheckedChange={(checked) => setValue('is_active', checked)}
                />
                <Label htmlFor="is_active">Aktif</Label>
              </div>

              <div className="pt-4">
                <p className="text-sm text-muted-foreground">
                  Hospital ID: {watch('hospital_id')}
                </p>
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
