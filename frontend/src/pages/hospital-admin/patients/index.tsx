'use client';

import { Fragment, useState } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { usePatients, useDeletePatient } from '@/lib/api/patients';
import { useAuth } from '@/auth/context/auth-context';
import type { Patient } from '@/lib/types/patient';
import { PatientDialog } from './components/patient-dialog';
import { ContentLoader } from '@/components/common/content-loader';
import { toast } from 'sonner';
import { Plus, Search, MoreHorizontal, User } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export function PatientsPage() {
  const [search, setSearch] = useState('');
  const [insuranceFilter, setInsuranceFilter] = useState<string>('all');
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);

  const { user } = useAuth();
  const navigate = useNavigate();

  const { data, isLoading, error } = usePatients({
    search: search || undefined,
    insurance_type: insuranceFilter === 'all' ? undefined : insuranceFilter,
    hospital_id: user?.hospital_id || undefined,
    is_active: true,
  });

  const deleteMutation = useDeletePatient();

  const handleDelete = async (patient: Patient) => {
    if (confirm(`Yakin ingin menghapus data pasien "${patient.full_name}"?`)) {
      try {
        await deleteMutation.mutateAsync(patient.id);
        toast.success('Data pasien berhasil dihapus');
      } catch (error) {
        toast.error('Gagal menghapus data pasien');
      }
    }
  };

  const handleViewMedicalRecord = (patientId: string) => {
    navigate(`/hospital-admin/patients/${patientId}/medical-records`);
  };

  return (
    <Fragment>
      <Container>
        <div className="grid gap-6">
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-semibold text-foreground">
                  Data Pasien
                </h1>
                <p className="text-muted-foreground">
                  Kelola data pasien rumah sakit
                </p>
              </div>
              <Button onClick={() => setIsCreateDialogOpen(true)}>
                <Plus className="size-4 mr-2" />
                Registrasi Pasien
              </Button>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Cari Pasien</CardTitle>
              <CardDescription>Cari pasien berdasarkan nama, NIK, atau nomor telepon</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="relative">
                <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
                <Input
                  placeholder="Ketik nama, NIK, atau nomor telepon..."
                  className="pl-9"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Daftar Pasien</CardTitle>
              <CardDescription>
                {data?.length || 0} pasien aktif ditemukan
              </CardDescription>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <ContentLoader />
              ) : error ? (
                <div className="text-center py-8">
                  <p className="text-red-500">Error: {error.message}</p>
                </div>
              ) : data?.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <User className="size-12 mx-auto mb-4 opacity-50" />
                  <p>Belum ada data pasien</p>
                  <p className="text-sm mt-2">Mulai dengan registrasi pasien baru</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {data?.map((patient) => (
                    <div
                      key={patient.id}
                      className="flex items-center justify-between p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                    >
                      <div className="flex items-center gap-4">
                        <div className="size-10 rounded-lg bg-primary/10 flex items-center justify-center">
                          <User className="size-5 text-primary" />
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="font-medium">{patient.full_name}</h3>
                            {patient.gender && (
                              <Badge variant="secondary">
                                {patient.gender === 'male' ? 'L' : patient.gender === 'female' ? 'P' : patient.gender}
                              </Badge>
                            )}
                            <Badge variant={patient.is_active ? "default" : "destructive"}>
                              {patient.is_active ? 'Aktif' : 'Nonaktif'}
                            </Badge>
                          </div>
                          <p className="text-sm text-muted-foreground">
                            {patient.nik && `NIK: ${patient.nik} • `}
                            {patient.phone || 'Tidak ada telepon'}
                            {patient.insurance_type && ` • Asuransi: ${patient.insurance_type}`}
                          </p>
                          {patient.blood_type && (
                            <p className="text-xs text-muted-foreground">
                              Gol. Darah: {patient.blood_type}
                            </p>
                          )}
                        </div>
                      </div>

                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="sm">
                            <MoreHorizontal className="size-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem onClick={() => {
                            setSelectedPatient(patient);
                            setIsEditDialogOpen(true);
                          }}>
                            Edit
                          </DropdownMenuItem>
                          <DropdownMenuItem onClick={() => handleViewMedicalRecord(patient.id)}>
                            RM Medis
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            onClick={() => handleDelete(patient)}
                            className="text-red-600"
                          >
                            Hapus
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </Container>

      <PatientDialog
        open={isCreateDialogOpen}
        onOpenChange={setIsCreateDialogOpen}
        mode="create"
      />

      <PatientDialog
        open={isEditDialogOpen}
        onOpenChange={setIsEditDialogOpen}
        mode="edit"
        patient={selectedPatient}
      />
    </Fragment>
  );
}
