import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { FileText } from 'lucide-react';

export function MedicalRecordsPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Rekam Medis</h1>
              <p className="text-muted-foreground">Lihat dan kelola rekam medis pasien</p>
            </div>
            <Button variant="outline">
              <FileText className="size-4 mr-2" />
              Cari Rekam Medis
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Rekam Medis Elektronik</CardTitle>
              <CardDescription>
                Histori medis pasien berdasarkan nomor rekam medis
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-16 text-muted-foreground">
                <FileText className="size-12 mx-auto mb-4 opacity-50" />
                <p className="font-medium">Modul rekam medis sedang dalam pengembangan</p>
                <p className="text-sm mt-2">Sementara data dapat diakses melalui dashboard pasien</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
