import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Clock } from 'lucide-react';

export function EmergencyQueuePage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div>
            <h1 className="text-2xl font-semibold">Antrian IGD</h1>
            <p className="text-muted-foreground">Pantau antrian dan waktu tunggu di IGD</p>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Antrian Pasien</CardTitle>
              <CardDescription>Pasien yang menunggu rawat di IGD</CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>No. Antrian</TableHead>
                    <TableHead>Pasien</TableHead>
                    <TableHead>Kategori Triage</TableHead>
                    <TableHead>Masuk</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <TableRow>
                    <TableCell colSpan={5} className="text-center py-12 text-muted-foreground">
                      <Clock className="size-10 mx-auto mb-3 opacity-50" />
                      <p>Belum ada pasien di antrian IGD</p>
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
