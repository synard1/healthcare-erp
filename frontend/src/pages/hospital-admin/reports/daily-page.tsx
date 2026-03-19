import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Calendar } from 'lucide-react';
import { DatePicker } from '@/components/ui/date-picker';

export function ReportsDailyPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Laporan Harian</h1>
              <p className="text-muted-foreground">Ringkasan aktivitas harian rumah sakit</p>
            </div>
            <Button>
              <Calendar className="size-4 mr-2" />
              Pilih Tanggal
            </Button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Total Kunjungan</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
                <p className="text-sm text-muted-foreground">Data belum tersedia</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Rawat Jalan</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Rawat Inap</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">IGD</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Laporan Harian</CardTitle>
              <CardDescription>
                Detail aktivitas per units
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-12 text-muted-foreground">
                <p>Fitur laporan harian sedang dalam pengembangan</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
