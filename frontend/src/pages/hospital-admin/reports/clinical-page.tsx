import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Activity, ClipboardList } from 'lucide-react';

export function ReportsClinicalPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div>
            <h1 className="text-2xl font-semibold">Laporan Klinis</h1>
            <p className="text-muted-foreground">Statistik dan laporan aspek klinis rumah sakit</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Kasus Baru</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Diagnosis Utama</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold">-</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Lab Dikirim</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Radiologi</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">-</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Statistik Klinis</CardTitle>
              <CardDescription>
                Data diagnosis, prosedur, dan Outcome
              </CardDescription>
            </CardHeader>
            <CardContent className="h-80 flex items-center justify-center text-muted-foreground">
              <div className="text-center">
                <ClipboardList className="size-12 mx-auto mb-4 opacity-50" />
                <p>Data laporan klinis belum tersedia</p>
                <p className="text-sm mt-2">Hubungi admin untuk mengaktifkan modul klinis</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
