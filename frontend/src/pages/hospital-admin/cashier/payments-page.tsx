import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Receipt } from 'lucide-react';

export function CashierPaymentsPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Pembayaran</h1>
              <p className="text-muted-foreground">Proses pembayaran tagihan pasien</p>
            </div>
            <Button>
              <Receipt className="size-4 mr-2" />
              Proses Pembayaran
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Antrian Pembayaran</CardTitle>
              <CardDescription>
                Pasien yang menunggu pembayaran
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-12 text-muted-foreground">
                <Receipt className="size-12 mx-auto mb-4 opacity-50" />
                <p>Belum ada transaksi menunggu pembayaran</p>
                <p className="text-sm mt-2">Modul kasir sedang dalam pengembangan</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
