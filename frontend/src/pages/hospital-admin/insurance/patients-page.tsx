import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Shield } from 'lucide-react';

export function InsurancePatientsPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Pasien Asuransi</h1>
          <p className="text-muted-foreground">Verifikasi dan kelola pasien berasuransi</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Verifikasi Asuransi</CardTitle>
            <CardDescription>Check eligibility dan COB</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <Shield className="size-12 mx-auto mb-4 opacity-50" />
              <p>Modul asuransi sedang dalam pengembangan</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
