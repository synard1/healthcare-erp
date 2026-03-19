import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { TestTube } from 'lucide-react';

export function LabTestsPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Pemeriksaan Lab</h1>
          <p className="text-muted-foreground">Order dan track pemeriksaan laboratorium</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Permintaan Pemeriksaan</CardTitle>
            <CardDescription>Samples dan request lab</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <TestTube className="size-12 mx-auto mb-4 opacity-50" />
              <p>Modul laboratorium sedang dalam pengembangan</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
