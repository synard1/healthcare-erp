'use client';

import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import {
  CreditCard,
  Package,
  ShoppingCart,
  Star,
  Users,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { Container } from '@/components/common/container';
import { getHospitalAdminDashboardMetrics, type HospitalAdminDashboardMetrics } from '@/api/dashboard';

export function HospitalAdminDashboardPage() {
  const router = useRouter();
  const { data, isLoading, error } = useQuery<HospitalAdminDashboardMetrics>({
    queryKey: ['hospital-admin-dashboard'],
    queryFn: getHospitalAdminDashboardMetrics,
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

  const handleCardClick = (path: string) => {
    router.push(path);
  };

  if (error) {
    return (
      <Container>
        <div className="flex items-center justify-center min-h-[400px]">
          <p className="text-destructive">Gagal memuat data dashboard</p>
        </div>
      </Container>
    );
  }

  const metrics = data || {
    active_licenses: [],
    shopping_cart: { item_count: 0, estimated_total: 0 },
    recent_orders: [],
    user_count: { total: 0, active_this_week: 0 },
    featured_products: [],
    notifications: [],
  };

  const metricCards = [
    {
      title: 'Lisensi Aktif',
      value: metrics.active_licenses.length.toString(),
      subtitle: 'Produk berlisensi',
      icon: CreditCard,
      color: 'bg-blue-500',
      textColor: 'text-blue-600',
      onClick: () => handleCardClick('/subscriptions'),
    },
    {
      title: 'Keranjang Belanja',
      value: metrics.shopping_cart.item_count.toString(),
      subtitle: formatCurrency(metrics.shopping_cart.estimated_total),
      icon: ShoppingCart,
      color: 'bg-green-500',
      textColor: 'text-green-600',
      onClick: () => handleCardClick('/carts'),
    },
    {
      title: 'Order Terbaru',
      value: metrics.recent_orders.length.toString(),
      subtitle: 'Order baru',
      icon: Package,
      color: 'bg-purple-500',
      textColor: 'text-purple-600',
      onClick: () => handleCardClick('/orders'),
    },
    {
      title: 'Total Pengguna',
      value: metrics.user_count.total.toString(),
      subtitle: `${metrics.user_count.active_this_week} aktif minggu ini`,
      icon: Users,
      color: 'bg-amber-500',
      textColor: 'text-amber-600',
      onClick: () => handleCardClick('/users'),
    },
  ];

  const getStatusBadgeVariant = (status: string) => {
    switch (status) {
      case 'pending_approval':
      case 'trial':
      case 'expiring':
        return 'outline';
      case 'approved':
      case 'payment_received':
      case 'completed':
      case 'active':
        return 'default';
      case 'rejected':
      case 'cancelled':
      case 'expired':
        return 'destructive';
      default:
        return 'default';
    }
  };

  return (
    <Container>
      <div className="space-y-6">
        <div className="flex flex-col gap-2">
          <h1 className="text-2xl font-semibold text-foreground">
            Dashboard Admin Rumah Sakit
          </h1>
          <p className="text-muted-foreground">
            Ringkasan operasional dan penilaian berlangganan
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

        {/* Featured Products Section */}
        <Card>
          <CardHeader>
            <CardTitle>Produk Unggulan</CardTitle>
            <CardDescription>
              Produk-produk rekomendasi untuk digunakan di rumah sakit Anda
            </CardDescription>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {Array.from({ length: 3 }).map((_, i) => (
                  <Card key={i} className="p-4">
                    <Skeleton className="h-5 w-3/4 mb-2" />
                    <Skeleton className="h-4 w-full mb-2" />
                    <Skeleton className="h-4 w-1/2" />
                  </Card>
                ))}
              </div>
            ) : metrics.featured_products.length === 0 ? (
              <p className="text-sm text-muted-foreground">Tidak ada produk unggulan</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {metrics.featured_products.map((product) => (
                  <Card
                    key={product.id}
                    className="cursor-pointer transition-shadow hover:shadow-md p-4"
                    onClick={() => handleCardClick(`/products/${product.id}`)}
                  >
                    <CardHeader className="p-0 pb-3">
                      <CardTitle className="text-base flex items-center gap-2">
                        <Star className="size-4 text-yellow-500" />
                        {product.name}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="p-0">
                      {product.description && (
                        <p className="text-sm text-muted-foreground mb-2 line-clamp-2">
                          {product.description}
                        </p>
                      )}
                      {product.price && (
                        <p className="text-lg font-semibold text-primary">
                          {formatCurrency(product.price)}
                        </p>
                      )}
                      <p className="text-xs text-muted-foreground mt-2">
                        Klik untuk melihat detail
                      </p>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recent Orders Preview */}
        <Card>
          <CardHeader>
            <CardTitle>Order Terbaru</CardTitle>
            <CardDescription>
              Status dan informasi order terakhir
            </CardDescription>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                {Array.from({ length: 5 }).map((_, i) => (
                  <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-muted/50">
                    <div className="space-y-2 flex-1">
                      <Skeleton className="h-4 w-3/4" />
                      <Skeleton className="h-3 w-1/2" />
                    </div>
                    <Skeleton className="h-6 w-20" />
                  </div>
                ))}
              </div>
            ) : metrics.recent_orders.length === 0 ? (
              <p className="text-sm text-muted-foreground">Belum ada order</p>
            ) : (
              <div className="space-y-3">
                {metrics.recent_orders.slice(0, 5).map((order, index) => (
                  <div
                    key={index}
                    className="flex items-center justify-between p-3 rounded-lg bg-muted/50 cursor-pointer hover:bg-muted transition-colors"
                    onClick={() => handleCardClick(`/orders/${order.order_number}`)}
                  >
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{order.order_number}</p>
                      <p className="text-xs text-muted-foreground">
                        {formatCurrency(order.total_amount)}
                      </p>
                    </div>
                    <span
                      className={`text-xs px-2 py-1 rounded-full ${
                        getStatusBadgeVariant(order.status) === 'default'
                          ? 'bg-primary/10 text-primary'
                          : getStatusBadgeVariant(order.status) === 'destructive'
                          ? 'bg-destructive/10 text-destructive'
                          : 'bg-muted text-muted-foreground'
                      }`}
                    >
                      {order.status.replace('_', ' ')}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </Container>
  );
}
