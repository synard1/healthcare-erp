import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Activity } from 'lucide-react';

export function EmergencyStatusPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Status IGD</h1>
          <p className="text-muted-foreground">Pantau kondisi kapasitas dan kesiapan IGD</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Kapasitas IGD</CardTitle>
            <CardDescription>Status ruang tunggu dan peralatan</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <Activity className="size-12 mx-auto mb-4 opacity-50" />
              <p>Dashboard status IGD sedang dalam pengembangan</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
