import { useEffect } from 'react'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Switch } from '@/components/ui/switch'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useCreateVendor, useUpdateVendor } from '@/lib/api/vendors'
import { useAuth } from '@/auth/context/auth-context'
import type { VendorCreate, VendorUpdate, Vendor } from '@/lib/types/vendor'

const vendorSchema = z.object({
  name: z.string().min(1, 'Nama vendor harus diisi'),
  code: z.string().min(1, 'Kode vendor harus diisi'),
  contact_name: z.string().optional(),
  contact_email: z.string().email('Email tidak valid').optional().or(z.literal('')),
  phone: z.string().optional(),
  tax_id: z.string().optional(),
  payment_terms: z.string().optional(),
  lead_time_days: z.number().int().nonnegative().optional().default(0),
  address: z.string().optional(),
  notes: z.string().optional(),
  is_active: z.boolean().default(true),
  hospital_id: z.string().uuid('UUID tidak valid'),
})

type VendorFormData = z.infer<typeof vendorSchema>

interface VendorDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  mode: 'create' | 'edit'
  vendor?: Vendor | null
}

export function VendorDialog({ open, onOpenChange, mode, vendor }: VendorDialogProps) {
  const createMutation = useCreateVendor()
  const updateMutation = useUpdateVendor()
  const { user } = useAuth()

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    setValue,
    watch,
  } = useForm<VendorFormData>({
    resolver: zodResolver(vendorSchema),
    defaultValues: {
      name: vendor?.name || '',
      code: vendor?.code || '',
      contact_name: vendor?.contact_name || '',
      contact_email: vendor?.contact_email || '',
      phone: vendor?.phone || '',
      tax_id: vendor?.tax_id || '',
      payment_terms: vendor?.payment_terms || '',
      lead_time_days: vendor?.lead_time_days || 0,
      address: vendor?.address || '',
      notes: vendor?.notes || '',
      is_active: vendor?.is_active ?? true,
      hospital_id: vendor?.hospital_id || user?.hospital_id || '',
    },
  })

  useEffect(() => {
    if (open) {
      const hospitalId = vendor?.hospital_id || user?.hospital_id || ''
      setValue('hospital_id', hospitalId)
    }
  }, [open, vendor, user, setValue])

  const onSubmit = async (data: VendorFormData) => {
    try {
      if (mode === 'create') {
        const createData: VendorCreate = {
          ...data,
          hospital_id: data.hospital_id,
        }
        await createMutation.mutateAsync(createData)
      } else if (vendor) {
        const updateData: VendorUpdate = {
          ...data,
        }
        await updateMutation.mutateAsync({ id: vendor.id, data: updateData })
      }
      onOpenChange(false)
      reset()
    } catch (error) {
      console.error('Error submitting vendor:', error)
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
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>
            {mode === 'create' ? 'Tambah Vendor Baru' : 'Edit Vendor'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Tambahkan data vendor baru ke sistem'
              : 'Edit informasi vendor'
            }
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <h3 className="font-medium">Data Vendor</h3>

              <div>
                <Label htmlFor="code">Kode Vendor *</Label>
                <Input
                  id="code"
                  {...register('code')}
                  placeholder="Contoh: V001"
                />
                {errors.code && (
                  <p className="text-sm text-red-500 mt-1">{errors.code.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="name">Nama Vendor *</Label>
                <Input
                  id="name"
                  {...register('name')}
                  placeholder="Nama vendor"
                />
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="contact_name">Nama Kontak</Label>
                <Input
                  id="contact_name"
                  {...register('contact_name')}
                  placeholder="Nama person kontak"
                />
              </div>

              <div>
                <Label htmlFor="contact_email">Email Kontak</Label>
                <Input
                  id="contact_email"
                  type="email"
                  {...register('contact_email')}
                  placeholder="email@example.com"
                />
                {errors.contact_email && (
                  <p className="text-sm text-red-500 mt-1">{errors.contact_email.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="phone">Nomor Telepon</Label>
                <Input
                  id="phone"
                  {...register('phone')}
                  placeholder="+62-21-555-xxxx"
                />
              </div>

              <div>
                <Label htmlFor="tax_id">NPWP / Tax ID</Label>
                <Input
                  id="tax_id"
                  {...register('tax_id')}
                  placeholder="Nomor NPWP"
                />
              </div>
            </div>

            <div className="space-y-4">
              <h3 className="font-medium">Informasi Bisnis & Status</h3>

              <div>
                <Label htmlFor="payment_terms">Ketentuan Pembayaran</Label>
                <Textarea
                  id="payment_terms"
                  {...register('payment_terms')}
                  placeholder="Contoh: Net 30, Cash onDelivery, dll"
                  rows={2}
                />
              </div>

              <div>
                <Label htmlFor="lead_time_days">Lead Time (Hari)</Label>
                <Input
                  id="lead_time_days"
                  type="number"
                  min="0"
                  {...register('lead_time_days', { valueAsNumber: true })}
                />
              </div>

              <div>
                <Label htmlFor="address">Alamat</Label>
                <Textarea
                  id="address"
                  {...register('address')}
                  placeholder="Alamat lengkap vendor"
                  rows={3}
                />
              </div>

              <div>
                <Label htmlFor="notes">Catatan</Label>
                <Textarea
                  id="notes"
                  {...register('notes')}
                  placeholder="Catatan tambahan"
                  rows={3}
                />
              </div>

              <div className="flex items-center gap-2">
                <Switch
                  checked={watch('is_active')}
                  onCheckedChange={(checked) => setValue('is_active', checked)}
                />
                <Label htmlFor="is_active">Vendor Aktif</Label>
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
            <Button
              type="submit"
              disabled={createMutation.isPending || updateMutation.isPending}
            >
              {mode === 'create' ? 'Tambah' : 'Simpan'}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
