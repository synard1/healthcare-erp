import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Truck } from 'lucide-react';

export function AmbulanceFleetPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Armada Ambulans</h1>
              <p className="text-muted-foreground">Kelola armada ambulance rumah sakit</p>
            </div>
            <Button>
              <Truck className="size-4 mr-2" />
              Tambah Kendaraan
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Kendaraan</CardTitle>
              <CardDescription>Status dan informasi armada</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-16 text-muted-foreground">
                <Truck className="size-12 mx-auto mb-4 opacity-50" />
                <p>Modul ambulans sedang dalam pengembangan</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
