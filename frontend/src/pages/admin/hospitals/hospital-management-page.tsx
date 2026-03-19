'use client';

import React, { useState, useMemo } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Switch } from '@/components/ui/switch';
import { useHospitals, useCreateHospital, useUpdateHospital, useDeleteHospital, useToggleHospitalStatus, useSetPrimaryHospital, useTenantTypes, useProvinces } from '@/lib/api/hospitals';
import { useAuth } from '@/auth/context/auth-context';
import { PermissionGuard } from '@/components/auth/PermissionGuard';
import { Loader2, Plus, Edit, Trash2, Check, X, Building2 } from 'lucide-react';
import { toast } from 'sonner';

export function HospitalManagementPage() {
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const [limit, setLimit] = useState(10);
  const [search, setSearch] = useState('');
  const [isActiveFilter, setIsActiveFilter] = useState<boolean | undefined>(undefined);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedHospital, setSelectedHospital] = useState<any>(null);
  const [toggleDialogOpen, setToggleDialogOpen] = useState(false);
  const [toggleAction, setToggleAction] = useState<{ id: string; action: 'activate' | 'deactivate' | 'setPrimary' } | null>(null);

  // Queries
  const { data: hospitalsData, isLoading: isLoadingHospitals } = useHospitals({
    skip: (page - 1) * limit,
    limit,
    search: search || undefined,
    is_active: isActiveFilter,
  });
  const { data: provinces } = useProvinces();
  const { data: tenantTypes } = useTenantTypes();

  // Mutations
  const createMutation = useCreateHospital();
  const updateMutation = useUpdateHospital();
  const deleteMutation = useDeleteHospital();
  const toggleMutation = useToggleHospitalStatus();
  const setPrimaryMutation = useSetPrimaryHospital();

  // Form state for create/edit
  const [formData, setFormData] = useState({
    name: '',
    code: '',
    description: '',
    address: '',
    city: '',
    province: '',
    postal_code: '',
    country: 'Indonesia',
    phone: '',
    email: '',
    website: '',
    tenant_type: '' as any,
    bed_capacity: 0,
    accreditation: '',
    timezone: 'Asia/Jakarta',
    is_active: true,
    is_primary: false,
  });

  // Check if user is superadmin
  const isSuperadmin = useMemo(() => {
    return user?.role_names?.includes('superadmin') || user?.is_admin === true;
  }, [user]);

  const totalItems = hospitalsData?.total || 0;
  const totalPages = Math.ceil(totalItems / limit);

  // Reset to page 1 when search changes
  const handleSearch = (value: string) => {
    setSearch(value);
    setPage(1);
  };

  // Open edit dialog
  const handleEdit = (hospital: any) => {
    setSelectedHospital(hospital);
    setFormData({
      name: hospital.name || '',
      code: hospital.code || '',
      description: hospital.description || '',
      address: hospital.address || '',
      city: hospital.city || '',
      province: hospital.province || '',
      postal_code: hospital.postal_code || '',
      country: hospital.country || 'Indonesia',
      phone: hospital.phone || '',
      email: hospital.email || '',
      website: hospital.website || '',
      tenant_type: hospital.tenant_type || '',
      bed_capacity: hospital.bed_capacity || 0,
      accreditation: hospital.accreditation || '',
      timezone: hospital.timezone || 'Asia/Jakarta',
      is_active: hospital.is_active || false,
      is_primary: hospital.is_primary || false,
    });
    setEditDialogOpen(true);
  };

  // Handle create
  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await createMutation.mutateAsync(formData);
      toast.success('Hospital created successfully');
      setCreateDialogOpen(false);
      resetForm();
    } catch (error: any) {
      toast.error(`Failed to create hospital: ${error?.response?.data?.detail || error.message}`);
    }
  };

  // Handle update
  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedHospital) return;
    try {
      await updateMutation.mutateAsync({ id: selectedHospital.id, data: formData });
      toast.success('Hospital updated successfully');
      setEditDialogOpen(false);
      setSelectedHospital(null);
      resetForm();
    } catch (error: any) {
      toast.error(`Failed to update hospital: ${error?.response?.data?.detail || error.message}`);
    }
  };

  // Handle delete
  const handleDelete = async () => {
    if (!selectedHospital) return;
    try {
      await deleteMutation.mutateAsync(selectedHospital.id);
      toast.success('Hospital deleted successfully');
      setDeleteDialogOpen(false);
      setSelectedHospital(null);
    } catch (error: any) {
      toast.error(`Failed to delete hospital: ${error?.response?.data?.detail || error.message}`);
    }
  };

  // Handle toggle status
  const handleToggleStatus = async (id: string, currentStatus: boolean) => {
    setToggleAction({ id, action: currentStatus ? 'deactivate' : 'activate' });
    setToggleDialogOpen(true);
  };

  const confirmToggle = async () => {
    if (!toggleAction) return;
    try {
      await toggleMutation.mutateAsync(toggleAction.id);
      toast.success(`Hospital ${toggleAction.action === 'activate' ? 'activated' : 'deactivated'} successfully`);
      setToggleDialogOpen(false);
      setToggleAction(null);
    } catch (error: any) {
      toast.error(`Failed to ${toggleAction.action} hospital: ${error?.response?.data?.detail || error.message}`);
    }
  };

  // Handle set primary
  const handleSetPrimary = async (id: string) => {
    setToggleAction({ id, action: 'setPrimary' });
    setToggleDialogOpen(true);
  };

  const confirmSetPrimary = async () => {
    if (!toggleAction) return;
    try {
      await setPrimaryMutation.mutateAsync(toggleAction.id);
      toast.success('Primary hospital updated successfully');
      setToggleDialogOpen(false);
      setToggleAction(null);
    } catch (error: any) {
      toast.error(`Failed to set primary hospital: ${error?.response?.data?.detail || error.message}`);
    }
  };

  const confirmAction = () => {
    if (toggleAction?.action === 'setPrimary') {
      confirmSetPrimary();
    } else {
      confirmToggle();
    }
  };

  // Reset form
  const resetForm = () => {
    setFormData({
      name: '',
      code: '',
      description: '',
      address: '',
      city: '',
      province: '',
      postal_code: '',
      country: 'Indonesia',
      phone: '',
      email: '',
      website: '',
      tenant_type: '',
      bed_capacity: 0,
      accreditation: '',
      timezone: 'Asia/Jakarta',
      is_active: true,
      is_primary: false,
    });
  };

  // Hospitals list
  const hospitals = hospitalsData?.items || [];

  if (!isSuperadmin) {
    return (
      <Container>
        <Card>
          <CardContent className="py-16">
            <div className="text-center">
              <h3 className="mt-4 text-lg font-medium">Access Denied</h3>
              <p className="text-sm text-muted-foreground">
                Only superadmin users can access this page.
              </p>
            </div>
          </CardContent>
        </Card>
      </Container>
    );
  }

  return (
    <PermissionGuard permission="tenants:tenants:read">
      <Container>
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Building2 className="h-5 w-5" />
                    Hospital Management
                  </CardTitle>
                  <CardDescription>
                    Manage hospitals and tenant organizations. Create, edit, and configure hospital details.
                  </CardDescription>
                </div>
                <Button onClick={() => setCreateDialogOpen(true)}>
                  <Plus className="h-4 w-4 mr-2" />
                  Add Hospital
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {/* Search and Filters */}
              <div className="flex gap-4 mb-6">
                <div className="flex-1">
                  <Input
                    placeholder="Search hospitals by name, code, city..."
                    value={search}
                    onChange={(e) => handleSearch(e.target.value)}
                    className="max-w-sm"
                  />
                </div>
                <div className="flex items-center gap-2">
                  <label className="text-sm font-medium">Active:</label>
                  <select
                    value={isActiveFilter === undefined ? '' : isActiveFilter.toString()}
                    onChange={(e) => {
                      setIsActiveFilter(
                        e.target.value === '' ? undefined : e.target.value === 'true'
                      );
                      setPage(1);
                    }}
                    className="border rounded px-3 py-2 text-sm"
                  >
                    <option value="">All</option>
                    <option value="true">Active</option>
                    <option value="false">Inactive</option>
                  </select>
                </div>
              </div>

              {/* Loading State */}
              {isLoadingHospitals ? (
                <div className="flex justify-center items-center py-8">
                  <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
              ) : hospitals.length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  No hospitals found. Create your first hospital to get started.
                </div>
              ) : (
                <>
                  {/* Table */}
                  <div className="border rounded-lg overflow-hidden">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Name</TableHead>
                          <TableHead>Code</TableHead>
                          <TableHead>City</TableHead>
                          <TableHead>Province</TableHead>
                          <TableHead>Type</TableHead>
                          <TableHead>Status</TableHead>
                          <TableHead>Primary</TableHead>
                          <TableHead className="text-right">Actions</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {hospitals.map((hospital: any) => (
                          <TableRow key={hospital.id}>
                            <TableCell className="font-medium">{hospital.name}</TableCell>
                            <TableCell>
                              <code className="px-2 py-1 bg-muted text-xs rounded">{hospital.code}</code>
                            </TableCell>
                            <TableCell>{hospital.city || '-'}</TableCell>
                            <TableCell>{hospital.province || '-'}</TableCell>
                            <TableCell>{hospital.tenant_type || '-'}</TableCell>
                            <TableCell>
                              <Badge variant={hospital.is_active ? 'default' : 'secondary'}>
                                {hospital.is_active ? 'Active' : 'Inactive'}
                              </Badge>
                            </TableCell>
                            <TableCell>
                              {hospital.is_primary ? (
                                <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">
                                  <Check className="h-3 w-3 mr-1" />
                                  Primary
                                </Badge>
                              ) : (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={() => handleSetPrimary(hospital.id)}
                                  title="Set as primary"
                                >
                                  <Building2 className="h-4 w-4" />
                                </Button>
                              )}
                            </TableCell>
                            <TableCell className="text-right">
                              <div className="flex justify-end gap-2">
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  onClick={() => handleEdit(hospital)}
                                  title="Edit"
                                >
                                  <Edit className="h-4 w-4" />
                                </Button>
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  onClick={() => handleToggleStatus(hospital.id, hospital.is_active)}
                                  title={hospital.is_active ? 'Deactivate' : 'Activate'}
                                >
                                  {hospital.is_active ? (
                                    <X className="h-4 w-4 text-orange-500" />
                                  ) : (
                                    <Check className="h-4 w-4 text-green-500" />
                                  )}
                                </Button>
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  onClick={() => {
                                    setSelectedHospital(hospital);
                                    setDeleteDialogOpen(true);
                                  }}
                                  title="Delete"
                                >
                                  <Trash2 className="h-4 w-4 text-red-500" />
                                </Button>
                              </div>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>

                  {/* Pagination */}
                  {totalPages > 1 && (
                    <div className="flex items-center justify-between mt-4">
                      <div className="text-sm text-muted-foreground">
                        Showing {((page - 1) * limit) + 1} to {Math.min(page * limit, totalItems)} of {totalItems} hospitals
                      </div>
                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setPage(p => Math.max(1, p - 1))}
                          disabled={page === 1}
                        >
                          Previous
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                          disabled={page === totalPages}
                        >
                          Next
                        </Button>
                      </div>
                    </div>
                  )}
                </>
              )}
            </CardContent>
          </Card>
        </div>
      </Container>

      {/* Create Hospital Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Create New Hospital</DialogTitle>
            <DialogDescription>
              Enter the details for the new hospital or tenant organization.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleCreate}>
            <div className="grid grid-cols-2 gap-4 py-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Name *</label>
                <Input
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Code *</label>
                <Input
                  value={formData.code}
                  onChange={(e) => setFormData({ ...formData, code: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Email</label>
                <Input
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Phone</label>
                <Input
                  value={formData.phone}
                  onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Address</label>
                <Input
                  value={formData.address}
                  onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">City</label>
                <Input
                  value={formData.city}
                  onChange={(e) => setFormData({ ...formData, city: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Province</label>
                <select
                  value={formData.province}
                  onChange={(e) => setFormData({ ...formData, province: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="">Select province</option>
                  {provinces?.map((p: any) => (
                    <option key={p.value} value={p.value}>{p.label}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Postal Code</label>
                <Input
                  value={formData.postal_code}
                  onChange={(e) => setFormData({ ...formData, postal_code: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Country</label>
                <Input
                  value={formData.country}
                  onChange={(e) => setFormData({ ...formData, country: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Tenant Type</label>
                <select
                  value={formData.tenant_type}
                  onChange={(e) => setFormData({ ...formData, tenant_type: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="">Select type</option>
                  {tenantTypes?.map((type: any) => (
                    <option key={type.value} value={type.value}>{type.label}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Timezone</label>
                <select
                  value={formData.timezone}
                  onChange={(e) => setFormData({ ...formData, timezone: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="Asia/Jakarta">Asia/Jakarta (WIB)</option>
                  <option value="Asia/Makassar">Asia/Makassar (WITA)</option>
                  <option value="Asia/Jayapura">Asia/Jayapura (WIT)</option>
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Bed Capacity</label>
                <Input
                  type="number"
                  value={formData.bed_capacity}
                  onChange={(e) => setFormData({ ...formData, bed_capacity: parseInt(e.target.value) || 0 })}
                />
              </div>
              <div className="space-y-2 col-span-2">
                <label className="text-sm font-medium">Description</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  rows={3}
                />
              </div>
              <div className="space-y-2 col-span-2">
                <label className="text-sm font-medium"> Accreditation</label>
                <Input
                  value={formData.accreditation}
                  onChange={(e) => setFormData({ ...formData, accreditation: e.target.value })}
                  placeholder="e.g., JCI, ISO 9001"
                />
              </div>
              <div className="space-y-2 col-span-2">
                <label className="text-sm font-medium">Website</label>
                <Input
                  value={formData.website}
                  onChange={(e) => setFormData({ ...formData, website: e.target.value })}
                />
              </div>
              <div className="flex items-center space-x-6 col-span-2">
                <div className="flex items-center space-x-2">
                  <Switch
                    id="create-is-active"
                    checked={formData.is_active}
                    onCheckedChange={(checked) => setFormData({ ...formData, is_active: checked })}
                  />
                  <label htmlFor="create-is-active" className="text-sm font-medium">Active</label>
                </div>
                <div className="flex items-center space-x-2">
                  <Switch
                    id="create-is-primary"
                    checked={formData.is_primary}
                    onCheckedChange={(checked) => setFormData({ ...formData, is_primary: checked })}
                  />
                  <label htmlFor="create-is-primary" className="text-sm font-medium">Primary Hospital</label>
                </div>
              </div>
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setCreateDialogOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={createMutation.isPending}>
                {createMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Create Hospital
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Edit Hospital Dialog */}
      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Edit Hospital</DialogTitle>
            <DialogDescription>
              Update hospital information and settings.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleUpdate}>
            <div className="grid grid-cols-2 gap-4 py-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Name *</label>
                <Input
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Code *</label>
                <Input
                  value={formData.code}
                  onChange={(e) => setFormData({ ...formData, code: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Email</label>
                <Input
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Phone</label>
                <Input
                  value={formData.phone}
                  onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Address</label>
                <Input
                  value={formData.address}
                  onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">City</label>
                <Input
                  value={formData.city}
                  onChange={(e) => setFormData({ ...formData, city: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Province</label>
                <select
                  value={formData.province}
                  onChange={(e) => setFormData({ ...formData, province: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="">Select province</option>
                  {provinces?.map((p: any) => (
                    <option key={p.value} value={p.value}>{p.label}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Postal Code</label>
                <Input
                  value={formData.postal_code}
                  onChange={(e) => setFormData({ ...formData, postal_code: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Country</label>
                <Input
                  value={formData.country}
                  onChange={(e) => setFormData({ ...formData, country: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Tenant Type</label>
                <select
                  value={formData.tenant_type}
                  onChange={(e) => setFormData({ ...formData, tenant_type: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="">Select type</option>
                  {tenantTypes?.map((type: any) => (
                    <option key={type.value} value={type.value}>{type.label}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Timezone</label>
                <select
                  value={formData.timezone}
                  onChange={(e) => setFormData({ ...formData, timezone: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="Asia/Jakarta">Asia/Jakarta (WIB)</option>
                  <option value="Asia/Makassar">Asia/Makassar (WITA)</option>
                  <option value="Asia/Jayapura">Asia/Jayapura (WIT)</option>
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Bed Capacity</label>
                <Input
                  type="number"
                  value={formData.bed_capacity}
                  onChange={(e) => setFormData({ ...formData, bed_capacity: parseInt(e.target.value) || 0 })}
                />
              </div>
              <div className="space-y-2 col-span-2">
                <label className="text-sm font-medium">Description</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  className="w-full border rounded px-3 py-2"
                  rows={3}
                />
              </div>
              <div className="space-y-2 col-span-2">
                <label className="text-sm font-medium">Accreditation</label>
                <Input
                  value={formData.accreditation}
                  onChange={(e) => setFormData({ ...formData, accreditation: e.target.value })}
                  placeholder="e.g., JCI, ISO 9001"
                />
              </div>
              <div className="space-y-2 col-span-2">
                <label className="text-sm font-medium">Website</label>
                <Input
                  value={formData.website}
                  onChange={(e) => setFormData({ ...formData, website: e.target.value })}
                />
              </div>
              <div className="flex items-center space-x-6 col-span-2">
                <div className="flex items-center space-x-2">
                  <Switch
                    id="edit-is-active"
                    checked={formData.is_active}
                    onCheckedChange={(checked) => setFormData({ ...formData, is_active: checked })}
                  />
                  <label htmlFor="edit-is-active" className="text-sm font-medium">Active</label>
                </div>
                <div className="flex items-center space-x-2">
                  <Switch
                    id="edit-is-primary"
                    checked={formData.is_primary}
                    onCheckedChange={(checked) => setFormData({ ...formData, is_primary: checked })}
                  />
                  <label htmlFor="edit-is-primary" className="text-sm font-medium">Primary Hospital</label>
                </div>
              </div>
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setEditDialogOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={updateMutation.isPending}>
                {updateMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Update Hospital
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Hospital</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete {selectedHospital?.name}? This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete} className="bg-red-600 hover:bg-red-700">
              {deleteMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Toggle Status / Set Primary Confirmation Dialog */}
      <AlertDialog open={toggleDialogOpen} onOpenChange={setToggleDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              {toggleAction?.action === 'setPrimary' ? 'Set as Primary Hospital?' : `Toggle Hospital Status?`}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {toggleAction?.action === 'setPrimary'
                ? 'This hospital will be set as the primary hospital. This action can be changed at any time.'
                : `Are you sure you want to ${toggleAction?.action === 'activate' ? 'activate' : 'deactivate'} this hospital?`}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={confirmAction}>
              {toggleMutation.isPending || setPrimaryMutation.isPending ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : null}
              Confirm
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </PermissionGuard>
  );
}

export default HospitalManagementPage;
