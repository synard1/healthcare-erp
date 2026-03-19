'use client';

import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { FileText } from 'lucide-react';

export function PharmacyPrescriptionsPage() {
  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-semibold">Resep</h1>
              <p className="text-muted-foreground">Kelola resep dan validasi obat</p>
            </div>
            <Button variant="outline">
              <FileText className="size-4 mr-2" />
              Resep Baru
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Resep Aktif</CardTitle>
              <CardDescription>Resep yang menunggu dispense</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-16 text-muted-foreground">
                <FileText className="size-12 mx-auto mb-4 opacity-50" />
                <p>Belum ada resep menunggu</p>
                <p className="text-sm mt-2">Resep dari dokter akan muncul di sini</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
