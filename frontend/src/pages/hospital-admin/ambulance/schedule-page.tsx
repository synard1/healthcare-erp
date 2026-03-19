import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Clock } from 'lucide-react';

export function AmbulanceSchedulePage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Jadwal Jemput Ambulans</h1>
          <p className="text-muted-foreground">Kelola permintaan dan jadwal transport ambulance</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Permintaan Aktif</CardTitle>
            <CardDescription>Call ambulance yang sedang dalam proses</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <Clock className="size-12 mx-auto mb-4 opacity-50" />
              <p>Modul jadwal ambulance sedang dalam pengembangan</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
