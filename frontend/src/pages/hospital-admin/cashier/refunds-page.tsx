import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { RotateCcw } from 'lucide-react';

export function CashierRefundsPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Refund</h1>
          <p className="text-muted-foreground">Kelola permintaan refund dan pengembalian dana</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Permintaan Refund</CardTitle>
            <CardDescription>History dan permintaan pengembalian dana</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <RotateCcw className="size-12 mx-auto mb-4 opacity-50" />
              <p>Modul refund sedang dalam pengembangan</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
