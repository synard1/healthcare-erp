'use client';

import { Fragment, useState } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useTariffs, useDeleteTariff, useToggleTariffStatus } from '@/lib/api/tariffs';
import { useAuth } from '@/auth/context/auth-context';
import type { Tariff } from '@/lib/types/tariff';
import { TariffDialog } from './components/tariff-dialog';
import { ContentLoader } from '@/components/common/content-loader';
import { toast } from 'sonner';
import { Plus, Search, MoreHorizontal, DollarSign } from 'lucide-react';

export function SettingsTariffsPage() {
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [selectedTariff, setSelectedTariff] = useState<Tariff | null>(null);
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);

  const { user } = useAuth();
  const { data, isLoading, error } = useTariffs({
    search: search || undefined,
    category: categoryFilter === 'all' ? undefined : categoryFilter,
    hospital_id: user?.hospital_id || undefined,
  });

  const deleteMutation = useDeleteTariff();
  const toggleStatusMutation = useToggleTariffStatus();

  const handleDelete = async (tariff: Tariff) => {
    if (confirm(`Yakin ingin menghapus tarif "${tariff.name}"?`)) {
      try {
        await deleteMutation.mutateAsync(tariff.id);
        toast.success('Tarif berhasil dihapus');
      } catch (error) {
        toast.error('Gagal menghapus tarif');
      }
    }
  };

  const handleToggleStatus = async (tariff: Tariff) => {
    try {
      await toggleStatusMutation.mutateAsync(tariff.id);
      toast.success('Status tarif berhasil diubah');
    } catch (error) {
      toast.error('Gagal mengubah status tarif');
    }
  };

  const getCategoryLabel = (value: string) => {
    const cat = TARIFF_CATEGORIES?.find((c) => c.value === value);
    return cat?.label || value;
  };

  // Will be replaced with useTariffCategories hook
  const TARIFF_CATEGORIES = [
    { value: 'consultation', label: 'Konsultasi' },
    { value: 'procedure', label: 'Tindakan' },
    { value: 'medication', label: 'Obat & Alkes' },
    { value: 'room', label: 'Kamar & Tindakan' },
    { value: 'lab', label: 'Laboratorium' },
    { value: 'radiology', label: 'Radiologi' },
    { value: 'surgery', label: 'Operasi' },
    { value: 'package', label: 'Paket' },
  ];

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: 'IDR',
      minimumFractionDigits: 0,
    }).format(amount);
  };

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-foreground">
                  Tarif & Harga
                </h1>
                <p className="text-muted-foreground">
                  Kelola tarif pelayanan medis
                </p>
              </div>
              <Button onClick={() => setIsCreateDialogOpen(true)}>
                <Plus className="size-4 mr-2" />
                Tambah Tarif
              </Button>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Tarif</CardTitle>
              <CardDescription>
                {data?.length || 0} tarif ditemukan
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {/* Search & Filters */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="relative">
                    <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
                    <Input
                      placeholder="Cari tarif..."
                      className="pl-9"
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                    />
                  </div>
                  <div>
                    <select
                      className="w-full p-2 border rounded-md"
                      value={categoryFilter}
                      onChange={(e) => setCategoryFilter(e.target.value)}
                    >
                      <option value="all">Semua Kategori</option>
                      {TARIFF_CATEGORIES.map((cat) => (
                        <option key={cat.value} value={cat.value}>
                          {cat.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {isLoading ? (
                  <ContentLoader />
                ) : error ? (
                  <div className="text-center py-8">
                    <p className="text-red-500">Error: {error.message}</p>
                  </div>
                ) : data?.length === 0 ? (
                  <div className="text-center py-12 text-muted-foreground">
                    <DollarSign className="size-12 mx-auto mb-4 opacity-50" />
                    <p>Belum ada tarif yang terdaftar</p>
                    <p className="text-sm mt-2">Klik "Tambah Tarif" untuk membuat tarif baru</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {data?.map((tariff) => (
                      <div
                        key={tariff.id}
                        className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                      >
                        <div className="flex items-center gap-4">
                          <div className="size-10 rounded-lg bg-primary/10 flex items-center justify-center">
                            <DollarSign className="size-5 text-primary" />
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h3 className="font-medium">{tariff.name}</h3>
                              <Badge variant="outline">{getCategoryLabel(tariff.category)}</Badge>
                              <Badge variant={tariff.is_active ? "default" : "destructive"}>
                                {tariff.is_active ? 'Aktif' : 'Nonaktif'}
                              </Badge>
                            </div>
                            <p className="text-sm text-muted-foreground">
                              Kode: {tariff.code} {tariff.room_type && `• ${tariff.room_type}`}
                            </p>
                          </div>
                        </div>

                        <div className="flex items-center gap-4">
                          <div className="text-right">
                            <p className="font-semibold">{formatCurrency(tariff.amount)}</p>
                          </div>

                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="sm">
                                <MoreHorizontal className="size-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <DropdownMenuItem onClick={() => {
                                setSelectedTariff(tariff);
                                setIsEditDialogOpen(true);
                              }}>
                                Edit
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => handleToggleStatus(tariff)}>
                                {tariff.is_active ? 'Nonaktifkan' : 'Aktifkan'}
                              </DropdownMenuItem>
                              <DropdownMenuItem
                                onClick={() => handleDelete(tariff)}
                                className="text-red-600"
                              >
                                Hapus
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>

      <TariffDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
      />

      <TariffDialog
        open={isEditDialogOpen}
        onOpenChange={setIsEditDialogOpen}
        mode="edit"
        tariff={selectedTariff}
      />
    </Fragment>
  );
}
