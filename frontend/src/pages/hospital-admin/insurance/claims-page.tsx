import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { FileText } from 'lucide-react';

export function InsuranceClaimsPage() {
  return (
    <Fragment>
      <Container>
        <div>
          <h1 className="text-2xl font-semibold">Klaim Asuransi</h1>
          <p className="text-muted-foreground">Submit dan track klaim ke penyedia asuransi</p>
        </div>

        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Klaim Aktif</CardTitle>
            <CardDescription>Status pengajuan klaim ke asuransi</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-16 text-muted-foreground">
              <FileText className="size-12 mx-auto mb-4 opacity-50" />
              <p>Belum ada klaim yang diajukan</p>
              <p className="text-sm mt-2">Fitur klaim akan tersedia setelah integrasi API asuransi</p>
            </div>
          </CardContent>
        </Card>
      </Container>
    </Fragment>
  );
}
