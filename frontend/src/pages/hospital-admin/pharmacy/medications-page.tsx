import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Search } from 'lucide-react';
import { Input } from '@/components/ui/input';
import { Pill } from 'lucide-react';

export function PharmacyMedicationsPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Obat</h1>
              <p className="text-muted-foreground">Kelola katalog obat dan inventaris</p>
            </div>
            <Button>
              <Pill className="size-4 mr-2" />
              Tambah Obat
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Cari Obat</CardTitle>
              <CardDescription>Pencarian berdasarkan nama, genus, atau kategori</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="relative">
                <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
                <Input placeholder="Nama obat..." className="pl-9" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Inventaris Obat</CardTitle>
              <CardDescription>Stok tersedia dan peringkat kadaluarsa</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-16 text-muted-foreground">
                <Pill className="size-12 mx-auto mb-4 opacity-50" />
                <p>Modul farmasi sedang dalam pengembangan</p>
                <p className="text-sm mt-2">Inventory, resep, dan dispensing akan tersedia</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
