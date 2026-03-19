'use client';

import { Fragment, useEffect, useState, useMemo } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion';
import { toast } from 'sonner';
import { productsApi, productPlansApi, cartsApi } from '@/api/users';
import { Loader2, Package, ShoppingCart, Check, Calendar } from 'lucide-react';
import { useAuth } from '@/auth/context/auth-context';

interface ProductResponse {
  id: string;
  name: string;
  sku: string | null;
  description: string | null;
  icon: string | null;
  is_active: boolean;
  is_core: boolean;
  sort_order: number;
  price_monthly: number | null;
  price_yearly: number | null;
  currency: string;
  created_at: string;
  updated_at: string;
  modules?: any[];
}

interface PlanResponse {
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
  highlights: string[] | null;
  created_at: string;
  updated_at: string;
}

interface CartItemResponse {
  id: string;
  product_name: string;
  plan_name: string;
  unit_price: string;
  total_price: string;
}

export function ProductCatalogPage() {
  const { user } = useAuth();
  const [products, setProducts] = useState<ProductResponse[]>([]);
  const [plansMap, setPlansMap] = useState<Map<string, PlanResponse[]>>(new Map());
  const [loading, setLoading] = useState(true);
  const [addingToCart, setAddingToCart] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [cartItems, setCartItems] = useState<CartItemResponse[]>([]);

  // Fetch products, plans, and cart on mount
  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      // Fetch active products
      const productsResponse = await productsApi.list();
      const activeProducts = productsResponse.filter((p) => p.is_active);

      // Fetch plans for each product
      const plansPromises = activeProducts.map(async (product) => {
        try {
          const plans = await productPlansApi.list(product.id);
          return { productId: product.id, plans };
        } catch (err) {
          console.error(`Failed to fetch plans for product ${product.id}:`, err);
          return { productId: product.id, plans: [] as PlanResponse[] };
        }
      });

      const results = await Promise.all(plansPromises);
      const newPlansMap = new Map<string, PlanResponse[]>();
      results.forEach(({ productId, plans }) => {
        newPlansMap.set(productId, plans.filter((p) => p.is_active));
      });

      setPlansMap(newPlansMap);
      setProducts(activeProducts);

      // Fetch current cart
      if (user?.hospital_id) {
        try {
          const cart = await cartsApi.get();
          setCartItems(cart.items);
        } catch (err) {
          console.log('Cart not found or empty');
          setCartItems([]);
        }
      }
    } catch (error) {
      console.error('Failed to fetch products:', error);
      toast.error('Gagal memuat data produk');
    } finally {
      setLoading(false);
    }
  };

  // Derive categories from products or use static list
  const categories = useMemo(() => {
    const allCategories = new Set<string>();
    products.forEach((product) => {
      // Extract category from product name or description (simple heuristic)
      const category = extractCategory(product);
      if (category) allCategories.add(category);
    });
    return Array.from(allCategories).sort();
  }, [products]);

  const extractCategory = (product: ProductResponse): string | null => {
    const text = (product.name + ' ' + (product.description || '')).toLowerCase();
    const categoryMap: Record<string, string[]> = {
      'EMR': ['emr', 'electronic medical record', 'electronic health record', 'ehr'],
      'LIS': ['lis', 'laboratory', 'lab'],
      'RIS': ['ris', 'radiology', 'imaging'],
      'Pharmacy': ['pharmacy', 'pharmac', 'apotek', 'obat'],
      'Billing': ['billing', 'invoice', 'payment', 'tagihan'],
      'HRM': ['hrm', 'human resource', 'karyawan', 'staff', 'pegawai'],
      'Inventory': ['inventory', 'stock', 'persediaan'],
      'Patient': ['patient', 'pasien', 'booking'],
    };

    for (const [category, keywords] of Object.entries(categoryMap)) {
      if (keywords.some((kw) => text.includes(kw))) {
        return category;
      }
    }
    return 'Lainnya';
  };

  // Filter products by category and search
  const filteredProducts = useMemo(() => {
    return products.filter((product) => {
      const matchesCategory = selectedCategory ? extractCategory(product) === selectedCategory : true;
      const matchesSearch = searchQuery
        ? product.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
          (product.description?.toLowerCase().includes(searchQuery.toLowerCase()) ?? false)
        : true;
      return matchesCategory && matchesSearch;
    });
  }, [products, selectedCategory, searchQuery]);

  const handleAddToCart = async (productId: string, planId: string, billingCycle: 'monthly' | 'yearly') => {
    if (!user?.hospital_id) {
      toast.error('Anda harus login untuk menambahkan ke keranjang');
      return;
    }

    // Find plan to get price
    const plans = plansMap.get(productId);
    const plan = plans?.find((p) => p.id === planId);
    if (!plan) {
      toast.error('Paket tidak ditemukan');
      return;
    }

    const price = billingCycle === 'monthly' ? plan.price_monthly : plan.price_yearly;
    if (!price) {
      toast.error('Paket tidak memiliki harga yang valid');
      return;
    }

    const cartKey = `${planId}-${billingCycle}`;
    setAddingToCart(cartKey);

    try {
      await cartsApi.addItem({
        product_id: productId,
        plan_id: planId,
        billing_cycle: billingCycle,
        quantity: 1,
      });

      toast.success('Item berhasil ditambahkan ke keranjang', {
        description: `${plan.name} (${billingCycle === 'monthly' ? 'Bulanan' : 'Tahunan'})`,
      });

      // Refresh cart
      const cart = await cartsApi.get();
      setCartItems(cart.items);
    } catch (error: any) {
      console.error('Failed to add to cart:', error);
      toast.error(error.message || 'Gagal menambahkan ke keranjang');
    } finally {
      setAddingToCart(null);
    }
  };

  const formatPrice = (price: number | null, currency: string = 'IDR') => {
    if (!price) return 'Hubungi Sales';
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: currency,
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(price);
  };

  const getPlanPrice = (plan: PlanResponse, cycle: 'monthly' | 'yearly') => {
    return cycle === 'monthly' ? plan.price_monthly : plan.price_yearly;
  };

  if (loading) {
    return (
      <Container>
        <div className="flex items-center justify-center py-12">
          <Loader2 className="size-8 animate-spin mr-3" />
          <span>Memuat produk...</span>
        </div>
      </Container>
    );
  }

  if (products.length === 0) {
    return (
      <Container>
        <div className="text-center py-12">
          <Package className="size-12 mx-auto mb-4 opacity-50 text-muted-foreground" />
          <h3 className="text-lg font-medium mb-2">Tidak Ada Produk Tersedia</h3>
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
        <div className="space-y-6">
          {/* Header */}
          <div className="text-center">
            <h1 className="text-2xl font-semibold">Katalog Produk</h1>
            <p className="text-muted-foreground">
              Pilih produk dan paket yang sesuai dengan kebutuhan rumah sakit
            </p>
          </div>

          {/* Search and Filters */}
          <div className="space-y-4">
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1">
                <Input
                  placeholder="Cari produk..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="max-w-md"
                />
              </div>
              {categories.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  <Button
                    variant={selectedCategory === null ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setSelectedCategory(null)}
                  >
                    Semua
                  </Button>
                  {categories.map((category) => (
                    <Button
                      key={category}
                      variant={selectedCategory === category ? 'default' : 'outline'}
                      size="sm"
                      onClick={() => setSelectedCategory(category)}
                    >
                      {category}
                    </Button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Product Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {filteredProducts.map((product) => {
              const plans = plansMap.get(product.id) || [];
              const activePlans = plans.filter((p) => p.is_active).sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0));

              if (activePlans.length === 0) return null;

              return (
                <Card key={product.id} className="flex flex-col">
                  <CardHeader className="pb-3">
                    <div className="flex items-start gap-3">
                      <div className="p-2 rounded-lg bg-primary/10 text-primary shrink-0">
                        <Package className="w-5 h-5" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <CardTitle className="text-base line-clamp-2">{product.name}</CardTitle>
                        {product.description && (
                          <CardDescription className="line-clamp-2 mt-1">
                            {product.description}
                          </CardDescription>
                        )}
                      </div>
                    </div>
                  </CardHeader>

                  <CardContent className="flex-1 flex flex-col space-y-3">
                    {/* Price range */}
                    <div className="text-sm">
                      <span className="font-medium">
                        {formatPrice(Math.min(...activePlans.map((p) => p.price_monthly ?? p.price_yearly ?? 0)))}
                      </span>
                      <span className="text-muted-foreground"> / mulai</span>
                    </div>

                    {/* Quick add button */}
                    <div className="space-y-2">
                      {activePlans.slice(0, 2).map((plan) => {
                        const cartKey = `${plan.id}-monthly`;
                        const isAdding = addingToCart === cartKey;
                        const monthlyPrice = getPlanPrice(plan, 'monthly');
                        const yearlyPrice = getPlanPrice(plan, 'yearly');

                        return (
                          <div key={plan.id} className="space-y-1">
                            <div className="flex items-center justify-between text-xs">
                              <span className="truncate">{plan.name}</span>
                              {monthlyPrice && (
                                <Badge variant="outline" size="xs">
                                  {formatPrice(monthlyPrice)}
                                </Badge>
                              )}
                            </div>
                            <div className="flex gap-2">
                              {monthlyPrice && (
                                <Button
                                  size="sm"
                                  variant="default"
                                  className="flex-1"
                                  onClick={() => handleAddToCart(product.id, plan.id, 'monthly')}
                                  disabled={isAdding}
                                >
                                  {isAdding ? <Loader2 className="w-3 h-3 animate-spin" /> : <ShoppingCart className="w-3 h-3 mr-1" />}
                                  Bulanan
                                </Button>
                              )}
                              {yearlyPrice && (
                                <Button
                                  size="sm"
                                  variant="outline"
                                  className="flex-1"
                                  onClick={() => handleAddToCart(product.id, plan.id, 'yearly')}
                                  disabled={isAdding}
                                >
                                  {isAdding ? <Loader2 className="w-3 h-3 animate-spin" /> : <Calendar className="w-3 h-3 mr-1" />}
                                  Tahunan
                                </Button>
                              )}
                            </div>
                          </div>
                        );
                      })}

                      {activePlans.length > 2 && (
                        <Accordion type="single" collapsible className="w-full">
                          <AccordionItem value={product.id} className="border-0">
                            <AccordionTrigger className="py-2 text-sm text-primary">
                              Lihat {activePlans.length - 2} paket lainnya
                            </AccordionTrigger>
                            <AccordionContent>
                              <div className="space-y-3 pt-2">
                                {activePlans.slice(2).map((plan) => {
                                  const cartKey = `${plan.id}-monthly`;
                                  const isAdding = addingToCart === cartKey;
                                  const monthlyPrice = getPlanPrice(plan, 'monthly');
                                  const yearlyPrice = getPlanPrice(plan, 'yearly');

                                  return (
                                    <div key={plan.id} className="space-y-1 border-t pt-2 first:border-0 first:pt-0">
                                      <div className="flex items-center justify-between text-sm">
                                        <span className="font-medium">{plan.name}</span>
                                        {monthlyPrice && (
                                          <Badge variant="outline" size="xs">
                                            {formatPrice(monthlyPrice)}/bln
                                          </Badge>
                                        )}
                                      </div>
                                      {plan.description && (
                                        <p className="text-xs text-muted-foreground line-clamp-2">{plan.description}</p>
                                      )}
                                      <div className="flex gap-2">
                                        {monthlyPrice && (
                                          <Button
                                            size="sm"
                                            variant="default"
                                            className="flex-1"
                                            onClick={() => handleAddToCart(product.id, plan.id, 'monthly')}
                                            disabled={isAdding}
                                          >
                                            {isAdding ? <Loader2 className="w-3 h-3 animate-spin" /> : <ShoppingCart className="w-3 h-3 mr-1" />}
                                            Bulanan
                                          </Button>
                                        )}
                                        {yearlyPrice && (
                                          <Button
                                            size="sm"
                                            variant="outline"
                                            className="flex-1"
                                            onClick={() => handleAddToCart(product.id, plan.id, 'yearly')}
                                            disabled={isAdding}
                                          >
                                            {isAdding ? <Loader2 className="w-3 h-3 animate-spin" /> : <Calendar className="w-3 h-3 mr-1" />}
                                            Tahunan
                                          </Button>
                                        )}
                                      </div>
                                    </div>
                                  );
                                })}
                              </div>
                            </AccordionContent>
                          </AccordionItem>
                        </Accordion>
                      )}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>

          {filteredProducts.filter((p) => (plansMap.get(p.id) || []).filter((pl) => pl.is_active).length > 0).length === 0 && (
            <div className="text-center py-12">
              <Package className="size-12 mx-auto mb-4 opacity-50 text-muted-foreground" />
              <h3 className="text-lg font-medium mb-2">Tidak Ada Produk yang Cocok</h3>
              <p className="text-muted-foreground">
                Coba ubah filter atau kata kunci pencarian Anda.
              </p>
            </div>
          )}
        </div>
      </Container>
    </Fragment>
  );
}
