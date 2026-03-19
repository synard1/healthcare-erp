'use client';

import * as React from 'react';
import { Fragment, useState, useEffect, useMemo } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { ContentLoader } from '@/components/common/content-loader';
import { ordersApi, invoicesApi } from '@/api/users';
import { useAuth } from '@/auth/context/auth-context';
import { toast } from 'sonner';
import { Download, Eye, Package } from 'lucide-react';

interface OrderItem {
  id: string;
  product_id: string;
  plan_id: string;
  quantity: number;
  billing_cycle: string;
  unit_price: string;
  total_price: string;
  product_name?: string;
  plan_name?: string;
}

interface Order {
  id: string;
  hospital_id: string;
  order_number: string;
  status: string;
  total_amount: string;
  currency: string;
  billing_cycle?: string;
  ordered_by?: string;
  approved_by?: string;
  approved_at?: string;
  invoice_sent_at?: string;
  payment_received_at?: string;
  completed_at?: string;
  cancelled_by?: string;
  cancelled_at?: string;
  cancellation_reason?: string;
  created_at: string;
  updated_at: string;
  items: OrderItem[];
  is_escalated?: boolean;
}

const STATUS_OPTIONS = [
  { value: '', label: 'Semua Status' },
  { value: 'pending_approval', label: 'Menunggu Persetujuan' },
  { value: 'approved', label: 'Disetujui' },
  { value: 'invoice_sent', label: 'Invoice Dikirim' },
  { value: 'payment_received', label: 'Pembayaran Diterima' },
  { value: 'completed', label: 'Selesai' },
  { value: 'rejected', label: 'Ditolak' },
  { value: 'cancelled', label: 'Dibatalkan' },
];

function getStatusBadgeVariant(status: string): 'default' | 'secondary' | 'destructive' | 'outline' {
  switch (status) {
    case 'pending_approval':
      return 'outline';
    case 'approved':
      return 'default';
    case 'invoice_sent':
      return 'secondary';
    case 'payment_received':
      return 'default';
    case 'completed':
      return 'default';
    case 'rejected':
      return 'destructive';
    case 'cancelled':
      return 'secondary';
    default:
      return 'outline';
  }
}

function formatDate(dateString: string | null | undefined): string {
  if (!dateString) return '-';
  return new Date(dateString).toLocaleDateString('id-ID', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function formatCurrency(amount: string, currency: string = 'IDR'): string {
  const num = parseFloat(amount);
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: currency,
    minimumFractionDigits: 0,
  }).format(num);
}

// Skeleton loader for table rows
function TableRowSkeleton() {
  return (
    <TableRow>
      {Array.from({ length: 5 }).map((_, i) => (
        <TableCell key={i}>
          <div className="h-4 bg-muted/50 rounded animate-pulse" />
        </TableCell>
      ))}
    </TableRow>
  );
}

export function OrderHistoryPage() {
  const { user } = useAuth();
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedStatus, setSelectedStatus] = useState<string>('');
  const [selectedOrder, setSelectedOrder] = useState<Order | null>(null);
  const [downloadingInvoice, setDownloadingInvoice] = useState<string | null>(null);
  const [hasInvoice, setHasInvoice] = useState<Record<string, boolean>>({});

  const fetchOrders = async (statusFilter?: string) => {
    try {
      setLoading(true);
      if (!user?.hospital_id) {
        setLoading(false);
        return;
      }

      const response = await ordersApi.list(user.hospital_id, statusFilter || undefined);
      setOrders(response.data || []);
    } catch (error) {
      console.error('Failed to fetch orders:', error);
      toast.error('Gagal memuat data pesanan');
    } finally {
      setLoading(false);
    }
  };

  // Check which orders have invoices
  const checkInvoices = async (orderIds: string[]) => {
    const invoiceMap: Record<string, boolean> = {};
    await Promise.all(
      orderIds.map(async (orderId) => {
        try {
          const invoice = await invoicesApi.get(orderId);
          invoiceMap[orderId] = !!invoice;
        } catch {
          invoiceMap[orderId] = false;
        }
      })
    );
    setHasInvoice(invoiceMap);
  };

  useEffect(() => {
    fetchOrders(selectedStatus);
  }, [user?.hospital_id, selectedStatus]);

  useEffect(() => {
    if (orders.length > 0) {
      checkInvoices(orders.map(o => o.id));
    }
  }, [orders]);

  const handleDownloadInvoice = async (orderId: string) => {
    try {
      setDownloadingInvoice(orderId);
      // For now, we'll show a toast since download endpoint might need auth
      // In production, this would download the PDF
      toast.info('Fitur download invoice akan segera tersedia');
    } catch (error) {
      console.error('Failed to download invoice:', error);
      toast.error('Gagal mengunduh invoice');
    } finally {
      setDownloadingInvoice(null);
    }
  };

  const handleStatusChange = (status: string) => {
    setSelectedStatus(status);
  };

  const selectedOrderHasInvoice = selectedOrder ? hasInvoice[selectedOrder.id] : false;

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-semibold">Riwayat Pesanan</h1>
              <p className="text-muted-foreground">Lihat dan kelola pesanan rumah sakit</p>
            </div>
          </div>

          <Card>
            <CardHeader>
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                <CardTitle className="text-lg">Filter Pesanan</CardTitle>
                <div className="flex items-center gap-2">
                  <Select value={selectedStatus} onValueChange={handleStatusChange}>
                    <SelectTrigger className="w-full sm:w-[220px]">
                      <SelectValue placeholder="Pilih status" />
                    </SelectTrigger>
                    <SelectContent>
                      {STATUS_OPTIONS.map((option) => (
                        <SelectItem key={option.value} value={option.value}>
                          {option.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setSelectedStatus('')}
                    disabled={!selectedStatus}
                  >
                    Reset
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="space-y-2">
                  {Array.from({ length: 5 }).map((_, i) => (
                    <TableRowSkeleton key={i} />
                  ))}
                </div>
              ) : orders.length === 0 ? (
                <div className="text-center py-12">
                  <Package className="size-12 mx-auto mb-4 opacity-50 text-muted-foreground" />
                  <h3 className="text-lg font-medium mb-2">Tidak Ada Pesanan</h3>
                  <p className="text-muted-foreground">
                    {selectedStatus
                      ? 'Tidak ada pesanan dengan status tersebut.'
                      : 'Belum ada pesanan yang dibuat.'}
                  </p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>No. Pesanan</TableHead>
                        <TableHead>Tanggal</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Total</TableHead>
                        <TableHead className="text-right">Aksi</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {orders.map((order) => (
                        <TableRow key={order.id}>
                          <TableCell className="font-mono text-sm">{order.order_number}</TableCell>
                          <TableCell>{formatDate(order.created_at)}</TableCell>
                          <TableCell>
                            <Badge variant={getStatusBadgeVariant(order.status)}>
                              {STATUS_OPTIONS.find(opt => opt.value === order.status)?.label || order.status}
                            </Badge>
                          </TableCell>
                          <TableCell className="font-medium">
                            {formatCurrency(order.total_amount, order.currency)}
                          </TableCell>
                          <TableCell className="text-right">
                            <div className="flex justify-end gap-2">
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => setSelectedOrder(order)}
                                title="Lihat Detail"
                              >
                                <Eye className="size-4" />
                              </Button>
                              {hasInvoice[order.id] && (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => handleDownloadInvoice(order.id)}
                                  disabled={downloadingInvoice === order.id}
                                  title="Download Invoice"
                                >
                                  <Download className="size-4" />
                                </Button>
                              )}
                            </div>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </Container>

      {/* Order Detail Dialog */}
      <Dialog open={!!selectedOrder} onOpenChange={(open) => !open && setSelectedOrder(null)}>
        {selectedOrder && (
          <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Detail Pesanan {selectedOrder.order_number}</DialogTitle>
              <DialogDescription>
                Informasi lengkap regarding pesanan ini
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-6">
              {/* Order Summary */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <p className="text-sm font-medium text-muted-foreground mb-1">Status</p>
                  <Badge variant={getStatusBadgeVariant(selectedOrder.status)}>
                    {STATUS_OPTIONS.find(opt => opt.value === selectedOrder.status)?.label || selectedOrder.status}
                  </Badge>
                </div>
                <div>
                  <p className="text-sm font-medium text-muted-foreground mb-1">Total Amount</p>
                  <p className="text-lg font-bold">
                    {formatCurrency(selectedOrder.total_amount, selectedOrder.currency)}
                  </p>
                </div>
                <div>
                  <p className="text-sm font-medium text-muted-foreground mb-1">Tanggal Pesan</p>
                  <p className="text-sm">{formatDate(selectedOrder.created_at)}</p>
                </div>
              </div>

              {/* Timeline */}
              <div className="border-t pt-4">
                <h4 className="font-semibold mb-3">Timeline</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                  {selectedOrder.approved_at && (
                    <div>
                      <p className="text-muted-foreground">Disetujui pada:</p>
                      <p className="font-medium">{formatDate(selectedOrder.approved_at)}</p>
                    </div>
                  )}
                  {selectedOrder.invoice_sent_at && (
                    <div>
                      <p className="text-muted-foreground">Invoice Dikirim:</p>
                      <p className="font-medium">{formatDate(selectedOrder.invoice_sent_at)}</p>
                    </div>
                  )}
                  {selectedOrder.payment_received_at && (
                    <div>
                      <p className="text-muted-foreground">Pembayaran Diterima:</p>
                      <p className="font-medium">{formatDate(selectedOrder.payment_received_at)}</p>
                    </div>
                  )}
                  {selectedOrder.completed_at && (
                    <div>
                      <p className="text-muted-foreground">Diselesaikan:</p>
                      <p className="font-medium">{formatDate(selectedOrder.completed_at)}</p>
                    </div>
                  )}
                  {selectedOrder.cancelled_at && (
                    <div>
                      <p className="text-muted-foreground">Dibatalkan:</p>
                      <p className="font-medium">{formatDate(selectedOrder.cancelled_at)}</p>
                      {selectedOrder.cancellation_reason && (
                        <p className="text-sm text-muted-foreground mt-1">
                          Alasan: {selectedOrder.cancellation_reason}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              </div>

              {/* Items */}
              <div className="border-t pt-4">
                <h4 className="font-semibold mb-3">Item Pesanan</h4>
                {selectedOrder.items && selectedOrder.items.length > 0 ? (
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Produk</TableHead>
                          <TableHead>Plan</TableHead>
                          <TableHead className="text-center">Qty</TableHead>
                          <TableHead>Harga Satuan</TableHead>
                          <TableHead className="text-right">Total</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {selectedOrder.items.map((item) => (
                          <TableRow key={item.id}>
                            <TableCell>{item.product_name || 'Unknown Product'}</TableCell>
                            <TableCell>{item.plan_name || 'Unknown Plan'}</TableCell>
                            <TableCell className="text-center">{item.quantity}</TableCell>
                            <TableCell>{formatCurrency(item.unit_price, selectedOrder.currency)}</TableCell>
                            <TableCell className="text-right font-medium">
                              {formatCurrency(item.total_price, selectedOrder.currency)}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                ) : (
                  <p className="text-muted-foreground italic">Tidak ada item dalam pesanan ini.</p>
                )}
              </div>

              {/* Invoice */}
              {hasInvoice[selectedOrder.id] && (
                <div className="border-t pt-4">
                  <h4 className="font-semibold mb-3">Invoice</h4>
                  <div className="flex items-center justify-between p-3 bg-muted/40 rounded-lg">
                    <div>
                      <p className="text-sm font-medium">Invoice Tersedia</p>
                      <p className="text-xs text-muted-foreground">Download PDF invoice untuk pesanan ini</p>
                    </div>
                    <Button
                      size="sm"
                      onClick={() => handleDownloadInvoice(selectedOrder.id)}
                      disabled={downloadingInvoice === selectedOrder.id}
                    >
                      <Download className="size-4 mr-2" />
                      {downloadingInvoice === selectedOrder.id ? 'Mengunduh...' : 'Download'}
                    </Button>
                  </div>
                </div>
              )}
            </div>

            <DialogFooter>
              <Button variant="outline" onClick={() => setSelectedOrder(null)}>
                Tutup
              </Button>
            </DialogFooter>
          </DialogContent>
        )}
      </Dialog>
    </Fragment>
  );
}
