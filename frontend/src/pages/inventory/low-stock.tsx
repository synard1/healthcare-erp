import { useMemo } from 'react'
import { useAuth } from '@/auth/context/auth-context'
import { useLowStockAlerts, useInventoryItems } from '@/lib/api/inventory'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Skeleton } from '@/components/ui/skeleton'
import { Badge } from '@/components/ui/badge'
import {
  Package,
  AlertTriangle,
  AlertCircle,
  RefreshCw,
  TrendingDown,
  Download,
} from 'lucide-react'
import dynamic from 'next/dynamic'
import type { LowStockAlert } from '@/lib/types/inventory'

// Dynamic import for ApexCharts to avoid SSR issues
const ReactApexChart = dynamic(() => import('react-apexcharts'), { ssr: false })

export default function LowStockPage() {
  const { user } = useAuth()
  const hospitalId = user?.hospital_id || ''

  const { data: alerts = [], isLoading, error, refetch } = useLowStockAlerts(hospitalId)

  // Calculate summary stats
  const totalAlerts = alerts.length
  const totalDeficit = alerts.reduce((sum, alert) => sum + alert.deficit, 0)
  const criticalAlerts = alerts.filter((a) => a.current_stock <= a.min_stock_level * 0.3).length
  const warningAlerts = alerts.filter(
    (a) => a.current_stock > a.min_stock_level * 0.3 && a.current_stock < a.min_stock_level
  ).length

  // Group by category for charts
  const categoriesData = useMemo(() => {
    const categoryMap = new Map<string, number>()
    alerts.forEach((alert) => {
      const catName = alert.category_name || 'Uncategorized'
      const current = categoryMap.get(catName) || 0
      categoryMap.set(catName, current + 1)
    })
    return Array.from(categoryMap.entries())
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count)
  }, [alerts])

  // Severity distribution for pie chart
  const severityData = useMemo(() => [
    { label: 'Critical', value: criticalAlerts, color: '#ef4444' },
    { label: 'Low Stock', value: warningAlerts, color: '#f59e0b' },
    { label: 'Marginal', value: totalAlerts - criticalAlerts - warningAlerts, color: '#3b82f6' },
  ], [criticalAlerts, warningAlerts, totalAlerts])

  // Bar chart data: Top items by deficit
  const barChartData = useMemo(() => {
    return alerts
      .map((alert) => ({
        name: alert.name.length > 20 ? alert.name.substring(0, 20) + '...' : alert.name,
        deficit: alert.deficit,
        current: alert.current_stock,
        min: alert.min_stock_level,
      }))
      .sort((a, b) => b.deficit - a.deficit)
      .slice(0, 10) // Top 10
  }, [alerts])

  // CSV export function
  const exportToCSV = () => {
    const headers = ['Item', 'SKU', 'Location', 'Current Stock', 'Min Level', 'Deficit', 'Category']
    const csvContent = [
      headers.join(','),
      ...alerts.map((alert) =>
        [
          `"${alert.name}"`,
          `"${alert.sku}"`,
          `"${alert.location_name || 'All'}"`,
          alert.current_stock,
          alert.min_stock_level,
          alert.deficit,
          `"${alert.category_name || ''}"`,
        ].join(',')
      ),
    ].join('\n')

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = `low-stock-alerts-${new Date().toISOString().split('T')[0]}.csv`
    link.click()
  }

  if (!hospitalId) {
    return (
      <Alert variant="warning">
        <AlertTriangle className="h-4 w-4" />
        <AlertDescription>
          No hospital selected. Please ensure you are properly authenticated.
        </AlertDescription>
      </Alert>
    )
  }

  const chartOptions = {
    chart: {
      background: 'transparent',
      toolbar: { show: false },
    },
    theme: { mode: 'light' },
    plotOptions: {
      bar: {
        horizontal: true,
        borderRadius: 4,
        distributed: true,
      },
    },
    dataLabels: { enabled: false },
    xaxis: {
      categories: barChartData.map((d) => d.name),
      title: { text: 'Deficit (units)' },
    },
    yaxis: { title: { text: '' } },
    colors: ['#ef4444', '#f59e0b', '#3b82f6', '#10b981', '#6366f1', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316', '#84cc16'],
    grid: {
      borderColor: '#e5e7eb',
      strokeDashArray: 4,
    },
    tooltip: {
      custom: function({ seriesIndex, dataPointIndex, w }: any) {
        const item = barChartData[dataPointIndex]
        return `
          <div class="p-2 bg-white border rounded shadow">
            <p class="font-semibold">${item.name}</p>
            <p>Deficit: ${item.deficit.toFixed(0)} units</p>
            <p>Current: ${item.current.toFixed(0)}</p>
            <p>Min: ${item.min.toFixed(0)}</p>
          </div>
        `
      }
    },
  }

  const pieChartOptions = {
    chart: {
      background: 'transparent',
      toolbar: { show: false },
    },
    theme: { mode: 'light' },
    labels: severityData.map(d => d.label),
    colors: severityData.map(d => d.color),
    legend: { position: 'bottom' as const },
    plotOptions: {
      pie: {
        donut: {
          size: '60%',
          labels: { show: true, total: { show: true, label: 'Alerts' } }
        }
      }
    },
    tooltip: {
      callbacks: {
        label: function({ seriesIndex, value }: any) {
          return `${severityData[seriesIndex].label}: ${value} (${((value/totalAlerts)*100).toFixed(1)}%)`
        }
      }
    }
  }

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <AlertTriangle className="h-6 w-6 text-warning" />
            Low Stock Alerts
          </h1>
          <p className="text-muted-foreground">
            Items below minimum stock level requiring attention
          </p>
        </div>
        <div className="flex gap-2">
          <Button onClick={() => refetch()} variant="outline">
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
          {alerts.length > 0 && (
            <Button onClick={exportToCSV} variant="outline">
              <Download className="h-4 w-4 mr-2" />
              Export CSV
            </Button>
          )}
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Alerts</CardTitle>
            <AlertTriangle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalAlerts}</div>
            <p className="text-xs text-muted-foreground">
              Items below threshold
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Critical</CardTitle>
            <AlertCircle className="h-4 w-4 text-destructive" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-destructive">{criticalAlerts}</div>
            <p className="text-xs text-muted-foreground">
              Below 30% of min level
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Low Stock</CardTitle>
            <TrendingDown className="h-4 w-4 text-warning" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-warning">{warningAlerts}</div>
            <p className="text-xs text-muted-foreground">
              Below min level
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Deficit</CardTitle>
            <Package className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalDeficit.toFixed(0)}</div>
            <p className="text-xs text-muted-foreground">
              Units needed to reach min
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row */}
      {!isLoading && !error && totalAlerts > 0 && (
        <div className="grid gap-4 md:grid-cols-2">
          {/* Severity Distribution Pie Chart */}
          <Card>
            <CardHeader>
              <CardTitle>Alert Severity</CardTitle>
              <CardDescription>Distribution by stock level</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                <ReactApexChart
                  options={pieChartOptions}
                  series={severityData.map(d => d.value)}
                  type="donut"
                  height="100%"
                />
              </div>
            </CardContent>
          </Card>

          {/* Top Deficits Bar Chart */}
          <Card>
            <CardHeader>
              <CardTitle>Top 10 Deficits</CardTitle>
              <CardDescription>Items with largest shortfall</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                <ReactApexChart
                  options={chartOptions}
                  series={[{ name: 'Deficit', data: barChartData.map(d => d.deficit) }]}
                  type="bar"
                  height="100%"
                />
              </div>
              <div className="mt-4 text-xs text-muted-foreground">
                Showing top {barChartData.length} items by deficit amount
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Category Distribution */}
      {!isLoading && !error && categoriesData.length > 1 && (
        <Card>
          <CardHeader>
            <CardTitle>Alerts by Category</CardTitle>
            <CardDescription>Which categories need most attention</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              {categoriesData.slice(0, 8).map((cat, idx) => (
                <div key={cat.name} className="flex items-center justify-between p-3 border rounded-lg">
                  <div>
                    <p className="font-medium text-sm">{cat.name}</p>
                    <p className="text-xs text-muted-foreground">{cat.count} items</p>
                  </div>
                  <Badge variant={cat.count > 5 ? 'destructive' : cat.count > 2 ? 'warning' : 'secondary'}>
                    {cat.count}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Main Alerts Table */}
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

      {error && (
        <Alert variant="destructive">
          <AlertTriangle className="h-4 w-4" />
          <AlertDescription>
            Failed to load low stock alerts: {(error as Error).message}
          </AlertDescription>
        </Alert>
      )}

      {!isLoading && !error && (
        <Card>
          <CardHeader>
            <CardTitle>Detailed Alerts ({alerts.length})</CardTitle>
            <CardDescription>
              Items where available quantity is below minimum stock level
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Item</TableHead>
                  <TableHead>SKU</TableHead>
                  <TableHead>Location</TableHead>
                  <TableHead className="text-right">Current</TableHead>
                  <TableHead className="text-right">Min Level</TableHead>
                  <TableHead className="text-right">Deficit</TableHead>
                  <TableHead>Category</TableHead>
                  <TableHead>Severity</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {alerts.map((alert) => {
                  const deficitPercent = (alert.deficit / alert.min_stock_level) * 100
                  const isCritical = alert.current_stock <= alert.min_stock_level * 0.3

                  return (
                    <TableRow key={`${alert.item_id}-${alert.location_id || 'all'}`}>
                      <TableCell className="font-medium">{alert.name}</TableCell>
                      <TableCell className="font-mono text-sm">{alert.sku}</TableCell>
                      <TableCell>
                        {alert.location_name ? (
                          <Badge variant="outline">{alert.location_name}</Badge>
                        ) : (
                          <span className="text-muted-foreground">All Locations</span>
                        )}
                      </TableCell>
                      <TableCell className="text-right font-mono font-semibold text-destructive">
                        {alert.current_stock.toFixed(0)}
                      </TableCell>
                      <TableCell className="text-right font-mono">
                        {alert.min_stock_level.toFixed(0)}
                      </TableCell>
                      <TableCell className="text-right font-mono font-bold text-destructive">
                        -{alert.deficit.toFixed(0)} ({deficitPercent.toFixed(1)}%)
                      </TableCell>
                      <TableCell>
                        {alert.category_name ? (
                          <Badge variant="secondary">{alert.category_name}</Badge>
                        ) : (
                          <span className="text-muted-foreground">—</span>
                        )}
                      </TableCell>
                      <TableCell>
                        {isCritical ? (
                          <Badge variant="destructive">Critical</Badge>
                        ) : (
                          <Badge variant="warning">Low</Badge>
                        )}
                      </TableCell>
                    </TableRow>
                  )
                })}
                {alerts.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={8} className="text-center py-12 text-muted-foreground">
                      <div className="flex flex-col items-center gap-2">
                        <Package className="h-12 w-12 text-muted-foreground/50" />
                        <p className="font-medium">No low stock alerts</p>
                        <p className="text-sm">All items are above minimum stock levels</p>
                      </div>
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}

      {/* Reorder Recommendations */}
      {!isLoading && !error && alerts.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Reorder Recommendations</CardTitle>
            <CardDescription>
              Suggested order quantities to restore buffer stock (min stock × 1.5)
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {alerts
                .filter((a) => a.deficit > 0)
                .sort((a, b) => b.deficit - a.deficit)
                .slice(0, 12) // Show top 12
                .map((alert) => {
                  const suggestedOrder = Math.ceil(alert.min_stock_level * 1.5 - alert.current_stock)
                  const isHighPriority = alert.current_stock <= alert.min_stock_level * 0.3

                  return (
                    <div
                      key={`${alert.item_id}-${alert.location_id || 'all'}`}
                      className={`p-4 border rounded-lg ${isHighPriority ? 'border-destructive/50 bg-destructive/5' : ''}`}
                    >
                      <div className="flex justify-between items-start mb-2">
                        <div>
                          <p className="font-medium line-clamp-2">{alert.name}</p>
                          <p className="text-sm text-muted-foreground font-mono">{alert.sku}</p>
                        </div>
                        {isHighPriority && (
                          <Badge variant="destructive" className="text-xs">Critical</Badge>
                        )}
                      </div>
                      <div className="grid grid-cols-2 gap-2 text-sm">
                        <div>
                          <p className="text-muted-foreground">Current</p>
                          <p className="font-mono font-semibold text-destructive">
                            {alert.current_stock.toFixed(0)}
                          </p>
                        </div>
                        <div>
                          <p className="text-muted-foreground">Minimum</p>
                          <p className="font-mono">{alert.min_stock_level.toFixed(0)}</p>
                        </div>
                        <div className="col-span-2">
                          <p className="text-muted-foreground">Recommended Order</p>
                          <p className="font-mono font-bold text-primary text-lg">
                            {suggestedOrder} units
                          </p>
                        </div>
                      </div>
                    </div>
                  )
                })}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
