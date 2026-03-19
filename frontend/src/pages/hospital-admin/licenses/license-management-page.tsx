'use client';

import * as React from 'react';
import { Fragment, useState, useEffect, useMemo } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ContentLoader } from '@/components/common/content-loader';
import { subscriptionsApi, addonsApi, modulesApi } from '@/api/users';
import { useAuth } from '@/auth/context/auth-context';
import { toast } from 'sonner';
import { Package, Check, AlertTriangle, Calendar, Users } from 'lucide-react';

interface Subscription {
  id: string;
  hospital_id: string;
  product_id: string;
  plan_id: string | null;
  status: string;
  plan_type: string; // 'monthly' | 'yearly'
  base_price: number | null;
  discount_percent: number;
  valid_from: string;
  valid_until: string | null;
  trial_ends_at: string | null;
  auto_renew: boolean;
  notes: string | null;
  created_at: string;
  updated_at: string;
  product?: {
    id: string;
    name: string;
    description: string | null;
  };
  plan?: {
    id: string;
    name: string;
    tier_level: number;
    max_users: number;
    max_storage_gb: number;
  };
}

interface Addon {
  id: string;
  hospital_id: string;
  module_id: string;
  subscription_id?: string;
  status: string;
  price_monthly?: number;
  price_yearly?: number;
  activated_at: string;
  expires_at?: string;
  module?: {
    id: string;
    name: string;
    label: string;
    description?: string;
    feature_key?: string;
  };
}

function isExpiringSoon(validUntil: string | null, trialEndsAt: string | null): boolean {
  const now = new Date();
  const endDate = validUntil ? new Date(validUntil) : (trialEndsAt ? new Date(trialEndsAt) : null);
  if (!endDate) return false;
  const thirtyDaysFromNow = new Date();
  thirtyDaysFromNow.setDate(now.getDate() + 30);
  return endDate > now && endDate <= thirtyDaysFromNow;
}

function isExpired(validUntil: string | null, trialEndsAt: string | null): boolean {
  const now = new Date();
  const endDate = validUntil ? new Date(validUntil) : (trialEndsAt ? new Date(trialEndsAt) : null);
  if (!endDate) return false;
  return endDate < now;
}

function formatDate(dateString: string | null | undefined): string {
  if (!dateString) return '-';
  return new Date(dateString).toLocaleDateString('id-ID', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });
}

function formatPrice(price: number | null, currency: string = 'IDR'): string {
  if (price === null) return 'Custom';
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency,
    minimumFractionDigits: 0,
  }).format(price);
}

// Skeleton for subscription card
function SubscriptionCardSkeleton() {
  return (
    <Card className="mb-6">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="space-y-2">
            <div className="h-5 bg-muted/50 rounded w-48 animate-pulse" />
            <div className="h-4 bg-muted/50 rounded w-32 animate-pulse" />
          </div>
          <div className="h-6 bg-muted/50 rounded w-20 animate-pulse" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="space-y-2">
              <div className="h-4 bg-muted/50 rounded w-24 animate-pulse" />
              <div className="h-6 bg-muted/50 rounded w-32 animate-pulse" />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

// Skeleton for addon card
function AddonCardSkeleton() {
  return (
    <Card className="p-4">
      <div className="flex justify-between items-start">
        <div className="space-y-2 flex-1">
          <div className="h-4 bg-muted/50 rounded w-3/4 animate-pulse" />
          <div className="h-3 bg-muted/50 rounded w-1/2 animate-pulse" />
        </div>
        <div className="h-5 bg-muted/50 rounded w-12 animate-pulse" />
      </div>
    </Card>
  );
}

export function LicenseManagementPage() {
  const { user } = useAuth();
  const [subscriptions, setSubscriptions] = useState<Subscription[]>([]);
  const [addons, setAddons] = useState<Addon[]>([]);
  const [effectiveModules, setEffectiveModules] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingAddons, setLoadingAddons] = useState(true);
  const [loadingModules, setLoadingModules] = useState(true);

  const fetchSubscriptions = async () => {
    try {
      setLoading(true);
      if (!user?.hospital_id) {
        setLoading(false);
        return;
      }

      const response = await subscriptionsApi.list(user.hospital_id);
      setSubscriptions(response.data || []);
    } catch (error) {
      console.error('Failed to fetch subscriptions:', error);
      toast.error('Gagal memuat data langganan');
    } finally {
      setLoading(false);
    }
  };

  const fetchAddons = async () => {
    try {
      setLoadingAddons(true);
      if (!user?.hospital_id) {
        setLoadingAddons(false);
        return;
      }

      const response = await addonsApi.list(user.hospital_id);
      setAddons(response.data || []);
    } catch (error) {
      console.error('Failed to fetch addons:', error);
      toast.error('Gagal memuat data addon');
    } finally {
      setLoadingAddons(false);
    }
  };

  const fetchEffectiveModules = async () => {
    try {
      setLoadingModules(true);
      if (!user?.hospital_id) {
        setLoadingModules(false);
        return;
      }

      const response = await modulesApi.list();
      // Filter modules that are effective for this hospital based on subscriptions and addons
      // For now, just get all modules; in production we'd have an endpoint for effective modules
      setEffectiveModules(response.data || []);
    } catch (error) {
      console.error('Failed to fetch modules:', error);
      // Non-critical error, can continue
    } finally {
      setLoadingModules(false);
    }
  };

  useEffect(() => {
    fetchSubscriptions();
    fetchAddons();
    fetchEffectiveModules();
  }, [user?.hospital_id]);

  const activeSubscriptions = useMemo(
    () => subscriptions.filter(s => s.status === 'active' || s.status === 'trial'),
    [subscriptions]
  );

  const inactiveSubscriptions = useMemo(
    () => subscriptions.filter(s => !['active', 'trial'].includes(s.status)),
    [subscriptions]
  );

  const getPlanTypeBadge = (planType: string) => {
    return planType === 'monthly' ? 'Bulanan' : planType === 'yearly' ? 'Tahunan' : planType;
  };

  const getStatusBadgeVariant = (status: string): 'default' | 'secondary' | 'destructive' | 'outline' => {
    switch (status) {
      case 'active':
        return 'default';
      case 'trial':
        return 'outline';
      case 'inactive':
        return 'secondary';
      case 'suspended':
        return 'destructive';
      case 'cancelled':
        return 'secondary';
      default:
        return 'outline';
    }
  };

  const getLicenseStatus = (subscription: Subscription): { label: string; variant: 'default' | 'secondary' | 'destructive' | 'outline' } => {
    if (subscription.status === 'active') {
      if (subscription.valid_until && isExpiringSoon(subscription.valid_until, subscription.trial_ends_at)) {
        return { label: 'Aktif (Berakhir Segera)', variant: 'outline' };
      }
      if (subscription.valid_until && isExpired(subscription.valid_until, subscription.trial_ends_at)) {
        return { label: 'Kedaluwarsa', variant: 'destructive' };
      }
      return { label: 'Aktif', variant: 'default' };
    }
    if (subscription.status === 'trial') {
      if (subscription.trial_ends_at && isExpiringSoon(null, subscription.trial_ends_at)) {
        return { label: 'Trial (Berakhir Segera)', variant: 'outline' };
      }
      if (subscription.trial_ends_at && isExpired(null, subscription.trial_ends_at)) {
        return { label: 'Trial Kedaluwarsa', variant: 'destructive' };
      }
      return { label: 'Trial', variant: 'outline' };
    }
    return { label: subscription.status.toUpperCase(), variant: 'secondary' as const };
  };

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div>
            <h1 className="text-2xl font-semibold">Manajemen Lisensi</h1>
            <p className="text-muted-foreground">
              Kelola langganan produk dan penggunaan seat
            </p>
          </div>

          {/* Active Subscriptions */}
          {loading ? (
            <>
              <SubscriptionCardSkeleton />
              <SubscriptionCardSkeleton />
            </>
          ) : activeSubscriptions.length === 0 && inactiveSubscriptions.length === 0 ? (
            <Card>
              <CardContent className="py-12">
                <div className="text-center">
                  <Package className="size-12 mx-auto mb-4 opacity-50 text-muted-foreground" />
                  <h3 className="text-lg font-medium mb-2">Tidak Ada Langganan</h3>
                  <p className="text-muted-foreground">
                    Saat ini belum ada langganan aktif. Pilih paket yang sesuai dengan kebutuhan rumah sakit.
                  </p>
                  <Button className="mt-6" asChild>
                    <a href="/hospital-admin/subscriptions/plans">Lihat Paket Langganan</a>
                  </Button>
                </div>
              </CardContent>
            </Card>
          ) : (
            <>
              {/* Active Subscriptions */}
              {activeSubscriptions.length > 0 && (
                <div>
                  <h2 className="text-xl font-semibold mb-4">Langganan Aktif</h2>
                  {activeSubscriptions.map((subscription) => {
                    const licenseStatus = getLicenseStatus(subscription);
                    const expiring = isExpiringSoon(subscription.valid_until, subscription.trial_ends_at);

                    return (
                      <Card key={subscription.id} className="mb-6">
                        <CardHeader>
                          <div className="flex items-center justify-between">
                            <div className="flex-1">
                              <CardTitle className="flex items-center gap-2">
                                <Package className="size-5" />
                                {subscription.product?.name || 'Unknown Product'}
                              </CardTitle>
                              <CardDescription>
                                {subscription.plan?.name || 'No Plan'}
                                <span className="ml-2">
                                  <Badge variant="outline">{getPlanTypeBadge(subscription.plan_type)}</Badge>
                                </span>
                              </CardDescription>
                            </div>
                            <div className="flex items-center gap-3">
                              {expiring && (
                                <Badge variant="outline" className="border-yellow-500 text-yellow-600">
                                  <AlertTriangle className="size-3 mr-1" />
                                  Berakhir Segera
                                </Badge>
                              )}
                              <Badge variant={licenseStatus.variant}>{licenseStatus.label}</Badge>
                            </div>
                          </div>
                        </CardHeader>
                        <CardContent>
                          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                            <div className="flex items-start gap-3">
                              <Users className="size-5 text-muted-foreground mt-0.5" />
                              <div>
                                <p className="text-sm font-medium text-muted-foreground">Kapasitas Pengguna</p>
                                <p className="text-lg font-bold">
                                  {subscription.plan?.max_users === -1
                                    ? 'Unlimited'
                                    : subscription.plan?.max_users || 0}
                                </p>
                              </div>
                            </div>

                            <div className="flex items-start gap-3">
                              <Calendar className="size-5 text-muted-foreground mt-0.5" />
                              <div>
                                <p className="text-sm font-medium text-muted-foreground">periode Validitas</p>
                                <p className="text-sm">
                                  {formatDate(subscription.valid_from)} - {formatDate(subscription.valid_until)}
                                </p>
                              </div>
                            </div>

                            <div className="flex items-start gap-3">
                              <Package className="size-5 text-muted-foreground mt-0.5" />
                              <div>
                                <p className="text-sm font-medium text-muted-foreground">Tarif Bulanan</p>
                                <p className="text-lg font-bold">
                                  {formatPrice(subscription.base_price, 'IDR')}
                                </p>
                              </div>
                            </div>

                            <div className="flex items-start gap-3">
                              <Check className="size-5 text-muted-foreground mt-0.5" />
                              <div>
                                <p className="text-sm font-medium text-muted-foreground">Auto-Renew</p>
                                <p className="text-sm font-medium">
                                  {subscription.auto_renew ? 'Aktif' : 'Nonaktif'}
                                </p>
                              </div>
                            </div>
                          </div>

                          {subscription.trial_ends_at && subscription.status === 'trial' && (
                            <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded">
                              <p className="text-sm text-yellow-800">
                                <strong>Trial berakhir:</strong> {formatDate(subscription.trial_ends_at)}
                              </p>
                            </div>
                          )}

                          <div className="mt-4 flex gap-3">
                            <Button variant="outline" size="sm" asChild>
                              <a href={`/hospital-admin/subscriptions/plans`}>Ubah Paket</a>
                            </Button>
                            {subscription.notes && (
                              <p className="text-sm text-muted-foreground self-center">
                                {subscription.notes}
                              </p>
                            )}
                          </div>
                        </CardContent>
                      </Card>
                    );
                  })}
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
                          <Badge variant={getStatusBadgeVariant(subscription.status)}>
                            {subscription.status.toUpperCase()}
                          </Badge>
                        </div>
                      </CardHeader>
                      <CardContent>
                        <div className="flex justify-between items-center">
                          <div>
                            <p className="text-sm text-muted-foreground">
                              Langganan ini sudah tidak aktif.
                            </p>
                            {subscription.valid_until && (
                              <p className="text-xs text-muted-foreground mt-1">
                                Berakhir: {formatDate(subscription.valid_until)}
                              </p>
                            )}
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
            </>
          )}

          {/* Addons Section */}
          <Card>
            <CardHeader>
              <CardTitle>Add-on Modules</CardTitle>
              <CardDescription>Module tambahan yang diaktifkan untuk rumah sakit</CardDescription>
            </CardHeader>
            <CardContent>
              {loadingAddons ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {Array.from({ length: 3 }).map((_, i) => (
                    <AddonCardSkeleton key={i} />
                  ))}
                </div>
              ) : addons.length === 0 ? (
                <div className="text-center py-8">
                  <Package className="size-12 mx-auto mb-4 opacity-50 text-muted-foreground" />
                  <p className="text-muted-foreground">Tidak ada addon yang diaktifkan.</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {addons.map((addon) => (
                    <Card key={addon.id} className="p-4">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <p className="font-medium">{addon.module?.label || addon.module?.name || 'Unknown Module'}</p>
                          {addon.module?.description && (
                            <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                              {addon.module.description}
                            </p>
                          )}
                          {addon.price_monthly && (
                            <p className="text-sm font-semibold mt-2">
                              {formatPrice(addon.price_monthly, 'IDR')}/bulan
                            </p>
                          )}
                          <p className="text-xs text-muted-foreground mt-1">
                            Aktif sejak: {formatDate(addon.activated_at)}
                          </p>
                          {addon.expires_at && (
                            <p className="text-xs text-muted-foreground">
                              Berakhir: {formatDate(addon.expires_at)}
                            </p>
                          )}
                        </div>
                        <Badge variant={addon.status === 'active' ? 'default' : 'secondary'}>
                          {addon.status}
                        </Badge>
                      </div>
                    </Card>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Effective Modules Summary */}
          <Card className="mt-6">
            <CardHeader>
              <CardTitle>Ringkasan Lisensi</CardTitle>
              <CardDescription>Total langganan dan kapasitas yang digunakan</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="text-center p-4 bg-muted rounded-lg">
                  <p className="text-2xl font-bold">{subscriptions.length}</p>
                  <p className="text-sm text-muted-foreground">Total Langganan</p>
                </div>
                <div className="text-center p-4 bg-green-50 border border-green-200 rounded-lg">
                  <p className="text-2xl font-bold text-green-700">{activeSubscriptions.length}</p>
                  <p className="text-sm text-green-600">Langganan Aktif</p>
                </div>
                <div className="text-center p-4 bg-blue-50 border border-blue-200 rounded-lg">
                  <p className="text-2xl font-bold text-blue-700">{addons.length}</p>
                  <p className="text-sm text-blue-600">Add-on Modules</p>
                </div>
                <div className="text-center p-4 bg-purple-50 border border-purple-200 rounded-lg">
                  <p className="text-2xl font-bold text-purple-700">
                    {activeSubscriptions.reduce((sum, sub) => sum + (sub.base_price || 0), 0).toLocaleString('id-ID')}
                  </p>
                  <p className="text-sm text-purple-600">Total Tarif/Bln</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
