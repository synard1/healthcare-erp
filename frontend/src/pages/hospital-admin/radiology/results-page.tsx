import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { FileText } from 'lucide-react';

export function RadiologyResultsPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Hasil Radiologi</h1>
          <p className="text-muted-foreground">Hasil imaging dan radiologi</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Hasil Pemeriksaan</CardTitle>
            <CardDescription>Gambar dan interpretasi radiologi</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <FileText className="size-12 mx-auto mb-4 opacity-50" />
              <p>Modul hasil radiologi sedang dalam pengembangan</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
