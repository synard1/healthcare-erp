import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { Calendar } from 'lucide-react';

export function ReportsMonthlyPage() {
  // Sample data - will be replaced with real API
  const dummyData = [
    { month: 'Jan', visits: 0, inpatient: 0, outpatient: 0 },
    { month: 'Feb', visits: 0, inpatient: 0, outpatient: 0 },
    { month: 'Mar', visits: 0, inpatient: 0, outpatient: 0 },
    { month: 'Apr', visits: 0, inpatient: 0, outpatient: 0 },
    { month: 'May', visits: 0, inpatient: 0, outpatient: 0 },
    { month: 'Jun', visits: 0, inpatient: 0, outpatient: 0 },
  ];

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div>
            <h1 className="text-2xl font-semibold">Laporan Bulanan</h1>
            <p className="text-muted-foreground">Analisis kinerja bulanan rumah sakit</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Total Kunjungan</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">0</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Rata-rata Harian</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">0</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Tahun Ini</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">{new Date().getFullYear()}</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Tren Kunjungan</CardTitle>
              <CardDescription>
                Perbandingan per tipo layanan
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={dummyData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="month" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="visits" fill="#8884d8" />
                    <Bar dataKey="inpatient" fill="#82ca9d" />
                    <Bar dataKey="outpatient" fill="#ffc658" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <p className="text-center text-sm text-muted-foreground mt-4">
                Data dummy - hapus dummyData dan gunakan API saat tersedia
              </p>
            </CardContent>
          </Card>
        </div>
      </Container>
    </Fragment>
  );
}
