'use client';

import { Fragment, useEffect, useState } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Package, Check, Loader2, Zap, CheckCircle2, ChevronDown, ChevronRight } from 'lucide-react';
import { apiClient } from '@/lib/api/client';
import { useAuth } from '@/auth/context/auth-context';
import { toast } from 'sonner';
import { Badge } from '@/components/ui/badge';

interface Plan {
  id: string;
  product_id: string;
  name: string;
  sku: string | null;
  description: string | null;
  icon: string | null;
  tier_level: number;
  price_monthly: number | null;
  price_yearly: number | null;
  currency: string;
  max_users: number;
  max_storage_gb: number;
  is_active: boolean;
  is_recommended: boolean;
  sort_order: number;
  highlights: any | null;
  created_at: string;
  updated_at: string;
  plan_modules?: Array<{
    id: string;
    plan_id: string;
    module_id: string;
    is_included: boolean;
    is_limited: boolean;
    limit_config: any | null;
    max_feature_tier: number;
    created_at: string;
    module: {
      id: string;
      name: string;
      label: string;
      description: string | null;
      icon: string | null;
      path: string | null;
      feature_key: string | null;
      is_active: boolean;
      is_addon: boolean;
      addon_price_monthly: number | null;
      addon_price_yearly: number | null;
      category: string | null;
      sort_order: number;
      created_at: string;
      updated_at: string;
      product_id: string | null;
    } | null;
  }>;
}

interface Product {
  id: string;
  name: string;
  description: string | null;
  is_active: boolean;
  sort_order: number;
  modules?: Array<{
    id: string;
    name: string;
    label: string;
    description: string | null;
    icon: string | null;
    path: string | null;
    feature_key: string | null;
    is_active: boolean;
    is_addon: boolean;
    addon_price_monthly: number | null;
    addon_price_yearly: number | null;
    category: string | null;
    sort_order: number;
    created_at: string;
    updated_at: string;
    product_id: string | null;
  }>;
  plans: Plan[];
}

export function SubscriptionsPlansPage() {
  const { user } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [subscribing, setSubscribing] = useState<string | null>(null);
  const [expandedProducts, setExpandedProducts] = useState<Set<string>>(new Set());

  useEffect(() => {
    fetchProductsAndPlans();
  }, []);

  const fetchProductsAndPlans = async () => {
    try {
      setLoading(true);
      // Fetch active products with modules included
      const productsResponse = await apiClient.get('/products', {
        params: { is_active: true, include_modules: true, order: 'sort_order.asc,name.asc' },
      });
      const activeProducts = productsResponse.data;

      // Fetch plans for each product
      const productsWithPlans = await Promise.all(
        activeProducts.map(async (product: any) => {
          try {
            const plansResponse = await apiClient.get(`/products/${product.id}/plans`);
            return {
              ...product,
              plans: plansResponse.data || [],
            };
          } catch (err) {
            console.error(`Failed to fetch plans for product ${product.id}:`, err);
            return { ...product, plans: [] };
          }
        })
      );

      // Filter products that have at least one active plan
      const filteredProducts = productsWithPlans.filter((p: Product) => p.plans.length > 0);

      // Initialize all products as expanded by default
      setExpandedProducts(new Set(filteredProducts.map(p => p.id)));
      setProducts(filteredProducts);
    } catch (error) {
      console.error('Failed to fetch products:', error);
      toast.error('Gagal memuat data produk');
    } finally {
      setLoading(false);
    }
  };

  const toggleProductExpansion = (productId: string) => {
    setExpandedProducts(prev => {
      const newSet = new Set(prev);
      if (newSet.has(productId)) {
        newSet.delete(productId);
      } else {
        newSet.add(productId);
      }
      return newSet;
    });
  };

  const handleSubscribe = async (productId: string, planId: string) => {
    // TODO: Implement subscription creation via backend endpoint
    // For now, show a placeholder message
    toast.success('Permintaan langganan telah diterima. Tim kami akan menghubungi Anda.');
  };

  const formatPrice = (price: number | null, currency: string = 'IDR') => {
    if (!price) return 'Custom';
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: currency,
      minimumFractionDigits: 0,
    }).format(price);
  };

  const getPlanPrice = (plan: Plan) => {
    // Prefer monthly price, fallback to yearly, then custom
    return plan.price_monthly ?? plan.price_yearly ?? null;
  };

  const getBillingCycle = (plan: Plan) => {
    if (plan.price_monthly && plan.price_yearly) {
      return '/bulan';
    }
    return plan.price_monthly ? '/bulan' : plan.price_yearly ? '/tahun' : '';
  };

  if (loading) {
    return (
      <Container>
        <div className="flex items-center justify-center py-12">
          <Loader2 className="size-8 animate-spin mr-3" />
          <span>Memuat paket langganan...</span>
        </div>
      </Container>
    );
  }

  if (products.length === 0) {
    return (
      <Container>
        <div className="text-center py-12">
          <Package className="size-12 mx-auto mb-4 opacity-50 text-muted-foreground" />
          <h3 className="text-lg font-medium mb-2">Tidak Ada Paket Tersedia</h3>
          <p className="text-muted-foreground">
            Saat ini belum ada produk yang tersedia untuk langganan.
          </p>
        </div>
      </Container>
    );
  }

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="text-center">
            <h1 className="text-2xl font-semibold">Langganan Produk</h1>
            <p className="text-muted-foreground">
              Pilih paket langganan yang sesuai dengan kebutuhan rumah sakit
            </p>
          </div>

          {products.map((product) => {
            const isExpanded = expandedProducts.has(product.id);
            const activePlans = product.plans
              .filter(plan => plan.is_active)
              .sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0));

            return (
              <Card key={product.id} className="mb-6">
                <CardHeader className="pb-3 cursor-pointer" onClick={() => toggleProductExpansion(product.id)}>
                  <div className="flex items-center gap-4">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="p-0 h-8 w-8"
                      onClick={(e) => {
                        e.stopPropagation();
                        toggleProductExpansion(product.id);
                      }}
                    >
                      {isExpanded ? <ChevronDown className="w-5 h-5" /> : <ChevronRight className="w-5 h-5" />}
                    </Button>

                    <div className="p-2 rounded-lg bg-primary/10 text-primary">
                      <Package className="w-6 h-6" />
                    </div>

                    <div className="flex-1">
                      <CardTitle className="text-xl">{product.name}</CardTitle>
                      {product.description && (
                        <CardDescription className="mt-1">
                          {product.description}
                        </CardDescription>
                      )}
                    </div>

                    <div className="flex items-center gap-3">
                      <Badge variant="outline">{activePlans.length} paket</Badge>
                    </div>
                  </div>
                </CardHeader>

                {isExpanded && (
                  <CardContent className="pt-4">
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                      {activePlans.map((plan) => (
                        <Card key={plan.id} className="flex flex-col overflow-hidden border-2 hover:shadow-lg transition-shadow">
                          {/* Top indicator bar for recommended */}
                          {plan.is_recommended && (
                            <div className="h-1 bg-primary w-full"></div>
                          )}

                          <CardHeader className="pb-4">
                            <div className="flex items-center justify-between">
                              <div>
                                <CardTitle className="text-xl flex items-center gap-2">
                                  {plan.name}
                                  {plan.is_recommended && (
                                    <Badge className="bg-primary/10 text-primary hover:bg-primary/10 border-primary/20">
                                      Rekomendasi
                                    </Badge>
                                  )}
                                </CardTitle>
                                {plan.description && (
                                  <CardDescription className="mt-1">
                                    {plan.description}
                                  </CardDescription>
                                )}
                              </div>
                            </div>

                            <div className="mt-4 space-y-2">
                              <div className="flex items-baseline gap-1">
                                <span className="text-3xl font-bold tracking-tight">
                                  {formatPrice(plan.price_monthly, plan.currency)}
                                </span>
                                <span className="text-muted-foreground">/bulan</span>
                              </div>
                              {plan.price_yearly && plan.price_yearly > 0 && (
                                <div className="flex items-baseline gap-1">
                                  <span className="text-lg font-semibold text-muted-foreground">
                                    {formatPrice(plan.price_yearly, plan.currency)}
                                  </span>
                                  <span className="text-sm text-muted-foreground">/tahun</span>
                                  <Badge variant="outline" className="ml-1 text-[10px]">
                                    Hemat {Math.round(((plan.price_monthly! * 12 - plan.price_yearly) / (plan.price_monthly! * 12)) * 100)}%
                                  </Badge>
                                </div>
                              )}
                            </div>

                            {/* Plan stats */}
                            <div className="mt-4 grid grid-cols-2 gap-3">
                              <div className="p-2 rounded-lg bg-muted/40 border">
                                <div className="text-xs uppercase tracking-wider text-muted-foreground font-semibold">Max Users</div>
                                <div className="text-sm font-bold mt-0.5">{plan.max_users === -1 ? 'Unlimited' : plan.max_users}</div>
                              </div>
                              <div className="p-2 rounded-lg bg-muted/40 border">
                                <div className="text-xs uppercase tracking-wider text-muted-foreground font-semibold">Storage</div>
                                <div className="text-sm font-bold mt-0.5">{plan.max_storage_gb === -1 ? 'Unlimited' : `${plan.max_storage_gb} GB`}</div>
                              </div>
                            </div>
                          </CardHeader>

                          <CardContent className="flex-1 flex flex-col">
                            {/* Included Modules */}
                            <div className="mb-6">
                              <h4 className="font-semibold flex items-center gap-2 mb-3">
                                <Package className="w-4 h-4" />
                                Termasuk Module
                              </h4>
                              {(() => {
                                const modules = (plan.plan_modules && plan.plan_modules.length > 0)
                                  ? plan.plan_modules.map(pm => pm.module).filter(Boolean)
                                  : (product.modules || []);

                                if (modules.length > 0) {
                                  return (
                                    <div className="space-y-2">
                                      {modules.map((module: any) => (
                                        <div key={module.id} className="flex items-start gap-2 text-sm p-2 rounded-lg border bg-card">
                                          <Check className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                                          <div>
                                            <p className="font-medium">{module.label || module.name}</p>
                                            {module.description && (
                                              <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">
                                                {module.description}
                                              </p>
                                            )}
                                          </div>
                                        </div>
                                      ))}
                                    </div>
                                  );
                                }
                                return <p className="text-sm text-muted-foreground italic">Tidak ada module khusus</p>;
                              })()}
                            </div>

                            {/* Highlights if available */}
                            {plan.highlights && Array.isArray(plan.highlights) && plan.highlights.length > 0 && (
                              <div className="mb-6">
                                <h4 className="font-semibold flex items-center gap-2 mb-2">
                                  <Zap className="w-4 h-4" />
                                  Highlights
                                </h4>
                                <ul className="space-y-1">
                                  {plan.highlights.map((h: string, idx: number) => (
                                    <li key={idx} className="text-sm text-muted-foreground flex items-center gap-2">
                                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />
                                      {h}
                                    </li>
                                  ))}
                                </ul>
                              </div>
                            )}

                            <div className="mt-auto pt-4 border-t">
                              <Button
                                className="w-full"
                                onClick={() => handleSubscribe(product.id, plan.id)}
                                size="default"
                                variant={plan.is_recommended ? 'default' : 'outline'}
                              >
                                {plan.is_recommended ? (
                                  <>
                                    <Zap className="w-4 h-4 mr-2 fill-current" />
                                    Pilih Paket Rekomendasi
                                  </>
                                ) : (
                                  <>Pilih Paket</>
                                )}
                              </Button>
                            </div>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  </CardContent>
                )}
              </Card>
            );
          })}

          <Card className="mt-6">
            <CardHeader>
              <CardTitle>Status Langganan Saat Ini</CardTitle>
              <CardDescription>Informasi langganan aktif rumah sakit</CardDescription>
            </CardHeader>
            <CardContent>
              {user?.hospital_id ? (
                <div className="text-center py-8 text-muted-foreground">
                  <Package className="size-12 mx-auto mb-4 opacity-50" />
                  <p>Fitur tampilkan langganan aktif sedang dalam pengembangan.</p>
                  <p className="text-sm mt-2">
                    Hubungi admin untuk informasi langganan saat ini.
                  </p>
                </div>
              ) : (
                <div className="text-center py-8 text-muted-foreground">
                  <p>Data rumah sakit tidak tersedia.</p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
