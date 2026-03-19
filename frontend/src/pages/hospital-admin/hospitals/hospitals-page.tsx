import { Fragment, useState } from 'react'
import { Plus, Search, Filter, MoreHorizontal } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Container } from '@/components/common/container'
import { Badge } from '@/components/ui/badge'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useHospitals, useToggleHospitalStatus, useSetPrimaryHospital, useDeleteHospital } from '@/lib/api/hospitals'
import type { HospitalResponse } from '@/lib/types/hospital'
import { HospitalDialog } from './components/hospital-dialog'
import { HospitalFilters } from './components/hospital-filters'

interface Filters {
  search: string
  is_active: boolean | null
  tenant_type: string
}

export function HospitalsPage() {
  const [filters, setFilters] = useState<Filters>({
    search: '',
    is_active: null,
    tenant_type: '',
  })
  const [selectedHospital, setSelectedHospital] = useState<HospitalResponse | null>(null)
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false)
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false)

  const { data, isLoading, error } = useHospitals({
    search: filters.search || undefined,
    is_active: filters.is_active ?? undefined,
    tenant_type: filters.tenant_type || undefined,
  })

  const toggleStatusMutation = useToggleHospitalStatus()
  const setPrimaryMutation = useSetPrimaryHospital()
  const deleteMutation = useDeleteHospital()

  const handleToggleStatus = async (hospital: HospitalResponse) => {
    await toggleStatusMutation.mutateAsync(hospital.id)
  }

  const handleSetPrimary = async (hospital: HospitalResponse) => {
    await setPrimaryMutation.mutateAsync(hospital.id)
  }

  const handleDelete = async (hospital: HospitalResponse) => {
    if (confirm(`Yakin ingin menghapus rumah sakit "${hospital.name}"?`)) {
      await deleteMutation.mutateAsync(hospital.id)
    }
  }

  if (error) {
    return (
      <Container>
        <div className="text-center py-8">
          <p className="text-red-500">Error: {error.message}</p>
        </div>
      </Container>
    )
  }

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-foreground">
                  Manajemen Rumah Sakit
                </h1>
                <p className="text-muted-foreground">
                  Kelola data rumah sakit dan tenant sistem
                </p>
              </div>
              <Button onClick={() => setIsCreateDialogOpen(true)}>
                <Plus className="size-4 mr-2" />
                Tambah Rumah Sakit
              </Button>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Filter Rumah Sakit</CardTitle>
              <CardDescription>
                Filter berdasarkan status, tipe, atau pencarian
              </CardDescription>
            </CardHeader>
            <CardContent>
              <HospitalFilters filters={filters} onFiltersChange={setFilters} />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Rumah Sakit</CardTitle>
              <CardDescription>
                {data?.total || 0} rumah sakit ditemukan
              </CardDescription>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <div className="text-center py-8">
                  <p>Memuat data rumah sakit...</p>
                </div>
              ) : data?.items?.length === 0 ? (
                <div className="text-center py-8">
                  <p className="text-muted-foreground">Tidak ada rumah sakit ditemukan</p>
                </div>
              ) : (
                <div className="space-y-4">
                  {data?.items?.map((hospital) => (
                    <div
                      key={hospital.id}
                      className="flex items-center justify-between p-4 border rounded-lg"
                    >
                      <div className="flex items-center gap-4">
                        <div className="size-12 rounded-lg bg-primary/10 flex items-center justify-center">
                          <span className="text-lg font-semibold text-primary">
                            {hospital.name.substring(0, 2).toUpperCase()}
                          </span>
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="font-medium">{hospital.name}</h3>
                            {hospital.is_primary && (
                              <Badge variant="secondary">Utama</Badge>
                            )}
                            <Badge variant={hospital.is_active ? "default" : "destructive"}>
                              {hospital.is_active ? 'Aktif' : 'Nonaktif'}
                            </Badge>
                          </div>
                          <p className="text-sm text-muted-foreground">
                            {hospital.code} • {hospital.city}, {hospital.province}
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {hospital.tenant_type} • {hospital.bed_capacity || 0} TT
                          </p>
                        </div>
                      </div>

                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="sm">
                            <MoreHorizontal className="size-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem onClick={() => {
                            setSelectedHospital(hospital)
                            setIsEditDialogOpen(true)
                          }}>
                            Edit
                          </DropdownMenuItem>
                          <DropdownMenuItem onClick={() => handleToggleStatus(hospital)}>
                            {hospital.is_active ? 'Nonaktifkan' : 'Aktifkan'}
                          </DropdownMenuItem>
                          {!hospital.is_primary && (
                            <DropdownMenuItem onClick={() => handleSetPrimary(hospital)}>
                              Jadikan Utama
                            </DropdownMenuItem>
                          )}
                          <DropdownMenuItem 
                            onClick={() => handleDelete(hospital)}
                            className="text-red-600"
                          >
                            Hapus
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </Container>

      <HospitalDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
      />

      <HospitalDialog
        open={isEditDialogOpen}
        onOpenChange={setIsEditDialogOpen}
        mode="edit"
        hospital={selectedHospital}
      />
    </Fragment>
  )
}