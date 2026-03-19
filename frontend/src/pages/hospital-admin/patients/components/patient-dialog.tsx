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
import { useCreatePatient, useUpdatePatient, useBloodTypes } from '@/lib/api/patients';
import type { PatientCreate, PatientUpdate, Patient } from '@/lib/types/patient';
import { useAuth } from '@/auth/context/auth-context';

// Note: We'll need to create useBloodTypes API hook if needed, or use constant

const patientSchema = z.object({
  full_name: z.string().min(1, 'Nama pasien wajib diisi'),
  nik: z.string().optional().or(z.literal('')),
  birth_date: z.string().optional().or(z.literal('')),
  gender: z.string().optional().or(z.literal('')),
  phone: z.string().optional().or(z.literal('')),
  email: z.string().email('Email tidak valid').optional().or(z.literal('')),
  address: z.string().optional().or(z.literal('')),
  insurance_type: z.string().optional().or(z.literal('')),
  insurance_number: z.string().optional().or(z.literal('')),
  blood_type: z.string().optional().or(z.literal('')),
  allergies: z.array(z.any()).optional(),
  emergency_contact: z.object({
    name: z.string().optional(),
    relation: z.string().optional(),
    phone: z.string().optional(),
  }).optional().nullable(),
  notes: z.string().optional().or(z.literal('')),
  is_active: z.boolean().default(true),
  hospital_id: z.string().uuid('UUID tidak valid'),
});

type PatientFormData = z.infer<typeof patientSchema>;

interface PatientDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  patient?: Patient | null;
}

const BLOOD_TYPES = [
  { value: 'A+', label: 'A+' },
  { value: 'A-', label: 'A-' },
  { value: 'B+', label: 'B+' },
  { value: 'B-', label: 'B-' },
  { value: 'AB+', label: 'AB+' },
  { value: 'AB-', label: 'AB-' },
  { value: 'O+', label: 'O+' },
  { value: 'O-', label: 'O-' },
];

const GENDER_OPTIONS = [
  { value: 'male', label: 'Laki-laki' },
  { value: 'female', label: 'Perempuan' },
  { value: 'other', label: 'Lainnya' },
];

export function PatientDialog({ open, onOpenChange, mode, patient }: PatientDialogProps) {
  const createMutation = useCreatePatient();
  const updateMutation = useUpdatePatient();
  const { user } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    setValue,
    watch,
  } = useForm<PatientFormData>({
    resolver: zodResolver(patientSchema),
    defaultValues: {
      full_name: patient?.full_name || '',
      nik: patient?.nik || '',
      birth_date: patient?.birth_date?.slice(0, 10) || '',
      gender: patient?.gender || '',
      phone: patient?.phone || '',
      email: patient?.email || '',
      address: patient?.address || '',
      insurance_type: patient?.insurance_type || '',
      insurance_number: patient?.insurance_number || '',
      blood_type: patient?.blood_type || '',
      allergies: patient?.allergies || [],
      emergency_contact: patient?.emergency_contact || { name: '', relation: '', phone: '' },
      notes: patient?.notes || '',
      is_active: patient?.is_active ?? true,
      hospital_id: patient?.hospital_id || user?.hospital_id || '',
    },
  });

  useEffect(() => {
    if (open) {
      const hospitalId = patient?.hospital_id || user?.hospital_id || '';
      setValue('hospital_id', hospitalId);
    }
  }, [open, patient, user, setValue]);

  const onSubmit = async (data: PatientFormData) => {
    try {
      if (mode === 'create') {
        const createData: PatientCreate = {
          ...data,
          hospital_id: data.hospital_id,
          birth_date: data.birth_date || undefined,
        };
        await createMutation.mutateAsync(createData);
      } else if (patient) {
        const updateData: PatientUpdate = {
          ...data,
          birth_date: data.birth_date || undefined,
        };
        await updateMutation.mutateAsync({ id: patient.id, data: updateData });
      }
      onOpenChange(false);
      reset();
    } catch (error) {
      console.error('Error submitting patient:', error);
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
            {mode === 'create' ? 'Registrasi Pasien Baru' : 'Edit Data Pasien'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Daftarkan pasien baru ke sistem'
              : 'Edit informasi pasien'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="font-medium">Data Pribadi</h3>

              <div>
                <Label htmlFor="full_name">Nama Lengkap *</Label>
                <Input
                  id="full_name"
                  {...register('full_name')}
                  placeholder="Nama pasien"
                />
                {errors.full_name && (
                  <p className="text-sm text-red-500 mt-1">{errors.full_name.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="nik">NIK (Opsional)</Label>
                <Input
                  id="nik"
                  {...register('nik')}
                  placeholder="Nomor Induk Kependudukan"
                  maxLength={16}
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="birth_date">Tanggal Lahir</Label>
                  <Input
                    id="birth_date"
                    type="date"
                    {...register('birth_date')}
                  />
                </div>

                <div>
                  <Label htmlFor="gender">Jenis Kelamin</Label>
                  <Select
                    value={watch('gender')}
                    onValueChange={(value) => setValue('gender', value === 'none' ? '' : value)}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Pilih gender" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="">- Pilih -</SelectItem>
                      {GENDER_OPTIONS.map((g) => (
                        <SelectItem key={g.value} value={g.value}>
                          {g.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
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
              <h3 className="font-medium">Informasi Medis</h3>

              <div>
                <Label htmlFor="blood_type">Golongan Darah</Label>
                <Select
                  value={watch('blood_type')}
                  onValueChange={(value) => setValue('blood_type', value === 'none' ? '' : value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Pilih golongan darah" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="">- Tidak tahu -</SelectItem>
                    {BLOOD_TYPES.map((bt) => (
                      <SelectItem key={bt.value} value={bt.value}>
                        {bt.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label htmlFor="insurance_type">Jenis Asuransi</Label>
                <Input
                  id="insurance_type"
                  {...register('insurance_type')}
                  placeholder="Contoh: BPJS, Private, dll"
                />
              </div>

              <div>
                <Label htmlFor="insurance_number">Nomor Asuransi</Label>
                <Input
                  id="insurance_number"
                  {...register('insurance_number')}
                  placeholder="Nomor polis asuransi"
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

              <div>
                <Label htmlFor="emergency_contact.name">Kontak Darurat (Nama)</Label>
                <Input
                  id="emergency_contact.name"
                  {...register('emergency_contact.name')}
                  placeholder="Nama kontak darurat"
                />
              </div>
            </div>
          </div>

          <div className="space-y-4">
            <h3 className="font-medium">Catatan Tambahan</h3>
            <div>
              <Label htmlFor="notes">Catatan</Label>
              <Textarea
                id="notes"
                {...register('notes')}
                placeholder="Catatan medis atau lainnya"
                rows={3}
              />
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
              {mode === 'create' ? 'Daftarkan' : 'Simpan'}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
