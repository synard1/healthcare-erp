import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Stethoscope } from 'lucide-react';

export function PoliklinikPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Poliklinik</h1>
          <p className="text-muted-foreground">Manajemen poli dan jadwal dokter</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Daftar Poliklinik</CardTitle>
            <CardDescription>Jadwal dan kapasitas per poli</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <Stethoscope className="size-12 mx-auto mb-4 opacity-50" />
              <p>Modul poliklinik sedang dalam pengembangan</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
