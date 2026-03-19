import { useState } from 'react'
import { useVendors, useCreateVendor, useUpdateVendor, useDeleteVendor } from '@/lib/api/vendors'
import { useAuth } from '@/auth/context/auth-context'
import { VendorDialog } from './components/vendor-dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Pencil, Trash2, Plus, Search } from 'lucide-react'
import type { Vendor } from '@/lib/types/vendor'

export default function VendorsPage() {
  const { user } = useAuth()
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [limit] = useState(20)
  const [selectedVendor, setSelectedVendor] = useState<Vendor | null>(null)
  const [dialogMode, setDialogMode] = useState<'create' | 'edit'>('create')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [deleteVendorId, setDeleteVendorId] = useState<string | null>(null)

  const { data: vendorsResponse, isLoading, error } = useVendors({
    hospital_id: user?.hospital_id,
    search: search || undefined,
    skip: (page - 1) * limit,
    limit,
  })

  // Handle vendors data - could be array or object with items/total
  const vendors = Array.isArray(vendorsResponse) ? vendorsResponse : vendorsResponse?.items || []
  const total = Array.isArray(vendorsResponse) ? vendorsResponse.length : vendorsResponse?.total || 0

  const createMutation = useCreateVendor()
  const updateMutation = useUpdateVendor()
  const deleteMutation = useDeleteVendor()

  const handleCreate = () => {
    setSelectedVendor(null)
    setDialogMode('create')
    setDialogOpen(true)
  }

  const handleEdit = (vendor: Vendor) => {
    setSelectedVendor(vendor)
    setDialogMode('edit')
    setDialogOpen(true)
  }

  const handleDelete = async () => {
    if (!deleteVendorId) return
    try {
      await deleteMutation.mutateAsync(deleteVendorId)
      setDeleteVendorId(null)
    } catch (error) {
      console.error('Failed to delete vendor:', error)
    }
  }

  const handleDialogClose = (open: boolean) => {
    setDialogOpen(open)
    if (!open) {
      setSelectedVendor(null)
    }
  }

  const totalPages = Math.ceil(total / limit)

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Manajemen Vendor</h1>
          <p className="text-muted-foreground">
            Kelola data vendor dan pemasok
          </p>
        </div>
        <Button onClick={handleCreate} className="flex items-center gap-2">
          <Plus className="h-4 w-4" />
          Tambah Vendor
        </Button>
      </div>

      {/* Search */}
      <div className="flex items-center gap-2">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Cari vendor berdasarkan nama atau kode..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1) // Reset to first page on search
            }}
            className="pl-9"
          />
        </div>
      </div>

      {/* Table */}
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Kode</TableHead>
              <TableHead>Nama Vendor</TableHead>
              <TableHead>Kontak</TableHead>
              <TableHead>Telepon</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Aksi</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8">
                  Loading...
                </TableCell>
              </TableRow>
            ) : vendors.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8">
                  Tidak ada vendor ditemukan
                </TableCell>
              </TableRow>
            ) : (
              vendors.map((vendor: Vendor) => (
                <TableRow key={vendor.id}>
                  <TableCell className="font-mono text-sm">{vendor.code}</TableCell>
                  <TableCell className="font-medium">{vendor.name}</TableCell>
                  <TableCell>
                    {vendor.contact_name && (
                      <div>
                        <div>{vendor.contact_name}</div>
                        {vendor.contact_email && (
                          <div className="text-sm text-muted-foreground">{vendor.contact_email}</div>
                        )}
                      </div>
                    )}
                    {!vendor.contact_name && '-'}
                  </TableCell>
                  <TableCell>{vendor.phone || '-'}</TableCell>
                  <TableCell>
                    <Badge variant={vendor.is_active ? 'default' : 'secondary'}>
                      {vendor.is_active ? 'Aktif' : 'Tidak Aktif'}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleEdit(vendor)}
                      >
                        <Pencil className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => setDeleteVendorId(vendor.id)}
                        className="text-destructive"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-end gap-2">
          <Button
            variant="outline"
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
          >
            Sebelumnya
          </Button>
          <div className="text-sm text-muted-foreground">
            Halaman {page} dari {totalPages}
          </div>
          <Button
            variant="outline"
            onClick={() => setPage(p => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
          >
            Selanjutnya
          </Button>
        </div>
      )}

      {/* Create/Edit Dialog */}
      <VendorDialog
        open={dialogOpen}
        onOpenChange={handleDialogClose}
        mode={dialogMode}
        vendor={selectedVendor}
      />

      {/* Delete Confirmation */}
      <AlertDialog open={!!deleteVendorId} onOpenChange={(open) => !open && setDeleteVendorId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Hapus Vendor</AlertDialogTitle>
            <AlertDialogDescription>
              Apakah Anda yakin ingin menghapus vendor ini? Tindakan ini tidak dapat dibatalkan.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Batal</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete} className="bg-destructive text-destructive-foreground">
              Hapus
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
