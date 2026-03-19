import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { TrendingDown } from 'lucide-react';

export function FinanceExpensesPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Pengeluaran</h1>
              <p className="text-muted-foreground">Pantau dan catat pengeluaran operasional</p>
            </div>
            <Button>
              <TrendingDown className="size-4 mr-2" />
              Tambah Pengeluaran
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Pengeluaran</CardTitle>
              <CardDescription>
                History pengeluaran bulan ini
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-12 text-muted-foreground">
                <TrendingDown className="size-12 mx-auto mb-4 opacity-50" />
                <p>Belum ada data pengeluaran</p>
                <p className="text-sm mt-2">Mulai dengan menambahkan catatan pengeluaran</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
