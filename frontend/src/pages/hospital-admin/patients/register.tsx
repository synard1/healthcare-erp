'use client';

import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useCreatePatient } from '@/lib/api/patients';
import { useAuth } from '@/auth/context/auth-context';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { UserPlus } from 'lucide-react';

const patientSchema = z.object({
  full_name: z.string().min(1, 'Nama lengkap wajib diisi'),
  nik: z.string().optional().or(z.literal('')),
  birth_date: z.string().min(1, 'Tanggal lahir wajib diisi'),
  gender: z.string().min(1, 'Jenis kelamin wajib dipilih'),
  phone: z.string().optional().or(z.literal('')),
  email: z.string().email('Email tidak valid').optional().or(z.literal('')),
  address: z.string().optional().or(z.literal('')),
  insurance_type: z.string().optional().or(z.literal('')),
  insurance_number: z.string().optional().or(z.literal('')),
  blood_type: z.string().optional().or(z.literal('')),
  allergies: z.string().optional().or(z.literal('')),
  emergency_contact_name: z.string().optional().or(z.literal('')),
  emergency_contact_relation: z.string().optional().or(z.literal('')),
  emergency_contact_phone: z.string().optional().or(z.literal('')),
  notes: z.string().optional().or(z.literal('')),
});

type PatientFormData = z.infer<typeof patientSchema>;

const GENDER_OPTIONS = [
  { value: 'male', label: 'Laki-laki' },
  { value: 'female', label: 'Perempuan' },
  { value: 'other', label: 'Lainnya' },
];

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

const INSURANCE_TYPES = [
  { value: 'bpjs', label: 'BPJS' },
  { value: 'private', label: 'Asuransi Swasta' },
  { value: 'self-pay', label: 'Bayar Sendiri' },
  { value: 'other', label: 'Lainnya' },
];

export function PatientsRegisterPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const createMutation = useCreatePatient();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
    reset,
    setValue,
    watch,
  } = useForm<PatientFormData>({
    resolver: zodResolver(patientSchema),
    defaultValues: {
      full_name: '',
      nik: '',
      birth_date: '',
      gender: '',
      phone: '',
      email: '',
      address: '',
      insurance_type: '',
      insurance_number: '',
      blood_type: '',
      allergies: '',
      emergency_contact_name: '',
      emergency_contact_relation: '',
      emergency_contact_phone: '',
      notes: '',
    },
  });

  const onSubmit = async (data: PatientFormData) => {
    try {
      const patientData = {
        full_name: data.full_name,
        nik: data.nik || undefined,
        birth_date: data.birth_date || undefined,
        gender: data.gender || undefined,
        phone: data.phone || undefined,
        email: data.email || undefined,
        address: data.address || undefined,
        insurance_type: data.insurance_type || undefined,
        insurance_number: data.insurance_number || undefined,
        blood_type: data.blood_type || undefined,
        allergies: data.allergies ? data.allergies.split(',').map((a) => a.trim()) : undefined,
        emergency_contact: {
          name: data.emergency_contact_name || undefined,
          relation: data.emergency_contact_relation || undefined,
          phone: data.emergency_contact_phone || undefined,
        },
        notes: data.notes || undefined,
        is_active: true,
        hospital_id: user?.hospital_id || '',
      };

      await createMutation.mutateAsync(patientData);
      toast.success('Pasien berhasil didaftarkan');
      reset();
      navigate('/hospital-admin/patients');
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Gagal mendaftarkan pasien';
      toast.error(message);
    }
  };

  return (
    <Container>
      <div className="max-w-3xl">
        <div className="mb-6">
          <h1 className="text-2xl font-semibold">Registrasi Pasien Baru</h1>
          <p className="text-muted-foreground">Masukkan data pasien ke dalam sistem</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Data Pasien</CardTitle>
            <CardDescription>Informasi identitas pasien</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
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
                    <Label htmlFor="nik">NIK *</Label>
                    <Input
                      id="nik"
                      {...register('nik')}
                      placeholder="Nomor Induk Kependudukan"
                    />
                  </div>

                  <div>
                    <Label htmlFor="birth_date">Tanggal Lahir *</Label>
                    <Input
                      id="birth_date"
                      type="date"
                      {...register('birth_date')}
                    />
                    {errors.birth_date && (
                      <p className="text-sm text-red-500 mt-1">{errors.birth_date.message}</p>
                    )}
                  </div>

                  <div>
                    <Label htmlFor="gender">Jenis Kelamin *</Label>
                    <Select
                      value={watch('gender')}
                      onValueChange={(value) => setValue('gender', value)}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Pilih jenis kelamin" />
                      </SelectTrigger>
                      <SelectContent>
                        {GENDER_OPTIONS.map((g) => (
                          <SelectItem key={g.value} value={g.value}>
                            {g.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    {errors.gender && (
                      <p className="text-sm text-red-500 mt-1">{errors.gender.message}</p>
                    )}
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
                    <Select
                      value={watch('insurance_type')}
                      onValueChange={(value) => setValue('insurance_type', value === 'none' ? '' : value)}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Pilih jenis asuransi" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="">- Tidak ada -</SelectItem>
                        {INSURANCE_TYPES.map((it) => (
                          <SelectItem key={it.value} value={it.value}>
                            {it.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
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
                    <Label htmlFor="allergies">Alergi (pisahkan dengan koma)</Label>
                    <Input
                      id="allergies"
                      {...register('allergies')}
                      placeholder="Contoh: penicillin, makanan laut"
                    />
                  </div>

                  <div className="space-y-3">
                    <Label>Kontak Darurat</Label>
                    <Input
                      {...register('emergency_contact_name')}
                      placeholder="Nama kontak darurat"
                    />
                    <Input
                      {...register('emergency_contact_relation')}
                      placeholder="Hubungan (suami/istri/anak/dll)"
                    />
                    <Input
                      {...register('emergency_contact_phone')}
                      placeholder="Nomor telepon kontak darurat"
                    />
                  </div>
                </div>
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
                <Label htmlFor="notes">Catatan Tambahan</Label>
                <Textarea
                  id="notes"
                  {...register('notes')}
                  placeholder="Catatan medis atau informasi lainnya"
                  rows={3}
                />
              </div>

              <div className="flex justify-end gap-4 pt-4">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => navigate('/hospital-admin/patients')}
                >
                  Batal
                </Button>
                <Button type="submit" disabled={isSubmitting || createMutation.isPending}>
                  <UserPlus className="size-4 mr-2" />
                  {isSubmitting || createMutation.isPending ? 'Mendaftarkan...' : 'Daftarkan Pasien'}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </Container>
  );
}
