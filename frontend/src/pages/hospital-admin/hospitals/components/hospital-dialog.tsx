import { Fragment } from 'react'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useCreateHospital, useUpdateHospital, useTenantTypes, useAccreditationOptions, useProvinces } from '@/lib/api/hospitals'
import type { HospitalResponse, HospitalCreate, HospitalUpdate, TenantType } from '@/lib/types/hospital'

const hospitalSchema = z.object({
  name: z.string().min(1, 'Nama wajib diisi'),
  code: z.string().min(1, 'Kode wajib diisi'),
  description: z.string().optional(),
  address: z.string().optional(),
  city: z.string().optional(),
  province: z.string().optional(),
  postal_code: z.string().optional(),
  country: z.string().default('Indonesia'),
  phone: z.string().optional(),
  fax: z.string().optional(),
  email: z.string().email('Email tidak valid').optional().or(z.literal('')),
  website: z.string().url('URL tidak valid').optional().or(z.literal('')),
  emergency_phone: z.string().optional(),
  tenant_type: z.enum(['hospital', 'clinic', 'private_practice', 'specialty_center']).optional(),
  bed_capacity: z.number().min(0).optional(),
  bed_occupied: z.number().min(0).optional(),
  accreditation: z.string().optional(),
  accreditation_expiry: z.string().optional(),
  tax_id: z.string().optional(),
  business_license: z.string().optional(),
  license_expiry: z.string().optional(),
  latitude: z.number().optional(),
  longitude: z.number().optional(),
  operating_hours: z.string().optional(),
  timezone: z.string().default('Asia/Jakarta'),
  is_active: z.boolean().default(true),
  is_primary: z.boolean().default(false),
  logo_url: z.string().url('URL tidak valid').optional().or(z.literal('')),
  notes: z.string().optional(),
})

type HospitalFormData = z.infer<typeof hospitalSchema>

interface HospitalDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  mode: 'create' | 'edit'
  hospital?: HospitalResponse | null
}

export function HospitalDialog({ open, onOpenChange, mode, hospital }: HospitalDialogProps) {
  const createMutation = useCreateHospital()
  const updateMutation = useUpdateHospital()
  
  const { data: tenantTypes } = useTenantTypes()
  const { data: accreditationOptions } = useAccreditationOptions()
  const { data: provinces } = useProvinces()

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    watch,
    setValue,
  } = useForm<HospitalFormData>({
    resolver: zodResolver(hospitalSchema),
    defaultValues: {
      name: hospital?.name || '',
      code: hospital?.code || '',
      description: hospital?.description || '',
      address: hospital?.address || '',
      city: hospital?.city || '',
      province: hospital?.province || '',
      country: hospital?.country || 'Indonesia',
      phone: hospital?.phone || '',
      fax: hospital?.fax || '',
      email: hospital?.email || '',
      website: hospital?.website || '',
      emergency_phone: hospital?.emergency_phone || '',
      tenant_type: hospital?.tenant_type || undefined,
      bed_capacity: hospital?.bed_capacity || undefined,
      bed_occupied: hospital?.bed_occupied || undefined,
      accreditation: hospital?.accreditation || '',
      accreditation_expiry: hospital?.accreditation_expiry || '',
      tax_id: hospital?.tax_id || '',
      business_license: hospital?.business_license || '',
      license_expiry: hospital?.license_expiry || '',
      latitude: hospital?.latitude || undefined,
      longitude: hospital?.longitude || undefined,
      operating_hours: hospital?.operating_hours || '',
      timezone: hospital?.timezone || 'Asia/Jakarta',
      is_active: hospital?.is_active ?? true,
      is_primary: hospital?.is_primary ?? false,
      logo_url: hospital?.logo_url || '',
      notes: hospital?.notes || '',
    },
  })

  const onSubmit = async (data: HospitalFormData) => {
    try {
      if (mode === 'create') {
        const createData: HospitalCreate = {
          ...data,
          website: data.website || undefined,
          logo_url: data.logo_url || undefined,
          email: data.email || undefined,
        }
        await createMutation.mutateAsync(createData)
      } else if (hospital) {
        const updateData: HospitalUpdate = {
          ...data,
          website: data.website || undefined,
          logo_url: data.logo_url || undefined,
          email: data.email || undefined,
        }
        await updateMutation.mutateAsync({ id: hospital.id, data: updateData })
      }
      onOpenChange(false)
      reset()
    } catch (error) {
      console.error('Error submitting hospital:', error)
    }
  }

  const handleOpenChange = (open: boolean) => {
    onOpenChange(open)
    if (!open) {
      reset()
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>
            {mode === 'create' ? 'Tambah Rumah Sakit Baru' : 'Edit Rumah Sakit'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create' 
              ? 'Tambahkan rumah sakit baru ke sistem' 
              : 'Edit informasi rumah sakit yang sudah ada'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Basic Information */}
            <div className="space-y-4">
              <h3 className="font-medium">Informasi Dasar</h3>
              
              <div>
                <Label htmlFor="name">Nama Rumah Sakit *</Label>
                <Input
                  id="name"
                  {...register('name')}
                  placeholder="Contoh: RS Harapan Kita"
                />
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="code">Kode RS *</Label>
                <Input
                  id="code"
                  {...register('code')}
                  placeholder="Contoh: RSHK"
                />
                {errors.code && (
                  <p className="text-sm text-red-500 mt-1">{errors.code.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="tenant_type">Tenant Type</Label>
                <Select
                  value={watch('tenant_type') || ''}
                  onValueChange={(value) => setValue('tenant_type', value as any)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Pilih tenant type" />
                  </SelectTrigger>
                  <SelectContent>
                    {tenantTypes?.map((type) => (
                      <SelectItem key={type.value} value={type.value}>
                        {type.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label htmlFor="description">Deskripsi</Label>
                <Textarea
                  id="description"
                  {...register('description')}
                  placeholder="Deskripsi singkat tentang rumah sakit"
                  rows={3}
                />
              </div>
            </div>

            {/* Contact Information */}
            <div className="space-y-4">
              <h3 className="font-medium">Informasi Kontak</h3>
              
              <div>
                <Label htmlFor="address">Alamat</Label>
                <Textarea
                  id="address"
                  {...register('address')}
                  placeholder="Alamat lengkap rumah sakit"
                  rows={2}
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="city">Kota</Label>
                  <Input id="city" {...register('city')} />
                </div>
                
                <div>
                  <Label htmlFor="province">Provinsi</Label>
                  <Select
                    value={watch('province')}
                    onValueChange={(value) => setValue('province', value)}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Pilih provinsi" />
                    </SelectTrigger>
                    <SelectContent>
                      {provinces?.map((province) => (
                        <SelectItem key={province.value} value={province.value}>
                          {province.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="phone">Telepon</Label>
                  <Input id="phone" {...register('phone')} />
                </div>
                <div>
                  <Label htmlFor="emergency_phone">Telepon Darurat</Label>
                  <Input id="emergency_phone" {...register('emergency_phone')} />
                </div>
              </div>

              <div>
                <Label htmlFor="email">Email</Label>
                <Input id="email" type="email" {...register('email')} />
                {errors.email && (
                  <p className="text-sm text-red-500 mt-1">{errors.email.message}</p>
                )}
              </div>
            </div>
          </div>

          {/* Medical Information */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="font-medium">Informasi Medis</h3>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="bed_capacity">Kapasitas TT</Label>
                  <Input
                    id="bed_capacity"
                    type="number"
                    min="0"
                    {...register('bed_capacity', { valueAsNumber: true })}
                  />
                </div>
                <div>
                  <Label htmlFor="bed_occupied">TT Terisi</Label>
                  <Input
                    id="bed_occupied"
                    type="number"
                    min="0"
                    {...register('bed_occupied', { valueAsNumber: true })}
                  />
                </div>
              </div>

              <div>
                <Label htmlFor="accreditation">Akreditasi</Label>
                <Select
                  value={watch('accreditation')}
                  onValueChange={(value) => setValue('accreditation', value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Pilih tingkat akreditasi" />
                  </SelectTrigger>
                  <SelectContent>
                    {accreditationOptions?.map((option) => (
                      <SelectItem key={option.value} value={option.value}>
                        {option.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label htmlFor="operating_hours">Jam Operasional</Label>
                <Input
                  id="operating_hours"
                  {...register('operating_hours')}
                  placeholder="Contoh: 24 Jam atau 08:00-22:00"
                />
              </div>
            </div>

            {/* Business Information */}
            <div className="space-y-4">
              <h3 className="font-medium">Informasi Bisnis</h3>
              
              <div>
                <Label htmlFor="tax_id">NPWP</Label>
                <Input id="tax_id" {...register('tax_id')} />
              </div>

              <div>
                <Label htmlFor="business_license">SIUP/NIB</Label>
                <Input id="business_license" {...register('business_license')} />
              </div>

              <div className="flex items-center gap-4">
                <div className="flex items-center gap-2">
                  <Switch
                    checked={watch('is_active')}
                    onCheckedChange={(checked) => setValue('is_active', checked)}
                  />
                  <Label htmlFor="is_active">Aktif</Label>
                </div>

                {mode === 'edit' && (
                  <div className="flex items-center gap-2">
                    <Switch
                      checked={watch('is_primary')}
                      onCheckedChange={(checked) => setValue('is_primary', checked)}
                    />
                    <Label htmlFor="is_primary">Utama</Label>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Notes */}
          <div>
            <Label htmlFor="notes">Catatan</Label>
            <Textarea
              id="notes"
              {...register('notes')}
              placeholder="Catatan tambahan tentang rumah sakit"
              rows={3}
            />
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
  )
}