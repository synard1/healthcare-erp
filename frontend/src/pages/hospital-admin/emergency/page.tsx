import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';

export function EmergencyPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">IGD</h1>
              <p className="text-muted-foreground">Kelola antrian dan layanan IGD</p>
            </div>
            <Button variant="destructive">
              <AlertCircle className="size-4 mr-2" />
              Triage Baru
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Antrian IGD</CardTitle>
              <CardDescription>Pasien menunggu di IGD</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-16 text-muted-foreground">
                <AlertCircle className="size-12 mx-auto mb-4 opacity-50" />
                <p className="font-medium">Modul IGD sedang dalam pengembangan</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
