import { Fragment, useEffect, useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Container } from '@/components/common/container';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/auth/context/auth-context';
import { toast } from 'sonner';
import { apiClient } from '@/lib/api/client';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { InfoIcon } from 'lucide-react';

export function SettingsHospitalPage() {
  const { user } = useAuth();
  const [hospitalData, setHospitalData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchHospitalData = async () => {
      setLoading(true);
      try {
        // Hospital admin should have hospital_id, superadmin may not
        if (!user?.hospital_id && !user?.is_admin) {
          setLoading(false);
          return;
        }

        // If user has hospital_id, fetch that specific hospital
        if (user?.hospital_id) {
          const response = await apiClient.get(`/tenants/${user.hospital_id}`);
          setHospitalData(response.data);
        } else if (user?.is_admin) {
          // Superadmin: fetch all hospitals or show selection (for now, just show first)
          const response = await apiClient.get(`/tenants?limit=1`);
          if (response.data.items && response.data.items.length > 0) {
            setHospitalData(response.data.items[0]);
          }
        }
      } catch (error) {
        console.error('Failed to fetch hospital data:', error);
        toast.error('Gagal memuat data rumah sakit');
      } finally {
        setLoading(false);
      }
    };
    fetchHospitalData();
  }, [user]);

  if (loading) {
    return (
      <Container>
        <div className="text-center py-8">Memuat data...</div>
      </Container>
    );
  }

  if (!hospitalData) {
    return (
      <Container>
        <div className="text-center py-8 text-muted-foreground">
          <p>Data rumah sakit tidak ditemukan.</p>
          {user?.is_admin && (
            <p className="text-sm mt-2">
              Sebagai superadmin, Anda dapat mengelola rumah sakit dari halaman manajemen.
            </p>
          )}
        </div>
      </Container>
    );
  }

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    const payload = {
      name: formData.get('name'),
      code: formData.get('code'),
      address: formData.get('address'),
      city: formData.get('city'),
      province: formData.get('province'),
      phone: formData.get('phone'),
      email: formData.get('email'),
      website: formData.get('website'),
      bed_capacity: formData.get('bed_capacity') ? parseInt(formData.get('bed_capacity') as string) : null,
      bed_occupied: formData.get('bed_occupied') ? parseInt(formData.get('bed_occupied') as string) : null,
      accreditation: formData.get('accreditation'),
      tenant_type: formData.get('tenant_type'),
    };

    try {
      await apiClient.patch(`/tenants/${hospitalData.id}`, payload);
      toast.success('Pengaturan berhasil disimpan');
    } catch (error) {
      toast.error('Gagal menyimpan perubahan');
    }
  };

  return (
    <Container>
      <div className="grid gap-6">
        <div>
          <h1 className="text-2xl font-semibold">Pengaturan Rumah Sakit</h1>
          <p className="text-muted-foreground">Kelola informasi profil rumah sakit</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Profil Rumah Sakit</CardTitle>
            <CardDescription>
              Perbarui informasi dasar rumah sakit
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Nama RS *</label>
                  <input
                    name="name"
                    defaultValue={hospitalData.name}
                    className="w-full p-2 border rounded"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Kode RS *</label>
                  <input
                    name="code"
                    defaultValue={hospitalData.code}
                    className="w-full p-2 border rounded"
                    required
                  />
                </div>
                <div className="md:col-span-2">
                  <label className="block text-sm font-medium mb-1">Alamat</label>
                  <textarea
                    name="address"
                    defaultValue={hospitalData.address || ''}
                    className="w-full p-2 border rounded"
                    rows={3}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Kota</label>
                  <input
                    name="city"
                    defaultValue={hospitalData.city || ''}
                    className="w-full p-2 border rounded"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Provinsi</label>
                  <input
                    name="province"
                    defaultValue={hospitalData.province || ''}
                    className="w-full p-2 border rounded"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Telepon</label>
                  <input
                    name="phone"
                    defaultValue={hospitalData.phone || ''}
                    className="w-full p-2 border rounded"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Email</label>
                  <input
                    name="email"
                    type="email"
                    defaultValue={hospitalData.email || ''}
                    className="w-full p-2 border rounded"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Website</label>
                  <input
                    name="website"
                    type="url"
                    defaultValue={hospitalData.website || ''}
                    className="w-full p-2 border rounded"
                  />
                </div>
              </div>
              <div className="flex justify-end">
                <Button type="submit">Simpan Perubahan</Button>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Informasi Medis</CardTitle>
            <CardDescription>
              Data kapasitas dan akreditasi
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1">Kapasitas TT</label>
                <input
                  name="bed_capacity"
                  type="number"
                  defaultValue={hospitalData.bed_capacity || ''}
                  className="w-full p-2 border rounded"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">TT Terisi</label>
                <input
                  name="bed_occupied"
                  type="number"
                  defaultValue={hospitalData.bed_occupied || ''}
                  className="w-full p-2 border rounded"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Akreditasi</label>
                <input
                  name="accreditation"
                  defaultValue={hospitalData.accreditation || ''}
                  className="w-full p-2 border rounded"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Tenant Type</label>
                <input
                  name="tenant_type"
                  defaultValue={hospitalData.tenant_type || ''}
                  className="w-full p-2 border rounded"
                />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </Container>
  );
}
