import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { FileText } from 'lucide-react';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';

export function LabResultsPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div>
            <h1 className="text-2xl font-semibold">Hasil Lab</h1>
            <p className="text-muted-foreground">Hasil pemeriksaan laboratorium</p>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Hasil Pemeriksaan</CardTitle>
              <CardDescription>Data hasil lab yang sudah selesai</CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>No. Lab</TableHead>
                    <TableHead>Pasien</TableHead>
                    <TableHead>Pemeriksaan</TableHead>
                    <TableHead>Tanggal</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <TableRow>
                    <TableCell colSpan={5} className="text-center py-12 text-muted-foreground">
                      <FileText className="size-10 mx-auto mb-3 opacity-50" />
                      <p>Belum ada hasil lab</p>
                    </TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
