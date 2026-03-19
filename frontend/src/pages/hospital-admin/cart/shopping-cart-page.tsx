'use client';

import { Fragment, useEffect, useState, useCallback } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { toast } from 'sonner';
import { cartsApi } from '@/api/users';
import { useAuth } from '@/auth/context/auth-context';
import { Loader2, ShoppingCart, Trash2, ArrowRight, Package, Building2 } from 'lucide-react';
import { CartItemResponse, CartResponse } from '@/api/users';

export function ShoppingCartPage() {
  const { user } = useAuth();
  const [cart, setCart] = useState<CartResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [updatingItems, setUpdatingItems] = useState<Set<string>>(new Set());
  const [quantities, setQuantities] = useState<Map<string, number>>(new Map());

  useEffect(() => {
    fetchCart();
  }, []);

  const fetchCart = async () => {
    try {
      setLoading(true);
      const cartData = await cartsApi.get();
      setCart(cartData);
      // Initialize quantities map
      const qtyMap = new Map<string, number>();
      cartData.items.forEach((item) => {
        qtyMap.set(item.id, item.quantity);
      });
      setQuantities(qtyMap);
    } catch (error: any) {
      if (error.message.includes('404') || error.message.includes('Cart not found')) {
        setCart({
          id: '',
          hospital_id: user?.hospital_id || '',
          user_id: user?.id || null,
          session_token: null,
          items: [],
          total_amount: 0,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          metadata: null,
        });
      } else {
        console.error('Failed to fetch cart:', error);
        toast.error('Gagal memuat keranjang belanja');
      }
    } finally {
      setLoading(false);
    }
  };

  const updateQuantity = useCallback(
    async (itemId: string, newQuantity: number) => {
      if (newQuantity < 1) {
        await removeItem(itemId);
        return;
      }

      setUpdatingItems((prev) => new Set(prev).add(itemId));

      try {
        const updatedItem = await cartsApi.updateItem(itemId, { quantity: newQuantity });
        setCart((prev) => {
          if (!prev) return prev;
          const newItems = prev.items.map((item) => (item.id === itemId ? updatedItem : item));
          const newTotal = newItems.reduce((sum, item) => sum + parseFloat(item.total_price), 0);
          return { ...prev, items: newItems, total_amount: newTotal };
        });
        setQuantities((prev) => new Map(prev).set(itemId, newQuantity));
      } catch (error: any) {
        console.error('Failed to update quantity:', error);
        toast.error('Gagal memperbarui quantity');
        // Revert to original quantity
        setQuantities((prev) => new Map(prev));
      } finally {
        setUpdatingItems((prev) => {
          const next = new Set(prev);
          next.delete(itemId);
          return next;
        });
      }
    },
    []
  );

  const removeItem = useCallback(
    async (itemId: string) => {
      setUpdatingItems((prev) => new Set(prev).add(itemId));

      try {
        await cartsApi.removeItem(itemId);
        setCart((prev) => {
          if (!prev) return prev;
          const newItems = prev.items.filter((item) => item.id !== itemId);
          const newTotal = newItems.reduce((sum, item) => sum + parseFloat(item.total_price), 0);
          return { ...prev, items: newItems, total_amount: newTotal };
        });
        setQuantities((prev) => {
          const next = new Map(prev);
          next.delete(itemId);
          return next;
        });
        toast.success('Item dihapus dari keranjang');
      } catch (error: any) {
        console.error('Failed to remove item:', error);
        toast.error('Gagal menghapus item');
      } finally {
        setUpdatingItems((prev) => {
          const next = new Set(prev);
          next.delete(itemId);
          return next;
        });
      }
    },
    []
  );

  const handleCheckout = async () => {
    try {
      toast.info('Memproses checkout...');
      const result = await cartsApi.checkout();
      toast.success('Checkout berhasil!', {
        description: `Order: ${result.order_number} (${result.status})`,
      });
      // Refresh cart (should be empty now)
      await fetchCart();
    } catch (error: any) {
      console.error('Checkout failed:', error);
      toast.error('Gagal melakukan checkout: ' + (error.message || 'Unknown error'));
    }
  };

  const formatPrice = (priceString: string) => {
    const price = parseFloat(priceString);
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: 'IDR',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(price);
  };

  const getBillingCycleLabel = (cycle: string) => {
    switch (cycle) {
      case 'monthly':
        return 'Bulanan';
      case 'yearly':
        return 'Tahunan';
      case 'one-time':
        return 'One-time';
      default:
        return cycle;
    }
  };

  if (loading) {
    return (
      <Container>
        <div className="flex items-center justify-center py-12">
          <Loader2 className="size-8 animate-spin mr-3" />
          <span>Memuat keranjang belanja...</span>
        </div>
      </Container>
    );
  }

  const totalItems = cart?.items.reduce((sum, item) => sum + item.quantity, 0) || 0;
  const cartTotal = cart?.total_amount ? parseFloat(cart.total_amount) : 0;
  // Placeholder tax (can be implemented later)
  const tax = 0;
  const finalTotal = cartTotal + tax;

  return (
    <Fragment>
      <Container>
        <div className="space-y-6">
          {/* Header */}
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Keranjang Belanja</h1>
              <p className="text-muted-foreground">Kelola item yang akan dibeli</p>
            </div>
            {user?.hospital && (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Building2 className="w-4 h-4" />
                <span>{typeof user.hospital === 'object' ? user.hospital.name : 'Rumah Sakit'}</span>
              </div>
            )}
          </div>

          {cart?.items.length === 0 ? (
            // Empty cart state
            <Card>
              <CardContent className="py-12">
                <div className="text-center">
                  <ShoppingCart className="size-16 mx-auto mb-4 opacity-30 text-muted-foreground" />
                  <h3 className="text-lg font-medium mb-2">Keranjang Kosong</h3>
                  <p className="text-muted-foreground mb-4">
                    Anda belum menambahkan produk ke keranjang.
                  </p>
                  <Button onClick={() => (window.location.href = '/admin/products')}>
                    <Package className="w-4 h-4 mr-2" />
                    Lihat Katalog Produk
                  </Button>
                </div>
              </CardContent>
            </Card>
          ) : (
            <Fragment>
              {/* Cart Items Table */}
              <Card>
                <CardHeader>
                  <CardTitle>Item Keranjang ({totalItems} item{totalItems !== 1 ? 's' : ''})</CardTitle>
                  <CardDescription>Perbarui quantity atau hapus item yang tidak diperlukan</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Produk</TableHead>
                          <TableHead>Paket</TableHead>
                          <TableHead>Tipe Tagihan</TableHead>
                          <TableHead className="text-center">Quantity</TableHead>
                          <TableHead className="text-right">Harga Satuan</TableHead>
                          <TableHead className="text-right">Total</TableHead>
                          <TableHead className="text-right">Aksi</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {cart.items.map((item) => {
                          const isUpdating = updatingItems.has(item.id);
                          const currentQty = quantities.get(item.id) || item.quantity;

                          return (
                            <TableRow key={item.id}>
                              <TableCell className="font-medium">{item.product_name}</TableCell>
                              <TableCell>{item.plan_name}</TableCell>
                              <TableCell>
                                <Badge variant="outline">{getBillingCycleLabel(item.billing_cycle)}</Badge>
                              </TableCell>
                              <TableCell>
                                <div className="flex items-center justify-center gap-2">
                                  <Button
                                    variant="outline"
                                    size="sm"
                                    className="h-8 w-8 p-0"
                                    onClick={() => updateQuantity(item.id, currentQty - 1)}
                                    disabled={isUpdating}
                                  >
                                    -
                                  </Button>
                                  <Input
                                    type="number"
                                    min="1"
                                    value={currentQty}
                                    onChange={(e) => {
                                      const val = parseInt(e.target.value) || 1;
                                      setQuantities((prev) => new Map(prev).set(item.id, val));
                                    }}
                                    onBlur={(e) => updateQuantity(item.id, parseInt(e.target.value) || 1)}
                                    className="w-16 text-center h-8"
                                    disabled={isUpdating}
                                  />
                                  <Button
                                    variant="outline"
                                    size="sm"
                                    className="h-8 w-8 p-0"
                                    onClick={() => updateQuantity(item.id, currentQty + 1)}
                                    disabled={isUpdating}
                                  >
                                    +
                                  </Button>
                                </div>
                              </TableCell>
                              <TableCell className="text-right">{formatPrice(item.unit_price)}</TableCell>
                              <TableCell className="text-right font-medium">{formatPrice(item.total_price)}</TableCell>
                              <TableCell className="text-right">
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={() => removeItem(item.id)}
                                  disabled={isUpdating}
                                  className="text-destructive hover:text-destructive"
                                >
                                  {isUpdating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
                                  <span className="sr-only">Hapus</span>
                                </Button>
                              </TableCell>
                            </TableRow>
                          );
                        })}
                      </TableBody>
                    </Table>
                  </div>
                </CardContent>
              </Card>

              {/* Cart Summary */}
              <Card>
                <CardHeader>
                  <CardTitle>Ringkasan Belanja</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span className="text-muted-foreground">Subtotal ({totalItems} item)</span>
                      <span>{formatPrice(cartTotal.toString())}</span>
                    </div>
                    {tax > 0 && (
                      <div className="flex justify-between text-sm">
                        <span className="text-muted-foreground">Pajak</span>
                        <span>{formatPrice(tax.toString())}</span>
                      </div>
                    )}
                  </div>

                  <div className="border-t pt-4">
                    <div className="flex justify-between text-lg font-semibold">
                      <span>Total</span>
                      <span>{formatPrice(finalTotal.toString())}</span>
                    </div>
                  </div>
                </CardContent>
                <CardFooter>
                  <Button className="w-full" size="lg" onClick={handleCheckout}>
                    Lanjut ke Checkout
                    <ArrowRight className="w-4 h-4 ml-2" />
                  </Button>
                </CardFooter>
              </Card>
            </Fragment>
          )}
        </div>
      </Container>
    </Fragment>
  );
}
