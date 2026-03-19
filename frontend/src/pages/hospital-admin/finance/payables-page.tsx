import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { CreditCard } from 'lucide-react';

export function FinancePayablesPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Hutang</h1>
          <p className="text-muted-foreground">Kelola hutang dan pembayaran vendor</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Daftar Hutang</CardTitle>
            <CardDescription>Tanggungan ke vendor dan supplier</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <CreditCard className="size-12 mx-auto mb-4 opacity-50" />
              <p>Modul hutang sedang dalam pengembangan</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
