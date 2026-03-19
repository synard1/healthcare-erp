import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Calendar } from 'lucide-react';

export function OutpatientPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Rawat Jalan</h1>
              <p className="text-muted-foreground">Kelola janji temu dan kunjungan rawat jalan</p>
            </div>
            <Button>
              <Calendar className="size-4 mr-2" />
              Buat Janji Temu
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Jadwal Rawat Jalan</CardTitle>
              <CardDescription>Kalender kunjungan rawat jalan</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-16 text-muted-foreground">
                <Calendar className="size-12 mx-auto mb-4 opacity-50" />
                <p className="font-medium">Modul rawat jalan sedang dalam pengembangan</p>
                <p className="text-sm mt-2">Fitur booking janji temu akan tersedia soon</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
