import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Bed } from 'lucide-react';

export function InpatientPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div>
            <h1 className="text-2xl font-semibold">Rawat Inap</h1>
            <p className="text-muted-foreground">Manajemen pasien rawat inap dan ruang kamar</p>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Pasien Rawat Inap</CardTitle>
              <CardDescription>Pasien yang sedang dirawat di rumah sakit</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-16 text-muted-foreground">
                <Bed className="size-12 mx-auto mb-4 opacity-50" />
                <p className="font-medium">Modul rawat inap sedang dalam pengembangan</p>
              </div>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <CardHeader><CardTitle className="text-lg">Total Pasien</CardTitle></CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader><CardTitle className="text-lg">Kamar Tersedia</CardTitle></CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader><CardTitle className="text-lg">Rata-rata LOS</CardTitle></CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
              </CardContent>
            </Card>
          </div>
        </div>
      </Container>
    </Fragment>
  );
}
