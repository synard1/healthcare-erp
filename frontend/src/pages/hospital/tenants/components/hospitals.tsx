'use client';

import React, { useMemo, useState, useEffect, useContext, forwardRef, useImperativeHandle, useRef, useCallback } from 'react';
import { useReactTable, getCoreRowModel, getFilteredRowModel, getSortedRowModel, ColumnDef, PaginationState, flexRender } from '@tanstack/react-table';
import { Download, Plus, Search, Upload, MoreHorizontal, Eye, Power, Star, Trash2, Edit, Building2, Phone, Mail, MapPin, Hospital, Settings, Activity, FileText } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useHospitals, useCreateHospital, useUpdateHospital, useDeleteHospital, useToggleHospitalStatus, useSetPrimaryHospital, useTenantTypes, useAccreditationOptions, useProvinces } from '@/lib/api/hospitals';
import type { HospitalResponse, HospitalCreate, TenantType } from '@/lib/types/hospital';

interface IHospital {
  id: string;
  name: string;
  code: string;
  description: string | null;
  address: string | null;
  city: string | null;
  province: string | null;
  postal_code: string | null;
  country: string;
  phone: string | null;
  fax: string | null;
  email: string | null;
  website: string | null;
  emergency_phone: string | null;
  tenant_type: TenantType;
  bed_capacity: number | null;
  bed_occupied: number | null;
  accreditation: string | null;
  accreditation_expiry: string | null;
  tax_id: string | null;
  business_license: string | null;
  license_expiry: string | null;
  latitude: number | null;
  longitude: number | null;
  operating_hours: string | null;
  timezone: string | null;
  is_active: boolean;
  is_primary: boolean;
  logo_url: string | null;
  notes: string | null;
}

const hospitalFormSchema = {
  name: '',
  code: '',
  description: '',
  address: '',
  city: '',
  province: '',
  postal_code: '',
  country: 'Indonesia',
  phone: '',
  fax: '',
  email: '',
  website: '',
  emergency_phone: '',
  tenant_type: 'hospital' as TenantType,
  bed_capacity: undefined as number | undefined,
  bed_occupied: undefined as number | undefined,
  accreditation: '',
  accreditation_expiry: '',
  tax_id: '',
  business_license: '',
  license_expiry: '',
  latitude: undefined as number | undefined,
  longitude: undefined as number | undefined,
  operating_hours: '',
  timezone: 'Asia/Jakarta',
  is_active: true,
  is_primary: false,
  logo_url: '',
  notes: '',
};

// Use Radix UI Dropdown Menu components (already imported via @/components/ui/dropdown-menu)

// Info Card Component for Details Dialog
interface InfoCardProps {
  title: string;
  icon: React.ReactNode;
  color?: 'blue' | 'indigo' | 'emerald' | 'amber' | 'slate';
  fields: Array<{
    label: string;
    value: React.ReactNode;
    icon?: React.ReactNode;
    isMonospace?: boolean;
    isMetric?: boolean;
    isFullWidth?: boolean;
    isHighlight?: boolean;
    isLink?: boolean;
    linkHref?: string;
  }>;
}

function InfoCard({ title, icon, color = 'blue', fields }: InfoCardProps) {
  const colorClasses = {
    blue: 'border-blue-200 bg-blue-50/30 hover:bg-blue-50/60',
    indigo: 'border-indigo-200 bg-indigo-50/30 hover:bg-indigo-50/60',
    emerald: 'border-emerald-200 bg-emerald-50/30 hover:bg-emerald-50/60',
    amber: 'border-amber-200 bg-amber-50/30 hover:bg-amber-50/60',
    slate: 'border-slate-200 bg-slate-50/30 hover:bg-slate-50/60',
  };

  const iconColorClasses = {
    blue: 'text-blue-600',
    indigo: 'text-indigo-600',
    emerald: 'text-emerald-600',
    amber: 'text-amber-600',
    slate: 'text-slate-600',
  };

  return (
    <div className={`rounded-lg border p-5 transition-all duration-200 ${colorClasses[color]} group`}>
      <div className="flex items-center gap-2 mb-4">
        <div className={`${iconColorClasses[color]} bg-white rounded-lg p-1.5 shadow-sm`}>
          {icon}
        </div>
        <h3 className="font-semibold text-slate-800 text-lg">{title}</h3>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {fields.map((field, idx) => (
          <div key={idx} className={`space-y-1 ${field.isFullWidth ? 'md:col-span-2' : ''}`}>
            <div className="flex items-center gap-1.5">
              {field.icon && <span className="text-slate-400">{field.icon}</span>}
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                {field.label}
              </span>
            </div>
            <div className={`${field.isMonospace ? 'font-mono text-sm' : 'text-slate-800'} ${field.isMetric ? 'font-semibold' : ''} ${field.isHighlight ? 'text-rose-600 font-medium' : ''} ${field.isLink ? 'inline-flex items-center gap-1 text-blue-600 hover:underline' : ''}`}>
              {field.isLink && field.linkHref ? (
                <a href={field.linkHref} target="_blank" rel="noopener noreferrer">
                  {field.value}
                  <svg className="inline-block h-3 w-3 ml-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                  </svg>
                </a>
              ) : field.value}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// Form Helper Components
interface FormSectionProps {
  title: string;
  icon: React.ReactNode;
  color: 'blue' | 'emerald' | 'amber' | 'indigo' | 'slate';
  children: React.ReactNode;
}

function FormSection({ title, icon, color, children }: FormSectionProps) {
  const colorClasses = {
    blue: 'border-blue-200 bg-blue-50/30',
    emerald: 'border-emerald-200 bg-emerald-50/30',
    amber: 'border-amber-200 bg-amber-50/30',
    indigo: 'border-indigo-200 bg-indigo-50/30',
    slate: 'border-slate-200 bg-slate-50/30',
  };

  const iconColorClasses = {
    blue: 'text-blue-600 bg-blue-100',
    emerald: 'text-emerald-600 bg-emerald-100',
    amber: 'text-amber-600 bg-amber-100',
    indigo: 'text-indigo-600 bg-indigo-100',
    slate: 'text-slate-600 bg-slate-100',
  };

  return (
    <div className={`rounded-xl border-2 p-6 ${colorClasses[color]} transition-all duration-200`}>
      <div className="flex items-center gap-3 mb-6 pb-3 border-b border-current/10">
        <div className={`p-2 rounded-lg ${iconColorClasses[color]}`}>
          {icon}
        </div>
        <h3 className="font-semibold text-slate-800 text-lg">{title}</h3>
      </div>
      <div className="space-y-6">{children}</div>
    </div>
  );
}

interface FormFieldProps {
  label: string;
  children: React.ReactNode;
  required?: boolean;
  hint?: string;
  fullWidth?: boolean;
  className?: string;
}

function FormField({ label, children, required, hint, fullWidth, className = '' }: FormFieldProps) {
  return (
    <div className={`space-y-2 ${fullWidth ? 'col-span-full' : ''} ${className}`}>
      <Label className="text-sm font-medium text-slate-700 flex items-center gap-1.5">
        {label}
        {required && <span className="text-rose-500">*</span>}
      </Label>
      {children}
      {hint && (
        <p className="text-xs text-slate-500 mt-1.5 flex items-center gap-1">
          <svg className="h-3 w-3 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          {hint}
        </p>
      )}
    </div>
  );
}

// Hospital Form Dialog Component
interface HospitalFormDialogProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (data: typeof hospitalFormSchema) => Promise<void>;
  editingHospital: IHospital | null;
  isLoading: boolean;
  tenantTypes: { value: TenantType; label: string }[];
  accreditationOptions: { value: string; label: string }[];
  provinces: { value: string; label: string }[];
}

function HospitalFormDialog({ open, onClose, onSubmit, editingHospital, isLoading, tenantTypes, accreditationOptions, provinces }: HospitalFormDialogProps) {
  const [formData, setFormData] = useState<typeof hospitalFormSchema>(hospitalFormSchema);

  useEffect(() => {
    if (editingHospital) {
      setFormData({
        name: editingHospital.name,
        code: editingHospital.code,
        description: editingHospital.description || '',
        address: editingHospital.address || '',
        city: editingHospital.city || '',
        province: editingHospital.province || '',
        postal_code: editingHospital.postal_code || '',
        country: editingHospital.country,
        phone: editingHospital.phone || '',
        fax: editingHospital.fax || '',
        email: editingHospital.email || '',
        website: editingHospital.website || '',
        emergency_phone: editingHospital.emergency_phone || '',
        tenant_type: editingHospital.tenant_type,
        bed_capacity: editingHospital.bed_capacity || undefined,
        bed_occupied: editingHospital.bed_occupied || undefined,
        accreditation: editingHospital.accreditation || '',
        accreditation_expiry: editingHospital.accreditation_expiry || '',
        tax_id: editingHospital.tax_id || '',
        business_license: editingHospital.business_license || '',
        license_expiry: editingHospital.license_expiry || '',
        latitude: editingHospital.latitude || undefined,
        longitude: editingHospital.longitude || undefined,
        operating_hours: editingHospital.operating_hours || '',
        timezone: editingHospital.timezone || 'Asia/Jakarta',
        is_active: editingHospital.is_active,
        is_primary: editingHospital.is_primary,
        logo_url: editingHospital.logo_url || '',
        notes: editingHospital.notes || '',
      });
    } else {
      setFormData(hospitalFormSchema);
    }
  }, [editingHospital, open]);

  // Form field change handler with proper typing
  const handleChange = (field: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const value = e.target.value;
    setFormData(s => ({ ...s, [field]: value }));
  };

  const handleNumberChange = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value ? parseFloat(e.target.value) : undefined;
    setFormData(s => ({ ...s, [field]: value }));
  };

  const handleCheckboxChange = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData(s => ({ ...s, [field]: e.target.checked }));
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-5xl max-h-[90vh] overflow-y-auto p-0">
        {/* Header with gradient */}
        <div className="relative bg-gradient-to-r from-slate-900 via-blue-900 to-indigo-900 px-8 py-6 text-white">
          <div className="absolute inset-0 bg-[url('data:image/svg+xml,%3Csvg%20width%3D%2260%22%20height%3D%2260%22%20viewBox%3D%220%200%2060%2060%22%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3Cg%20fill%3D%22none%22%20fill-rule%3D%22evenodd%22%3E%3Cg%20fill%3D%22%23ffffff%22%20fill-opacity%3D%22.03%22%3E%3Cpath%20d%3D%22M36%2034v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6%2034v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6%204V0H4v4H0v2h4v4h2V6h4V4H6z%22%2F%3E%3C%2Fg%3E%3C%2Fg%3E%3C%2Fsvg%3E')]"></div>
          <div className="relative flex items-center justify-between">
            <div>
              <DialogTitle className="text-2xl font-bold tracking-tight text-white flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-white/10 backdrop-blur-sm border border-white/20">
                  <Building2 className="h-5 w-5" />
                </div>
                {editingHospital ? 'Edit Hospital' : 'Add New Hospital'}
              </DialogTitle>
              <DialogDescription className="text-blue-100 mt-2 ml-14">
                {editingHospital
                  ? `Update information for ${editingHospital.name}`
                  : 'Create a new hospital tenant in the system'
                }
              </DialogDescription>
            </div>
            {editingHospital && (
              <Badge variant="secondary" className="bg-white/10 text-white border-white/20 backdrop-blur-sm font-mono">
                ID: {editingHospital.id.slice(0, 8)}...
              </Badge>
            )}
          </div>
        </div>

        {/* Form Content */}
        <div className="p-8">
          <form onSubmit={(e) => { e.preventDefault(); onSubmit(formData); }} className="space-y-8">
            {/* Basic Information Section */}
            <FormSection title="Basic Information" icon={<Building2 className="h-5 w-5" />} color="blue">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                <FormField
                  label="Hospital Name"
                  required
                  hint="Full legal name of the hospital"
                >
                  <Input
                    id="name"
                    value={formData.name}
                    onChange={handleChange('name')}
                    required
                    className="bg-white/50"
                  />
                </FormField>

                <FormField
                  label="Hospital Code"
                  required
                  hint="Short identifier code"
                >
                  <Input
                    id="code"
                    value={formData.code}
                    onChange={handleChange('code')}
                    required
                    className="font-mono bg-white/50"
                  />
                </FormField>

                <FormField
                  label="Tenant Type"
                  hint="Type of healthcare organization"
                  required
                >
                  <Select value={formData.tenant_type} onValueChange={(v) => setFormData(s => ({ ...s, tenant_type: v as TenantType }))}>
                    <SelectTrigger className="bg-white/50">
                      <SelectValue placeholder="Select tenant type" />
                    </SelectTrigger>
                    <SelectContent>
                      {tenantTypes.map((type) => (
                        <SelectItem key={type.value} value={type.value}>{type.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </FormField>

                <FormField
                  label="Description"
                  fullWidth
                  hint="Brief description of the hospital"
                >
                  <textarea
                    id="description"
                    value={formData.description}
                    onChange={handleChange('description')}
                    className="w-full p-2.5 border rounded-lg bg-white/50 min-h-[80px] resize-y"
                    rows={3}
                  />
                </FormField>
              </div>
            </FormSection>

            {/* Contact Information Section */}
            <FormSection title="Contact Information" icon={<Phone className="h-5 w-5" />} color="emerald">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                <FormField label="Address" fullWidth>
                  <textarea
                    id="address"
                    value={formData.address}
                    onChange={handleChange('address')}
                    className="w-full p-2.5 border rounded-lg bg-white/50 min-h-[60px] resize-y"
                    rows={2}
                  />
                </FormField>

                <FormField label="City">
                  <Input
                    id="city"
                    value={formData.city}
                    onChange={handleChange('city')}
                    className="bg-white/50"
                  />
                </FormField>

                <FormField label="Province">
                  <Select value={formData.province} onValueChange={(v) => setFormData(s => ({ ...s, province: v }))}>
                    <SelectTrigger className="bg-white/50">
                      <SelectValue placeholder="Select province" />
                    </SelectTrigger>
                    <SelectContent>
                      {provinces.map((prov) => (
                        <SelectItem key={prov.value} value={prov.value}>{prov.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </FormField>

                <FormField label="Postal Code">
                  <Input
                    id="postal_code"
                    value={formData.postal_code}
                    onChange={handleChange('postal_code')}
                    className="bg-white/50"
                  />
                </FormField>

                <FormField label="Country">
                  <Input
                    id="country"
                    value={formData.country}
                    onChange={handleChange('country')}
                    className="bg-white/50"
                  />
                </FormField>

                <FormField label="Phone Number">
                  <Input
                    id="phone"
                    value={formData.phone}
                    onChange={handleChange('phone')}
                    className="bg-white/50"
                  />
                </FormField>

                <FormField label="Fax Number">
                  <Input
                    id="fax"
                    value={formData.fax}
                    onChange={handleChange('fax')}
                    className="bg-white/50"
                  />
                </FormField>

                <FormField label="Email Address">
                  <Input
                    id="email"
                    type="email"
                    value={formData.email}
                    onChange={handleChange('email')}
                    className="bg-white/50"
                  />
                </FormField>

                <FormField label="Website">
                  <Input
                    id="website"
                    value={formData.website}
                    onChange={handleChange('website')}
                    className="bg-white/50"
                  />
                </FormField>

                <FormField
                  label="Emergency Phone"
                  hint="24/7 emergency contact"
                  className="bg-rose-50 border-rose-200"
                >
                  <Input
                    id="emergency_phone"
                    value={formData.emergency_phone}
                    onChange={handleChange('emergency_phone')}
                    className="bg-white/50"
                  />
                </FormField>
              </div>
            </FormSection>

            {/* Medical Information Section */}
            <FormSection title="Medical Information" icon={<Activity className="h-5 w-5" />} color="amber">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                {formData.tenant_type === 'hospital' ? (
                  <>
                    <FormField label="Bed Capacity">
                      <Input
                        id="bed_capacity"
                        type="number"
                        min="0"
                        value={formData.bed_capacity ?? ''}
                        onChange={(e) => setFormData(s => ({ ...s, bed_capacity: e.target.value ? parseInt(e.target.value) : undefined }))}
                        className="bg-white/50"
                      />
                    </FormField>

                    <FormField label="Occupied Beds">
                      <Input
                        id="bed_occupied"
                        type="number"
                        min="0"
                        value={formData.bed_occupied ?? ''}
                        onChange={(e) => setFormData(s => ({ ...s, bed_occupied: e.target.value ? parseInt(e.target.value) : undefined }))}
                        className="bg-white/50"
                      />
                    </FormField>

                    <FormField label="Accreditation">
                      <Select value={formData.accreditation} onValueChange={(v) => setFormData(s => ({ ...s, accreditation: v }))}>
                        <SelectTrigger className="bg-white/50">
                          <SelectValue placeholder="Select accreditation" />
                        </SelectTrigger>
                        <SelectContent>
                          {accreditationOptions.map((opt) => (
                            <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </FormField>
                  </>
                ) : (
                  <div className="col-span-full p-4 bg-blue-50 border border-blue-200 rounded-lg">
                    <p className="text-sm text-blue-800">
                      Bed capacity and accreditation fields are only applicable for hospital tenant types.
                    </p>
                  </div>
                )}

                <FormField label="Operating Hours" fullWidth>
                  <Input
                    id="operating_hours"
                    value={formData.operating_hours}
                    onChange={handleChange('operating_hours')}
                    placeholder="e.g., 24 Hours or 08:00-22:00"
                    className="bg-white/50"
                  />
                </FormField>
              </div>
            </FormSection>

            {/* Business Information Section */}
            <FormSection title="Business Details" icon={<Settings className="h-5 w-5" />} color="indigo">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                <FormField label="Tax ID (NPWP)" fullWidth>
                  <Input
                    id="tax_id"
                    value={formData.tax_id}
                    onChange={handleChange('tax_id')}
                    className="font-mono bg-white/50"
                  />
                </FormField>

                <FormField label="Business License (SIUP/NIB)" fullWidth>
                  <Input
                    id="business_license"
                    value={formData.business_license}
                    onChange={handleChange('business_license')}
                    className="font-mono bg-white/50"
                  />
                </FormField>

                <FormField label="Timezone">
                  <Select value={formData.timezone} onValueChange={(v) => setFormData(s => ({ ...s, timezone: v }))}>
                    <SelectTrigger className="bg-white/50">
                      <SelectValue placeholder="Select timezone" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="Asia/Jakarta">WIB (Jakarta)</SelectItem>
                      <SelectItem value="Asia/Makassar">WITA (Makassar)</SelectItem>
                      <SelectItem value="Asia/Jayapura">WIT (Jayapura)</SelectItem>
                    </SelectContent>
                  </Select>
                </FormField>

                <FormField label="Latitude">
                  <Input
                    id="latitude"
                    type="number"
                    step="any"
                    value={formData.latitude ?? ''}
                    onChange={handleNumberChange('latitude')}
                    className="font-mono text-sm bg-white/50"
                  />
                </FormField>

                <FormField label="Longitude">
                  <Input
                    id="longitude"
                    type="number"
                    step="any"
                    value={formData.longitude ?? ''}
                    onChange={handleNumberChange('longitude')}
                    className="font-mono text-sm bg-white/50"
                  />
                </FormField>

                <FormField label="Logo URL" fullWidth>
                  <Input
                    id="logo_url"
                    value={formData.logo_url}
                    onChange={handleChange('logo_url')}
                    placeholder="https://..."
                    className="bg-white/50"
                  />
                </FormField>
              </div>
            </FormSection>

            {/* Status Settings Section */}
            <FormSection title="Status & Configuration" icon={<Settings className="h-5 w-5" />} color="slate">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="flex items-center justify-between p-4 rounded-lg border border-slate-200 bg-slate-50/50">
                  <div>
                    <Label htmlFor="is_active" className="text-base font-medium text-slate-900">Active Status</Label>
                    <p className="text-sm text-slate-500 mt-1">Enable or disable hospital access</p>
                  </div>
                  <input
                    type="checkbox"
                    id="is_active"
                    checked={formData.is_active}
                    onChange={handleCheckboxChange('is_active')}
                    className="h-5 w-5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                  />
                </div>

                {editingHospital && (
                  <div className="flex items-center justify-between p-4 rounded-lg border border-slate-200 bg-slate-50/50">
                    <div>
                      <Label htmlFor="is_primary" className="text-base font-medium text-slate-900">Primary Hospital</Label>
                      <p className="text-sm text-slate-500 mt-1">Set as main/default hospital</p>
                    </div>
                    <input
                      type="checkbox"
                      id="is_primary"
                      checked={formData.is_primary}
                      onChange={handleCheckboxChange('is_primary')}
                      className="h-5 w-5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                    />
                  </div>
                )}
              </div>
            </FormSection>

            {/* Notes Section */}
            <FormSection title="Additional Notes" icon={<FileText className="h-5 w-5" />} color="slate">
              <FormField label="Notes" fullWidth>
                <textarea
                  id="notes"
                  value={formData.notes}
                  onChange={handleChange('notes')}
                  className="w-full p-2.5 border rounded-lg bg-white/50 min-h-[100px] resize-y"
                  rows={4}
                  placeholder="Add any additional notes about this hospital..."
                />
              </FormField>
            </FormSection>

            {/* Form Actions */}
            <div className="flex items-center justify-between pt-6 border-t border-slate-200">
              <Button
                type="button"
                variant="outline"
                onClick={onClose}
                disabled={isLoading}
                className="border-slate-300 hover:bg-slate-50"
              >
                Cancel
              </Button>
              <div className="flex items-center gap-3">
                {editingHospital && (
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={() => {
                      setFormData(hospitalFormSchema);
                      onClose();
                    }}
                    className="text-slate-600"
                  >
                    Reset Form
                  </Button>
                )}
                <Button
                  type="submit"
                  disabled={isLoading}
                  className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-2.5 font-medium"
                >
                  {isLoading ? (
                    <>
                      <svg className="animate-spin -ml-1 mr-2 h-4 w-4" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                      </svg>
                      Processing...
                    </>
                  ) : editingHospital ? (
                    'Update Hospital'
                  ) : (
                    'Create Hospital'
                  )}
                </Button>
              </div>
            </div>
          </form>
        </div>
      </DialogContent>
    </Dialog>
  );
}

// Ref interface for parent control
export interface HospitalsRef {
  openAddDialog: () => void;
}

const Hospitals = forwardRef<HospitalsRef>((props, ref) => {
  const [searchParams, setSearchParams] = useSearchParams();
  const page = parseInt(searchParams.get('page') ?? '1');
  const limit = parseInt(searchParams.get('limit') ?? '20');
  const skip = (page - 1) * limit;

  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>('all');
  const [typeFilter, setTypeFilter] = useState<string>('all');

  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [editingHospital, setEditingHospital] = useState<IHospital | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isDetailsDialogOpen, setIsDetailsDialogOpen] = useState(false);
  const [viewingHospital, setViewingHospital] = useState<IHospital | null>(null);
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [deletingHospital, setDeletingHospital] = useState<IHospital | null>(null);

  // Expose openAddDialog method to parent via ref
  useImperativeHandle(ref, () => ({
    openAddDialog: () => {
      setEditingHospital(null);
      setIsDialogOpen(true);
    }
  }));

  const queryParams = useMemo(() => ({
    skip,
    limit,
    ...(searchQuery && { search: searchQuery }),
    ...(statusFilter !== 'all' && { is_active: statusFilter === 'active' }),
    ...(typeFilter !== 'all' && { tenant_type: typeFilter }),
  }), [skip, limit, searchQuery, statusFilter, typeFilter]);

  const { data, isLoading, error, refetch } = useHospitals(queryParams);
  const { data: tenantTypes } = useTenantTypes();
  const { data: accreditationOptions } = useAccreditationOptions();
  const { data: provinces } = useProvinces();

  const createMutation = useCreateHospital();
  const updateMutation = useUpdateHospital();
  const deleteMutation = useDeleteHospital();
  const toggleStatusMutation = useToggleHospitalStatus();
  const setPrimaryMutation = useSetPrimaryHospital();

  const tableData = data?.items || [];
  const totalCount = data?.total || 0;
  const totalPages = Math.ceil(totalCount / limit);

  const handlePageChange = (newPage: number) => {
    const params = new URLSearchParams(searchParams);
    params.set('page', newPage.toString());
    setSearchParams(params);
  };

  const handleEdit = (hospital: IHospital) => {
    setEditingHospital(hospital);
    setIsDialogOpen(true);
  };

  const handleView = (hospital: IHospital) => {
    setViewingHospital(hospital);
    setIsDetailsDialogOpen(true);
  };

  const handleDelete = (hospital: IHospital) => {
    setDeletingHospital(hospital);
    setIsDeleteDialogOpen(true);
  };

  const confirmDelete = async () => {
    if (!deletingHospital) return;
    try {
      await deleteMutation.mutateAsync(deletingHospital.id);
      toast.success('Rumah sakit berhasil dihapus');
      setIsDeleteDialogOpen(false);
      setDeletingHospital(null);
    } catch {
      toast.error('Gagal menghapus rumah sakit');
    }
  };

  const handleSubmit = async (formData: typeof hospitalFormSchema) => {
    setIsSubmitting(true);
    const payload = {
      ...formData,
      bed_capacity: formData.bed_capacity ?? null,
      bed_occupied: formData.bed_occupied ?? null,
      latitude: formData.latitude ?? null,
      longitude: formData.longitude ?? null,
    };

    try {
      if (editingHospital) {
        await updateMutation.mutateAsync({ id: editingHospital.id, data: payload as any });
        toast.success('Rumah sakit berhasil diperbarui');
      } else {
        await createMutation.mutateAsync(payload as HospitalCreate);
        toast.success('Rumah sakit berhasil ditambahkan');
      }
      setIsDialogOpen(false);
      setEditingHospital(null);
    } catch (err) {
      toast.error(editingHospital ? 'Gagal memperbarui rumah sakit' : 'Gagal menambahkan rumah sakit');
    } finally {
      setIsSubmitting(false);
    }
  };

  const exportToCSV = () => {
    const headers = ['Nama', 'Kode', 'Deskripsi', 'Alamat', 'Kota', 'Provinsi', 'Telepon', 'Email', 'Website', 'Tipe', 'Kapasitas TT', 'TT Terpakai', 'Akreditasi', 'Status'];
    const rows = tableData.map((h) => [
      h.name,
      h.code,
      h.description || '',
      h.address || '',
      h.city || '',
      h.province || '',
      h.phone || '',
      h.email || '',
      h.website || '',
      h.tenant_type || '',
      h.bed_capacity || '',
      h.bed_occupied || '',
      h.accreditation || '',
      h.is_active ? 'Aktif' : 'Nonaktif',
    ]);

    const csvContent = [headers, ...rows].map(row => row.map(cell => `"${cell}"`).join(',')).join('\n');
    const blob = new Blob(['\ufeff' + csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `hospitals_${new Date().toISOString().split('T')[0]}.csv`;
    link.click();
    toast.success('Data berhasil diekspor ke CSV');
  };

  const handleImportCSV = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = async (e) => {
      try {
        const text = e.target?.result as string;
        const lines = text.split('\n').filter(line => line.trim());
        if (lines.length < 2) {
          toast.error('File CSV tidak valid');
          return;
        }

        const headers = lines[0].split(',').map(h => h.replace(/"/g, '').trim());
        let imported = 0;

        for (let i = 1; i < lines.length; i++) {
          const values = lines[i].split(',').map(v => v.replace(/"/g, '').trim());
          const obj: Record<string, string> = {};
          headers.forEach((header, index) => {
            obj[header.toLowerCase()] = values[index] || '';
          });

          if (obj.nama && obj.kode) {
            await createMutation.mutateAsync({
              name: obj.nama,
              code: obj.kode,
              description: obj.deskripsi || null,
              address: obj.alamat || null,
              city: obj.kota || null,
              province: obj.provinsi || null,
              country: 'Indonesia',
              phone: obj.telepon || null,
              email: obj.email || null,
              website: obj.website || null,
              tenant_type: obj.tipe || null,
              bed_capacity: obj['kapasitas tt'] ? parseInt(obj['kapasitas tt']) : null,
              bed_occupied: obj['tt terpakai'] ? parseInt(obj['tt terpakai']) : null,
              accreditation: obj.akreditasi || null,
              is_active: true,
            });
            imported++;
          }
        }

        toast.success(`${imported} rumah sakit berhasil diimpor`);
      } catch (err) {
        toast.error('Gagal mengimpor data CSV');
      }
    };
    reader.readAsText(file);
    event.target.value = '';
  };

  const getTenantTypeBadgeVariant = (type: string) => {
    switch (type) {
      case 'hospital':
        return 'default';
      case 'clinic':
        return 'success';
      case 'private_practice':
        return 'warning';
      case 'specialty_center':
        return 'purple';
      default:
        return 'default';
    }
  }

  const getTenantTypeBadgeClass = (type: string) => {
    switch (type) {
      case 'hospital':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'clinic':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'private_practice':
        return 'bg-amber-100 text-amber-800 border-amber-200';
      case 'specialty_center':
        return 'bg-purple-100 text-purple-800 border-purple-200';
      default:
        return 'bg-slate-100 text-slate-800 border-slate-200';
    }
  }

  const columns = useMemo<ColumnDef<IHospital>[]>(() => [
    { accessorKey: 'name', header: 'Nama', size: 250 },
    { accessorKey: 'code', header: 'Kode', size: 100 },
    { accessorKey: 'city', header: 'Kota', size: 120 },
    { accessorKey: 'province', header: 'Provinsi', size: 120 },
    {
      accessorKey: 'tenant_type',
      header: 'Tipe',
      size: 140,
      cell: info => {
        const type = info.getValue() as string;
        const labels: Record<string, string> = {
          hospital: 'Rumah Sakit',
          clinic: 'Klinik',
          private_practice: 'Praktik Mandiri',
          specialty_center: 'Pusat Spesialis'
        };
        return (
          <Badge className={`${getTenantTypeBadgeClass(type)} border`}>
            {labels[type] || type}
          </Badge>
        );
      }
    },
    { accessorKey: 'bed_capacity', header: 'Kapasitas TT', size: 100, cell: info => info.getValue() || '-' },
    {
      accessorKey: 'is_primary',
      header: 'Utama',
      size: 80,
      cell: info => info.getValue() ? <Badge variant="secondary">Utama</Badge> : null,
    },
    {
      accessorKey: 'is_active',
      header: 'Status',
      size: 80,
      cell: info => (
        <Badge variant={info.getValue() ? "default" : "destructive"}>
          {info.getValue() ? 'Aktif' : 'Nonaktif'}
        </Badge>
      ),
    },
    {
      id: 'actions',
      size: 100,
      cell: ({ row }) => (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="sm"><MoreHorizontal className="size-4" /></Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" side="bottom">
            <DropdownMenuItem onClick={() => handleView(row.original)}>
              <Eye className="size-4 mr-2" /> Lihat Detail
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => handleEdit(row.original)}>
              <Edit className="size-4 mr-2" /> Edit
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => handleToggleStatus(row.original)}>
              <Power className="size-4 mr-2" /> {row.original.is_active ? 'Nonaktifkan' : 'Aktifkan'}
            </DropdownMenuItem>
            {!row.original.is_primary && (
              <DropdownMenuItem onClick={() => handleSetPrimary(row.original)}>
                <Star className="size-4 mr-2" /> Jadikan Utama
              </DropdownMenuItem>
            )}
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => handleDelete(row.original)} className="text-red-600">
              <Trash2 className="size-4 mr-2" /> Hapus
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      ),
    },
  ], []);

  const handleToggleStatus = async (hospital: IHospital) => {
    try {
      await toggleStatusMutation.mutateAsync(hospital.id);
      toast.success(`Rumah sakit ${hospital.is_active ? 'dinonaktifkan' : 'diaktifkan'}`);
    } catch {
      toast.error('Gagal mengubah status');
    }
  };

  const handleSetPrimary = async (hospital: IHospital) => {
    try {
      await setPrimaryMutation.mutateAsync(hospital.id);
      toast.success('Rumah sakit utama berhasil diubah');
    } catch {
      toast.error('Gagal mengubah rumah sakit utama');
    }
  };

  if (error) {
    return (
      <div className="container mx-auto py-8">
        <div className="text-center py-8">
          <p className="text-red-500">Error: {error.message}</p>
          <Button onClick={() => refetch()} className="mt-4">Coba Lagi</Button>
        </div>
      </div>
    );
  }

  const table = useReactTable({
    data: tableData,
    columns,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getSortedRowModel: getSortedRowModel(),
    manualPagination: true,
    pageCount: totalPages,
    state: {
      pagination: { pageIndex: page - 1, pageSize: limit } as PaginationState,
    },
    onPaginationChange: () => {},
  });

  return (
    <div className="grid gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Filter & Pencarian</CardTitle>
          <CardDescription>Filter berdasarkan status, tipe, atau kata kunci</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="relative">
              <Search className="absolute left-3 top-3 size-4 text-muted-foreground" />
              <Input placeholder="Cari rumah sakit..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} className="pl-9" />
            </div>
            <Select value={statusFilter} onValueChange={(v) => setStatusFilter(v as any)}>
              <SelectTrigger><SelectValue placeholder="Status" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Semua Status</SelectItem>
                <SelectItem value="active">Aktif</SelectItem>
                <SelectItem value="inactive">Nonaktif</SelectItem>
              </SelectContent>
            </Select>
            <Select value={typeFilter} onValueChange={setTypeFilter}>
              <SelectTrigger><SelectValue placeholder="Tipe Tenant" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Semua Tipe</SelectItem>
                {tenantTypes?.map((type) => (
                  <SelectItem key={type.value} value={type.value}>{type.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button variant="outline" onClick={() => { setSearchQuery(''); setStatusFilter('all'); setTypeFilter('all'); }}>Reset</Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Daftar Rumah Sakit</CardTitle>
          <CardDescription>{totalCount} rumah sakit • Halaman {page} dari {totalPages}</CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="text-center py-8"><p>Memuat data...</p></div>
          ) : tableData.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">Tidak ada data rumah sakit</div>
          ) : (
            <div className="overflow-x-auto border border-border rounded-lg">
              <table className="w-full align-middle caption-bottom text-left text-foreground font-normal text-sm border-separate border-spacing-0">
                <thead>
                  {table.getHeaderGroups().map(headerGroup => (
                    <tr key={headerGroup.id} className="bg-muted/40">
                      {headerGroup.headers.map(header => (
                        <th
                          key={header.id}
                          className="relative h-10 px-4 text-left align-middle font-normal text-accent-foreground border-b"
                        >
                          {header.isPlaceholder ? null : flexRender(header.column.columnDef.header, header.getContext())}
                        </th>
                      ))}
                    </tr>
                  ))}
                </thead>
                <tbody>
                  {table.getRowModel().rows.map(row => (
                    <tr
                      key={row.id}
                      className="hover:bg-muted/40 border-b border-border [&:not(:last-child)>td]:border-b"
                    >
                      {row.getVisibleCells().map(cell => (
                        <td
                          key={cell.id}
                          className="px-4 py-3 align-middle border-e border-border [&:last-child]:border-e-0"
                        >
                          {flexRender(cell.column.columnDef.cell, cell.getContext())}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Pagination moved outside table */}
      {!isLoading && tableData.length > 0 && (
        <div className="flex items-center justify-between">
          <div className="text-sm text-muted-foreground">
            Menampilkan {tableData.length} dari {totalCount} data
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={() => handlePageChange(page - 1)} disabled={page <= 1}>Previous</Button>
            <span className="text-sm">Page {page} of {totalPages}</span>
            <Button variant="outline" size="sm" onClick={() => handlePageChange(page + 1)} disabled={page >= totalPages}>Next</Button>
          </div>
        </div>
      )}

      {/* Hospital Form Dialog (Create/Edit) */}
      <HospitalFormDialog
        open={isDialogOpen}
        onClose={() => {
          setIsDialogOpen(false);
          setEditingHospital(null);
        }}
        onSubmit={handleSubmit}
        editingHospital={editingHospital}
        isLoading={isSubmitting}
        tenantTypes={tenantTypes || []}
        accreditationOptions={accreditationOptions || []}
        provinces={provinces || []}
      />

      {/* Details View Dialog (Read-only) - Premium Design */}
      <Dialog open={isDetailsDialogOpen} onOpenChange={setIsDetailsDialogOpen}>
        <DialogContent className="max-w-5xl max-h-[90vh] overflow-y-auto p-0">
          {viewingHospital && (
            <div className="bg-gradient-to-br from-slate-50 to-white">
              {/* Hero Header */}
              <div className="relative bg-gradient-to-r from-blue-600 to-indigo-700 px-8 py-6 text-white">
                <div className="absolute inset-0 bg-[url('data:image/svg+xml,%3Csvg%20width%3D%2260%22%20height%3D%2260%22%20viewBox%3D%220%200%2060%2060%22%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3Cg%20fill%3D%22none%22%20fill-rule%3D%22evenodd%22%3E%3Cg%20fill%3D%22%23ffffff%22%20fill-opacity%3D%22.05%22%3E%3Cpath%20d%3D%22M36%2034v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6%2034v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6%204V0H4v4H0v2h4v4h2V6h4V4H6z%22%2F%3E%3C%2Fg%3E%3C%2Fg%3E%3C%2Fsvg%3E')] opacity-20"></div>
                <div className="relative flex items-start justify-between">
                  <div className="flex items-center gap-4">
                    <div className="flex h-16 w-16 items-center justify-center rounded-xl bg-white/10 backdrop-blur-sm border border-white/20">
                      <Building2 className="h-8 w-8 text-white" />
                    </div>
                    <div>
                      <h2 className="text-2xl font-bold tracking-tight">{viewingHospital.name}</h2>
                      <p className="text-blue-100 font-mono text-sm mt-1">{viewingHospital.code}</p>
                      <div className="flex items-center gap-2 mt-2">
                        {viewingHospital.is_primary && (
                          <Badge className="bg-white/20 text-white border-white/30 hover:bg-white/30 backdrop-blur-sm">
                            <Star className="h-3 w-3 mr-1 fill-current" /> Primary Hospital
                          </Badge>
                        )}
                        <Badge className={viewingHospital.is_active ? "bg-emerald-500/80 text-white border-emerald-400/50" : "bg-rose-500/80 text-white border-rose-400/50 backdrop-blur-sm"}>
                          {viewingHospital.is_active ? (
                            <>
                              <span className="mr-1">●</span> Active
                            </>
                          ) : (
                            <>
                              <span className="mr-1">○</span> Inactive
                            </>
                          )}
                        </Badge>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Main Content */}
              <div className="p-8">
                {/* Quick Stats Row */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
                  <div className="rounded-lg border border-purple-100 bg-purple-50/50 p-4">
                    <div className="text-sm font-medium text-purple-600 mb-1">Tenant Type</div>
                    <div className="text-lg font-semibold text-slate-800 capitalize">{viewingHospital.tenant_type.replace('_', ' ')}</div>
                  </div>
                  {viewingHospital.tenant_type === 'hospital' && (
                    <>
                      <div className="rounded-lg border border-emerald-100 bg-emerald-50/50 p-4">
                        <div className="text-sm font-medium text-emerald-600 mb-1">Bed Capacity</div>
                        <div className="text-lg font-semibold text-slate-800">{viewingHospital.bed_capacity || '-'} beds</div>
                      </div>
                      <div className="rounded-lg border border-amber-100 bg-amber-50/50 p-4">
                        <div className="text-sm font-medium text-amber-600 mb-1">Occupancy</div>
                        <div className="text-lg font-semibold text-slate-800">{viewingHospital.bed_occupied || '-'} beds</div>
                      </div>
                      <div className="rounded-lg border border-indigo-100 bg-indigo-50/50 p-4">
                        <div className="text-sm font-medium text-indigo-600 mb-1">Accreditation</div>
                        <div className="text-lg font-semibold text-slate-800">{viewingHospital.accreditation || '-'}</div>
                      </div>
                    </>
                  )}
                  {viewingHospital.tenant_type !== 'hospital' && (
                    <div className="col-span-3 rounded-lg border border-blue-100 bg-blue-50/50 p-4">
                      <div className="text-sm font-medium text-blue-600 mb-1">Information</div>
                      <div className="text-slate-800">Bed capacity and accreditation apply only to hospital tenant types.</div>
                    </div>
                  )}
                </div>

                {/* Information Sections */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Basic Information */}
                  <InfoCard
                    title="Basic Information"
                    icon={<Building2 className="h-5 w-5" />}
                    fields={[
                      { label: 'Hospital Name', value: viewingHospital.name },
                      { label: 'Code', value: viewingHospital.code, isMonospace: true },
                      { label: 'Tenant Type', value: (
                        <span className="capitalize">{viewingHospital.tenant_type.replace('_', ' ')}</span>
                      )},
                      { label: 'Status', value: (
                        <Badge variant={viewingHospital.is_active ? "default" : "destructive"} className="font-medium">
                          {viewingHospital.is_active ? 'Active' : 'Inactive'}
                        </Badge>
                      )},
                      { label: 'Primary Hospital', value: viewingHospital.is_primary ? 'Yes' : 'No' },
                      { label: 'Description', value: viewingHospital.description || '-', isFullWidth: true },
                    ]}
                  />

                  {/* Contact Information */}
                  <InfoCard
                    title="Contact Details"
                    icon={<Phone className="h-5 w-5" />}
                    color="indigo"
                    fields={[
                      { label: 'Address', value: viewingHospital.address || '-', icon: <MapPin className="h-4 w-4" /> },
                      { label: 'Location', value: `${viewingHospital.city || '-'}, ${viewingHospital.province || '-'} ${viewingHospital.postal_code || ''}`.trim() || '-' },
                      { label: 'Country', value: viewingHospital.country },
                      { label: 'Phone', value: viewingHospital.phone || '-', icon: <Phone className="h-4 w-4" /> },
                      { label: 'Fax', value: viewingHospital.fax || '-' },
                      { label: 'Email', value: viewingHospital.email || '-', icon: <Mail className="h-4 w-4" />, isLink: true, linkHref: `mailto:${viewingHospital.email}` },
                      { label: 'Website', value: viewingHospital.website || '-', isLink: true, linkHref: viewingHospital.website || undefined },
                      { label: 'Emergency Phone', value: viewingHospital.emergency_phone || '-', isHighlight: true },
                    ]}
                  />

                  {/* Medical Information */}
                  {viewingHospital.tenant_type === 'hospital' ? (
                    <InfoCard
                      title="Medical Information"
                      icon={<Activity className="h-5 w-5" />}
                      color="emerald"
                      fields={[
                        { label: 'Bed Capacity', value: viewingHospital.bed_capacity?.toString() || '-', isMetric: true },
                        { label: 'Occupied Beds', value: viewingHospital.bed_occupied?.toString() || '-', isMetric: true },
                        { label: 'Accreditation', value: viewingHospital.accreditation || '-' },
                        { label: 'Operating Hours', value: viewingHospital.operating_hours || '-' },
                      ]}
                    />
                  ) : (
                    <InfoCard
                      title="Operating Information"
                      icon={<Activity className="h-5 w-5" />}
                      color="emerald"
                      fields={[
                        { label: 'Operating Hours', value: viewingHospital.operating_hours || '-' },
                      ]}
                    />
                  )}

                  {/* Business Information */}
                  <InfoCard
                    title="Business Details"
                    icon={<Settings className="h-5 w-5" />}
                    color="amber"
                    fields={[
                      { label: 'Tax ID (NPWP)', value: viewingHospital.tax_id || '-', isMonospace: true },
                      { label: 'Business License (SIUP/NIB)', value: viewingHospital.business_license || '-', isMonospace: true },
                      { label: 'Timezone', value: viewingHospital.timezone || '-' },
                      { label: 'Coordinates', value: (
                        <span className="font-mono text-sm">
                          {viewingHospital.latitude?.toFixed(6) || '-'}, {viewingHospital.longitude?.toFixed(6) || '-'}
                        </span>
                      )},
                    ]}
                  />

                  {/* Logo & Notes */}
                  <div className="lg:col-span-2 space-y-6">
                    {viewingHospital.logo_url && (
                      <div className="rounded-lg border border-slate-200 p-4 bg-white">
                        <h4 className="text-sm font-medium text-slate-500 mb-2 flex items-center gap-2">
                          <FileText className="h-4 w-4" />
                          Hospital Logo
                        </h4>
                        <div className="flex items-center gap-4">
                          <img
                            src={viewingHospital.logo_url}
                            alt="Hospital logo"
                            className="h-16 w-16 object-contain rounded border border-slate-200"
                            onError={(e) => { e.currentTarget.style.display = 'none'; }}
                          />
                          <a
                            href={viewingHospital.logo_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-blue-600 hover:underline text-sm font-medium"
                          >
                            View Full Image
                          </a>
                        </div>
                      </div>
                    )}

                    {viewingHospital.notes && (
                      <div className="rounded-lg border border-slate-200 p-4 bg-white">
                        <h4 className="text-sm font-medium text-slate-500 mb-2 flex items-center gap-2">
                          <FileText className="h-4 w-4" />
                          Notes
                        </h4>
                        <p className="text-slate-700 leading-relaxed whitespace-pre-wrap">{viewingHospital.notes}</p>
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Footer */}
              <div className="border-t border-slate-200 px-8 py-4 bg-slate-50 flex justify-end gap-3">
                <Button
                  variant="outline"
                  onClick={() => setIsDetailsDialogOpen(false)}
                  className="border-slate-300 hover:bg-white"
                >
                  Close
                </Button>
                <Button
                  onClick={() => {
                    setIsDetailsDialogOpen(false);
                    handleEdit(viewingHospital);
                  }}
                  className="bg-blue-600 hover:bg-blue-700"
                >
                  Edit Hospital
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog open={isDeleteDialogOpen} onOpenChange={setIsDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Hapus Rumah Sakit</DialogTitle>
            <DialogDescription>
              Apakah Anda yakin ingin menghapus <strong>{deletingHospital?.name}</strong>?
              Tindakan ini tidak dapat dibatalkan.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsDeleteDialogOpen(false)}>
              Batal
            </Button>
            <Button variant="destructive" onClick={confirmDelete} disabled={deleteMutation.isPending}>
              {deleteMutation.isPending ? 'Menghapus...' : 'Hapus'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
});

Hospitals.displayName = 'Hospitals';
export { Hospitals };
