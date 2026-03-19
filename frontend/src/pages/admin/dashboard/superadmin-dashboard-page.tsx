'use client';

import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import {
  Activity,
  AlertTriangle,
  DollarSign,
  Hospital,
  ShoppingCart,
  Users,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { Container } from '@/components/common/container';
import { getSuperadminDashboardMetrics, type SuperadminDashboardMetrics } from '@/api/dashboard';

export function SuperadminDashboardPage() {
  const router = useRouter();
  const { data, isLoading, error } = useQuery<SuperadminDashboardMetrics>({
    queryKey: ['superadmin-dashboard'],
    queryFn: getSuperadminDashboardMetrics,
    retry: false,
    staleTime: 60_000,
  });

  const formatCurrency = (value: number): string => {
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: 'IDR',
      minimumFractionDigits: 0,
    }).format(value);
  };

  const formatDate = (dateStr: string): string => {
    return new Date(dateStr).toLocaleDateString('id-ID', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    });
  };

  const formatRelativeTime = (dateStr: string): string => {
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffDays === 0) {
      return 'Today';
    } else if (diffDays === 1) {
      return 'Yesterday';
    } else if (diffDays < 7) {
      return `${diffDays} days ago`;
    } else {
      return formatDate(dateStr);
    }
  };

  const getSystemHealthColor = (status: string): string => {
    switch (status) {
      case 'ok':
        return 'text-green-600';
      case 'degraded':
        return 'text-yellow-600';
      case 'down':
        return 'text-red-600';
      default:
        return 'text-muted-foreground';
    }
  };

  const handleCardClick = (path: string) => {
    router.push(path);
  };

  if (error) {
    return (
      <Container>
        <div className="flex items-center justify-center min-h-[400px]">
          <p className="text-destructive">Failed to load dashboard metrics</p>
        </div>
      </Container>
    );
  }

  const metrics = data || {
    hospitals: { total: 0, active: 0, inactive: 0 },
    pending_orders: { count: 0, recent: [] },
    license_expirations: { next_30_days: 0, expiring_soon: [] },
    system_health: { api_response_time_ms: 0, db_status: 'ok', error_rate_last_hour: 0 },
    recent_activity: [],
    revenue_summary: { today: 0, this_month: 0, this_year: 0 },
  };

  const metricCards = [
    {
      title: 'Total Rumah Sakit',
      value: metrics.hospitals.total.toString(),
      subtitle: `${metrics.hospitals.active} aktif`,
      icon: Hospital,
      color: 'bg-blue-500',
      textColor: 'text-blue-600',
      onClick: () => handleCardClick('/tenants'),
    },
    {
      title: 'Order Menunggu Approval',
      value: metrics.pending_orders.count.toString(),
      subtitle: 'Perlu ditinjau',
      icon: ShoppingCart,
      color: 'bg-amber-500',
      textColor: 'text-amber-600',
      onClick: () => handleCardClick('/orders?status=pending_approval'),
    },
    {
      title: 'Lisensi Akan Expire',
      value: metrics.license_expirations.next_30_days.toString(),
      subtitle: '30 hari ke depan',
      icon: AlertTriangle,
      color: metrics.license_expirations.next_30_days > 0 ? 'bg-red-500' : 'bg-green-500',
      textColor: metrics.license_expirations.next_30_days > 0 ? 'text-red-600' : 'text-green-600',
      onClick: () => handleCardClick('/subscriptions?filter=expiring'),
    },
    {
      title: 'System Health',
      value: metrics.system_health.db_status === 'ok' ? 'OK' : 'WARNING',
      subtitle: `${metrics.system_health.api_response_time_ms}ms avg`,
      icon: Activity,
      color: metrics.system_health.db_status === 'ok' ? 'bg-green-500' : 'bg-yellow-500',
      textColor: getSystemHealthColor(metrics.system_health.db_status),
      onClick: () => handleCardClick('/system-health'),
    },
  ];

  return (
    <Container>
      <div className="space-y-6">
        <div className="flex flex-col gap-2">
          <h1 className="text-2xl font-semibold text-foreground">
            Dashboard Superadmin
          </h1>
          <p className="text-muted-foreground">
            Ringkasan sistem dan overview seluruh rumah sakit
          </p>
        </div>

        {/* Metric Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {metricCards.map((card, index) => (
            <Card
              key={index}
              className="cursor-pointer transition-shadow hover:shadow-md"
              onClick={card.onClick}
            >
              <CardContent className="pt-5">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <p className="text-sm text-muted-foreground">{card.title}</p>
                    {isLoading ? (
                      <Skeleton className="h-8 w-24 mt-1" />
                    ) : (
                      <p className="text-2xl font-bold mt-1">{card.value}</p>
                    )}
                    {isLoading ? (
                      <Skeleton className="h-4 w-32 mt-1" />
                    ) : (
                      <p className={`text-xs mt-1 ${card.textColor}`}>{card.subtitle}</p>
                    )}
                  </div>
                  <div className={`p-2 rounded-lg ${card.color} bg-opacity-10`}>
                    <card.icon className={`size-5 ${card.textColor}`} />
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Second Row: Recent Activity & Revenue Summary */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Recent Activity */}
          <Card>
            <CardHeader>
              <CardTitle>Aktivitas Terbaru</CardTitle>
              <CardDescription>
                Usulan aktivitas terbaru di seluruh sistem
              </CardDescription>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <div className="space-y-4">
                  {Array.from({ length: 5 }).map((_, i) => (
                    <div key={i} className="flex items-center gap-3">
                      <Skeleton className="h-10 w-10 rounded-full" />
                      <div className="flex-1 space-y-2">
                        <Skeleton className="h-4 w-3/4" />
                        <Skeleton className="h-3 w-1/2" />
                      </div>
                      <Skeleton className="h-3 w-20" />
                    </div>
                  ))}
                </div>
              ) : (
                <div className="space-y-3">
                  {metrics.recent_activity.length === 0 ? (
                    <p className="text-sm text-muted-foreground">Tidak ada aktivitas terbaru</p>
                  ) : (
                    metrics.recent_activity.slice(0, 10).map((activity, index) => (
                      <div
                        key={index}
                        className="flex items-start gap-3 p-3 rounded-lg bg-muted/50"
                      >
                        <div className="size-8 rounded-full bg-primary/10 flex items-center justify-center flex-shrink-0">
                          <Activity className="size-4 text-primary" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium truncate">{activity.action}</p>
                          <p className="text-xs text-muted-foreground">
                            oleh {activity.user_name} • {activity.hospital_name}
                          </p>
                        </div>
                        <span className="text-xs text-muted-foreground flex-shrink-0">
                          {formatRelativeTime(activity.created_at)}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Revenue Summary */}
          <Card>
            <CardHeader>
              <CardTitle>Ringkasan Pendapatan</CardTitle>
              <CardDescription>
                Pendapatan berdasarkan periode waktu
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                <div className="flex items-center justify-between p-4 rounded-lg bg-muted/50">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-green-100">
                      <DollarSign className="size-5 text-green-600" />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Hari Ini</p>
                      {isLoading ? (
                        <Skeleton className="h-6 w-32" />
                      ) : (
                        <p className="text-lg font-semibold">
                          {formatCurrency(metrics.revenue_summary.today)}
                        </p>
                      )}
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between p-4 rounded-lg bg-muted/50">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-blue-100">
                      <DollarSign className="size-5 text-blue-600" />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Bulan Ini</p>
                      {isLoading ? (
                        <Skeleton className="h-6 w-32" />
                      ) : (
                        <p className="text-lg font-semibold">
                          {formatCurrency(metrics.revenue_summary.this_month)}
                        </p>
                      )}
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between p-4 rounded-lg bg-muted/50">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-purple-100">
                      <DollarSign className="size-5 text-purple-600" />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Tahun Ini</p>
                      {isLoading ? (
                        <Skeleton className="h-6 w-32" />
                      ) : (
                        <p className="text-lg font-semibold">
                          {formatCurrency(metrics.revenue_summary.this_year)}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </Container>
  );
}
