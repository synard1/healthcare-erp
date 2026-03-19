'use client';

import { Fragment, useEffect, useState } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Receipt, Package, Calendar, DollarSign, RefreshCw } from 'lucide-react';
import { ContentLoader } from '@/components/common/content-loader';
import { apiClient } from '@/lib/api/client';
import { useAuth } from '@/auth/context/auth-context';
import { toast } from 'sonner';

interface Subscription {
  id: string;
  hospital_id: string;
  product_id: string;
  plan_id: string | null;
  status: string; // active, inactive, trial, suspended, etc.
  plan_type: string; // monthly, yearly
  base_price: number | null;
  discount_percent: number;
  trial_ends_at: string | null;
  auto_renew: boolean;
  notes: string | null;
  valid_from: string;
  valid_until: string | null;
  created_at: string;
  updated_at: string;
  product: {
    id: string;
    name: string;
    description: string | null;
    is_active: boolean;
    sort_order: number;
  } | null;
  plan: {
    id: string;
    product_id: string;
    name: string;
    sku: string | null;
    description: string | null;
    icon: string | null;
    tier_level: number;
    price_monthly: number | null;
    price_yearly: number | null;
    max_users: number;
    max_storage_gb: number;
    is_active: boolean;
    is_recommended: boolean;
    sort_order: number;
    highlights: any | null;
    created_at: string;
    updated_at: string;
  } | null;
  addons: Array<{
    id: string;
    hospital_id: string;
    module_id: string;
    subscription_id: string;
    status: string;
    price_monthly: number | null;
    price_yearly: number | null;
    activated_at: string;
    expires_at: string | null;
    notes: string | null;
    created_at: string;
    updated_at: string;
  }>;
}

export function SubscriptionsBillingPage() {
  const { user } = useAuth();
  const [subscriptions, setSubscriptions] = useState<Subscription[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchSubscriptions();
  }, []);

  const fetchSubscriptions = async () => {
    try {
      setLoading(true);
      if (!user?.hospital_id) {
        setLoading(false);
        return;
      }

      const response = await apiClient.get('/subscriptions', {
        params: { hospital_id: user.hospital_id },
      });
      setSubscriptions(response.data || []);
    } catch (error) {
      console.error('Failed to fetch subscriptions:', error);
      toast.error('Gagal memuat data langganan');
    } finally {
      setLoading(false);
    }
  };

  const formatPrice = (price: number | null, currency: string = 'IDR') => {
    if (!price) return 'Custom';
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: currency,
      minimumFractionDigits: 0,
    }).format(price);
  };

  const formatDate = (dateString: string | null) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('id-ID', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  const getStatusBadge = (status: string) => {
    const variants: Record<string, 'default' | 'secondary' | 'destructive' | 'outline'> = {
      active: 'default',
      inactive: 'secondary',
      trial: 'outline',
      suspended: 'destructive',
      cancelled: 'secondary',
    };
    return <Badge variant={variants[status] || 'outline'}>{status.toUpperCase()}</Badge>;
  };

  if (loading) {
    return (
      <Container>
        <ContentLoader />
      </Container>
    );
  }

  if (!user?.hospital_id) {
    return (
      <Container>
        <div className="text-center py-16 text-muted-foreground">
          <Receipt className="size-12 mx-auto mb-4 opacity-50" />
          <p>Data rumah sakit tidak tersedia.</p>
        </div>
      </Container>
    );
  }

  if (subscriptions.length === 0) {
    return (
      <Container>
        <div className="text-center py-16 text-muted-foreground">
          <Receipt className="size-12 mx-auto mb-4 opacity-50" />
          <p className="text-lg font-medium mb-2">Belum Ada Langganan</p>
          <p>Anda belum memiliki langganan aktif. Pilih paket yang sesuai dengan kebutuhan rumah sakit.</p>
          <Button className="mt-6" asChild>
            <a href="/hospital-admin/subscriptions/plans">Lihat Paket Langganan</a>
          </Button>
        </div>
      </Container>
    );
  }

  // Separate active and inactive subscriptions
  const activeSubscriptions = subscriptions.filter(s => s.status === 'active' || s.status === 'trial');
  const inactiveSubscriptions = subscriptions.filter(s => s.status !== 'active' && s.status !== 'trial');

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div>
            <h1 className="text-2xl font-semibold">Tagihan Langganan</h1>
            <p className="text-muted-foreground">Kelola dan lihat status langganan rumah sakit</p>
          </div>

          {/* Active Subscriptions */}
          {activeSubscriptions.length > 0 && (
            <div>
              <h2 className="text-xl font-semibold mb-4">Langganan Aktif</h2>
              {activeSubscriptions.map((subscription) => (
                <Card key={subscription.id} className="mb-6">
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle className="flex items-center gap-2">
                          <Package className="size-5" />
                          {subscription.product?.name || 'Unknown Product'}
                        </CardTitle>
                        <CardDescription>
                          {subscription.plan?.name || 'No Plan'}
                          {subscription.plan_type && (
                            <span className="ml-2 capitalize">({subscription.plan_type})</span>
                          )}
                        </CardDescription>
                      </div>
                      {getStatusBadge(subscription.status)}
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                      <div>
                        <p className="text-sm font-medium text-muted-foreground mb-1">Tarif Bulanan</p>
                        <p className="text-xl font-bold flex items-center gap-2">
                          <DollarSign className="size-5" />
                          {formatPrice(subscription.base_price)}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm font-medium text-muted-foreground mb-1">Validitas</p>
                        <p className="text-sm flex items-center gap-2">
                          <Calendar className="size-4" />
                          {formatDate(subscription.valid_from)} - {formatDate(subscription.valid_until)}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm font-medium text-muted-foreground mb-1">Auto-Renew</p>
                        <p className="text-sm flex items-center gap-2">
                          <RefreshCw className="size-4" />
                          {subscription.auto_renew ? 'Aktif' : 'Nonaktif'}
                        </p>
                      </div>
                    </div>

                    {subscription.trial_ends_at && (
                      <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded">
                        <p className="text-sm text-yellow-800">
                          <strong>Trial berakhir:</strong> {formatDate(subscription.trial_ends_at)}
                        </p>
                      </div>
                    )}

                    {subscription.notes && (
                      <div className="mt-4">
                        <p className="text-sm text-muted-foreground">{subscription.notes}</p>
                      </div>
                    )}

                    {/* Add-ons */}
                    {subscription.addons && subscription.addons.length > 0 && (
                      <div className="mt-6 pt-4 border-t">
                        <h4 className="text-sm font-medium mb-3">Add-on Modules</h4>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          {subscription.addons.map((addon) => (
                            <Card key={addon.id} className="p-3">
                              <div className="flex justify-between items-start">
                                <div>
                                  <p className="font-medium text-sm">{addon.module_id.slice(0, 8)}...</p>
                                  <p className="text-xs text-muted-foreground">
                                    {formatPrice(addon.price_monthly)}
                                  </p>
                                </div>
                                <Badge variant={addon.status === 'active' ? 'default' : 'secondary'}>
                                  {addon.status}
                                </Badge>
                              </div>
                            </Card>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="mt-6 flex gap-3">
                      <Button variant="outline" onClick={fetchSubscriptions}>
                        <RefreshCw className="size-4 mr-2" />
                        Refresh
                      </Button>
                      <Button asChild>
                        <a href="/hospital-admin/subscriptions/plans">Ubah Paket</a>
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}

          {/* Inactive Subscriptions */}
          {inactiveSubscriptions.length > 0 && (
            <div>
              <h2 className="text-xl font-semibold mb-4">Langganan Tidak Aktif</h2>
              {inactiveSubscriptions.map((subscription) => (
                <Card key={subscription.id} className="mb-4 opacity-75">
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle>{subscription.product?.name || 'Unknown Product'}</CardTitle>
                        <CardDescription>{subscription.plan?.name || 'No Plan'}</CardDescription>
                      </div>
                      {getStatusBadge(subscription.status)}
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="flex justify-between items-center">
                      <div>
                        <p className="text-sm text-muted-foreground">
                          Langganan ini sudah tidak aktif.
                        </p>
                        <p className="text-xs text-muted-foreground mt-1">
                          expired: {formatDate(subscription.valid_until)}
                        </p>
                      </div>
                      <Button variant="outline" size="sm" asChild>
                        <a href="/hospital-admin/subscriptions/plans">Perbarui Langganan</a>
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}

          {/* Summary Card */}
          <Card className="mt-6">
            <CardHeader>
              <CardTitle>Ringkasan Langganan</CardTitle>
              <CardDescription>Jumlah langganan berdasarkan status</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="text-center p-4 bg-muted rounded-lg">
                  <p className="text-2xl font-bold">{subscriptions.length}</p>
                  <p className="text-sm text-muted-foreground">Total Langganan</p>
                </div>
                <div className="text-center p-4 bg-green-50 border border-green-200 rounded-lg">
                  <p className="text-2xl font-bold text-green-700">{activeSubscriptions.length}</p>
                  <p className="text-sm text-green-600">Aktif/Trial</p>
                </div>
                <div className="text-center p-4 bg-gray-50 border border-gray-200 rounded-lg">
                  <p className="text-2xl font-bold text-gray-700">{inactiveSubscriptions.length}</p>
                  <p className="text-sm text-gray-600">Tidak Aktif</p>
                </div>
                <div className="text-center p-4 bg-blue-50 border border-blue-200 rounded-lg">
                  <p className="text-2xl font-bold text-blue-700">
                    {activeSubscriptions.reduce((sum, sub) => sum + (sub.base_price || 0), 0).toLocaleString('id-ID')}
                  </p>
                  <p className="text-sm text-blue-600">Tarif Total/Bln</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
