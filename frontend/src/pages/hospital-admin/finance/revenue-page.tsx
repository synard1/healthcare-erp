import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { DollarSign, TrendingUp } from 'lucide-react';

export function FinanceRevenuePage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Pendapatan</h1>
              <p className="text-muted-foreground">Kelola dan pantau pendapatan rumah sakit</p>
            </div>
            <Button variant="outline">
              <TrendingUp className="size-4 mr-2" />
              Laporan Pendapatan
            </Button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-sm"> Hari Ini</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-green-600">Rp 0</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm"> Minggu Ini</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-blue-600">Rp 0</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm"> Bulan Ini</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-purple-600">Rp 0</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Ringkasan Pendapatan</CardTitle>
              <CardDescription>
                Perbandingan berdasarkan sumber pendapatan
              </CardDescription>
            </CardHeader>
            <CardContent className="h-64 flex items-center justify-center text-muted-foreground">
              <div className="text-center">
                <DollarSign className="size-12 mx-auto mb-4 opacity-50" />
                <p>Grafik pendapatan akan muncul di sini</p>
                <p className="text-sm mt-2">Backend endpoint belum tersedia</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
