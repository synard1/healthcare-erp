import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Wallet } from 'lucide-react';

export function FinanceReceivablesPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Piutang</h1>
          <p className="text-muted-foreground">Kelola piutang dan penagihan</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Daftar Piutang</CardTitle>
            <CardDescription>Tagihan yang belum tersettle</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <Wallet className="size-12 mx-auto mb-4 opacity-50" />
              <p>Modul piutang sedang dalam pengembangan</p>
              <p className="text-sm mt-2">Backend endpoint belum tersedia</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
