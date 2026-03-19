import { Search } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useTenantTypes } from '@/lib/api/hospitals'

interface Filters {
  search: string
  is_active: boolean | null
  tenant_type: string
}

interface HospitalFiltersProps {
  filters: Filters
  onFiltersChange: (filters: Filters) => void
}

export function HospitalFilters({ filters, onFiltersChange }: HospitalFiltersProps) {
  const { data: tenantTypes } = useTenantTypes()

  const handleFilterChange = (key: keyof Filters, value: any) => {
    onFiltersChange({
      ...filters,
      [key]: value,
    })
  }

  const clearFilters = () => {
    onFiltersChange({
      search: '',
      is_active: null,
      tenant_type: '',
    })
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      <div className="relative">
        <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
        <Input
          placeholder="Cari rumah sakit..."
          value={filters.search}
          onChange={(e) => handleFilterChange('search', e.target.value)}
          className="pl-9"
        />
      </div>

      <Select
        value={filters.is_active === null ? 'all' : filters.is_active ? 'active' : 'inactive'}
        onValueChange={(value) => {
          if (value === 'all') handleFilterChange('is_active', null)
          else if (value === 'active') handleFilterChange('is_active', true)
          else handleFilterChange('is_active', false)
        }}
      >
        <SelectTrigger>
          <SelectValue placeholder="Status" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">Semua Status</SelectItem>
          <SelectItem value="active">Aktif</SelectItem>
          <SelectItem value="inactive">Nonaktif</SelectItem>
        </SelectContent>
      </Select>

      <Select
        value={filters.tenant_type}
        onValueChange={(value) => handleFilterChange('tenant_type', value)}
      >
        <SelectTrigger>
          <SelectValue placeholder="Tipe Tenant" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="">Semua Tipe</SelectItem>
          {tenantTypes?.map((type) => (
            <SelectItem key={type.value} value={type.value}>
              {type.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Button variant="outline" onClick={clearFilters}>
        Reset Filter
      </Button>
    </div>
  )
}