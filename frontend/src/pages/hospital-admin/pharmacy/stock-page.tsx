import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Package } from 'lucide-react';
import { Button } from '@/components/ui/button';

export function PharmacyStockPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Stok Obat</h1>
              <p className="text-muted-foreground">Pantau stok dan tingkatkan persediaan</p>
            </div>
            <Button variant="outline">
              <Package className="size-4 mr-2" />
              Stock Opname
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Inventaris</CardTitle>
              <CardDescription>Stok setiap item farmasi</CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Nama Obat</TableHead>
                    <TableHead>Kode</TableHead>
                    <TableHead>Stok</TableHead>
                    <TableHead>Satuan</TableHead>
                    <TableHead>Kadaluarsa</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <TableRow>
                    <TableCell colSpan={6} className="text-center py-8 text-muted-foreground">
                      <div className="flex flex-col items-center">
                        <Package className="size-8 mb-2 opacity-50" />
                        <p>Belum ada data stok obat</p>
                      </div>
                    </TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
