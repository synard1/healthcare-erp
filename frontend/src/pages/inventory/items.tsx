import { useState } from 'react'
import { useAuth } from '@/auth/context/auth-context'
import { useInventoryItems, useCategories } from '@/lib/api/inventory'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Package, AlertTriangle, Search, Filter } from 'lucide-react'
import type { InventoryItemListResponse } from '@/lib/types/inventory'

export default function InventoryItemsPage() {
  const { user } = useAuth()
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [limit] = useState(20)
  const [selectedCategory, setSelectedCategory] = useState<string>('all')
  const [selectedItem, setSelectedItem] = useState<InventoryItemListResponse | null>(null)
  const [detailOpen, setDetailOpen] = useState(false)

  // Build query params
  const queryParams = {
    hospital_id: user?.hospital_id || '',
    category_id: selectedCategory !== 'all' ? selectedCategory : undefined,
    search: search || undefined,
    is_active: true,
    skip: (page - 1) * limit,
    limit,
  }

  const { data: items = [], isLoading, error, refetch } = useInventoryItems(queryParams)

  // Fetch categories for filter dropdown
  const { data: categories = [] } = useCategories(user?.hospital_id || '')

  const handleViewDetails = (item: InventoryItemListResponse) => {
    setSelectedItem(item)
    setDetailOpen(true)
  }

  const totalPages = Math.ceil((items as any).total || (items as any[]).length / limit)

  if (!user?.hospital_id) {
    return (
      <Alert variant="warning">
        <AlertTriangle className="h-4 w-4" />
        <AlertDescription>
          No hospital selected. Please ensure you are properly authenticated.
        </AlertDescription>
      </Alert>
    )
  }

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Package className="h-6 w-6" />
            Inventory Items
          </h1>
          <p className="text-muted-foreground">
            View and monitor inventory items and stock levels
          </p>
        </div>
        <Button onClick={() => refetch()} variant="outline">
          Refresh
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base flex items-center gap-2">
            <Filter className="h-4 w-4" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col md:flex-row gap-4">
            {/* Search */}
            <div className="flex-1 relative">
              <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search by name or SKU..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value)
                  setPage(1) // Reset to first page on search
                }}
                className="pl-8"
              />
            </div>

            {/* Category Filter */}
            <Select
              value={selectedCategory}
              onValueChange={(value) => {
                setSelectedCategory(value)
                setPage(1)
              }}
            >
              <SelectTrigger className="w-full md:w-[200px]">
                <SelectValue placeholder="All Categories" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Categories</SelectItem>
                {categories.map((cat) => (
                  <SelectItem key={cat.category_id} value={cat.category_id}>
                    {cat.code} - {cat.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Loading State */}
      {isLoading && (
        <Card>
          <CardContent className="p-6">
            <div className="space-y-3">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-12 w-full" />
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Error State */}
      {error && (
        <Alert variant="destructive">
          <AlertTriangle className="h-4 w-4" />
          <AlertDescription>
            Failed to load inventory items: {(error as Error).message}
          </AlertDescription>
        </Alert>
      )}

      {/* Results Table */}
      {!isLoading && !error && (
        <Card>
          <CardHeader>
            <CardTitle>Items ({items.length})</CardTitle>
            <CardDescription>
              Total stock value and quantity across all locations
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>SKU</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Category</TableHead>
                  <TableHead className="text-right">Stock</TableHead>
                  <TableHead className="text-right">Min Level</TableHead>
                  <TableHead className="text-right">Cost</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {(items as InventoryItemListResponse[]).map((item) => {
                  const isLowStock = item.total_stock < item.min_stock_level
                  const isCritical = item.is_critical || isLowStock

                  return (
                    <TableRow key={item.item_id}>
                      <TableCell className="font-mono text-sm">{item.sku}</TableCell>
                      <TableCell className="font-medium">{item.name}</TableCell>
                      <TableCell>
                        {item.category_code ? (
                          <Badge variant="secondary">
                            {item.category_code}
                          </Badge>
                        ) : (
                          <span className="text-muted-foreground">—</span>
                        )}
                      </TableCell>
                      <TableCell className="text-right font-mono font-semibold">
                        {item.total_stock.toFixed(0)}
                        {' '}
                        <span className="text-xs text-muted-foreground">{item.base_uom}</span>
                      </TableCell>
                      <TableCell className="text-right">
                        {item.min_stock_level.toFixed(0)}
                      </TableCell>
                      <TableCell className="text-right font-mono">
                        {item.cost_price ? `$${item.cost_price.toFixed(2)}` : '—'}
                      </TableCell>
                      <TableCell>
                        {isCritical ? (
                          <Badge variant="destructive">Critical</Badge>
                        ) : isLowStock ? (
                          <Badge variant="warning">Low Stock</Badge>
                        ) : (
                          <Badge variant="success">OK</Badge>
                        )}
                      </TableCell>
                      <TableCell className="text-right">
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => handleViewDetails(item)}
                        >
                          Details
                        </Button>
                      </TableCell>
                    </TableRow>
                  )
                })}
                {(items as any[]).length === 0 && (
                  <TableRow>
                    <TableCell colSpan={8} className="text-center py-8 text-muted-foreground">
                      No inventory items found matching your criteria
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-between mt-4">
                <p className="text-sm text-muted-foreground">
                  Showing page {page} of {totalPages}
                </p>
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    disabled={page === 1}
                  >
                    Previous
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                    disabled={page === totalPages}
                  >
                    Next
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Item Detail Dialog (Placeholder - would be a proper Dialog component) */}
      {selectedItem && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <Card className="w-full max-w-2xl mx-4">
            <CardHeader>
              <CardTitle>Item Details</CardTitle>
              <CardDescription>{selectedItem.sku}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-sm font-medium">Name</p>
                  <p className="text-sm text-muted-foreground">{selectedItem.name}</p>
                </div>
                <div>
                  <p className="text-sm font-medium">Category</p>
                  <p className="text-sm text-muted-foreground">
                    {selectedItem.category_name || '—'}
                  </p>
                </div>
                <div>
                  <p className="text-sm font-medium">Total Stock</p>
                  <p className="text-sm text-muted-foreground font-mono">
                    {selectedItem.total_stock.toFixed(0)} {selectedItem.base_uom}
                  </p>
                </div>
                <div>
                  <p className="text-sm font-medium">Min Stock Level</p>
                  <p className="text-sm text-muted-foreground">
                    {selectedItem.min_stock_level.toFixed(0)}
                  </p>
                </div>
                <div>
                  <p className="text-sm font-medium">Cost Price</p>
                  <p className="text-sm text-muted-foreground font-mono">
                    {selectedItem.cost_price ? `$${selectedItem.cost_price.toFixed(2)}` : '—'}
                  </p>
                </div>
                <div>
                  <p className="text-sm font-medium">Status</p>
                  <p className="text-sm text-muted-foreground">
                    {selectedItem.is_active ? 'Active' : 'Inactive'}
                  </p>
                </div>
              </div>
              <div className="mt-6 flex justify-end">
                <Button onClick={() => setDetailOpen(false)}>Close</Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}
