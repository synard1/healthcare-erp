import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Activity } from 'lucide-react';

export function RadiologyTestsPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Pemeriksaan Radiologi</h1>
          <p className="text-muted-foreground">Order pemeriksaan radiologi dan imaging</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Request Imaging</CardTitle>
            <CardDescription>Samples dan request lab</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <Activity className="size-12 mx-auto mb-4 opacity-50" />
              <p>Modul radiologi sedang dalam pengembangan</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
