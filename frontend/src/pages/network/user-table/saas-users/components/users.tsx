'use client';

import React, { useMemo, useState } from 'react';
import {
  ColumnDef,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  PaginationState,
  RowSelectionState,
  SortingState,
  useReactTable,
} from '@tanstack/react-table';
import { 
  Download, 
  Edit, 
  Eye, 
  Filter, 
  Key, 
  MoreHorizontal, 
  Plus, 
  Search, 
  Settings2, 
  Shield, 
  Trash2, 
  Upload, 
  X,
  ChevronDown 
} from 'lucide-react';
import { Link } from 'react-router';
import { toAbsoluteUrl } from '@/lib/helpers';
import { rolesApi } from '@/api/users';
import { useQuery } from '@tanstack/react-query';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';

import { 
  useCreateUser, 
  useDeleteUser, 
  useExportUsers, 
  useResetPassword, 
  useUpdateUser, 
  useUsers,
  useHospitals,
  useUserActivityLogs,
  useUserPermissions 
} from '@/hooks/use-users';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardHeading,
  CardTable,
  CardTitle,
  CardToolbar,
} from '@/components/ui/card';

import { DataGrid, useDataGrid } from '@/components/ui/data-grid';
import { DataGridColumnHeader } from '@/components/ui/data-grid-column-header';
import { DataGridColumnVisibility } from '@/components/ui/data-grid-column-visibility';
import { DataGridPagination } from '@/components/ui/data-grid-pagination';
import {
  DataGridTable,
  DataGridTableRowSelect,
  DataGridTableRowSelectAll,
} from '@/components/ui/data-grid-table';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { ScrollArea, ScrollBar } from '@/components/ui/scroll-area';
import {
  Dialog,
  DialogBody,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Switch } from '@/components/ui/switch';
import { Checkbox } from '@/components/ui/checkbox';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';

// ===== ERP User Interface =====
interface IData {
  id: string;
  user: {
    avatar: string;
    name: string;
    email: string;
  };
  role: string;
  roleNames: string[];
  hospital: string;
  hospitalId?: string | null;
  department: string;
  status: 'Active' | 'Inactive' | 'Suspended';
  lastLogin: string;
  createdAt: string;
}

const mapApiUserToIData = (apiUser: {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
  roles: Array<{ name: string }>;
  hospital_id?: string | null;
  hospital_name?: string | null;
  department?: string | null;
}): IData => ({
  id: apiUser.id,
  user: {
    avatar: '300-3.png',
    name: apiUser.full_name,
    email: apiUser.email,
  },
  role: apiUser.roles?.[0]?.name ? apiUser.roles[0].name.replace(/_/g, ' ') : 'User',
  roleNames: apiUser.roles?.map(r => r.name) || [],
  hospital: apiUser.hospital_name || '-',
  hospitalId: apiUser.hospital_id || null,
  department: apiUser.department || '-',
  status: apiUser.is_active ? 'Active' : 'Inactive',
  lastLogin: '-',
  createdAt: new Date(apiUser.created_at).toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  }),
});

// ===== Hospital ERP Mock Data =====
const data: IData[] = [
  {
    id: '1',
    user: { avatar: '300-3.png', name: 'Dr. Ahmad Rizki', email: 'ahmad.rizki@hospital.id' },
    role: 'Super Admin',
    roleNames: ['Super Admin'],
    hospital: 'RS Harapan Kita',
    department: 'IT Department',
    status: 'Active',
    lastLogin: '1 Mar, 2026 10:23',
    createdAt: '15 Jan, 2025',
  },
  {
    id: '2',
    user: { avatar: '300-1.png', name: 'Siti Nurhaliza', email: 'siti.nur@hospital.id' },
    role: 'Hospital Admin',
    roleNames: ['Hospital Admin'],
    hospital: 'RS Harapan Kita',
    department: 'Administration',
    status: 'Active',
    lastLogin: '28 Feb, 2026 14:05',
    createdAt: '20 Jan, 2025',
  },
  {
    id: '3',
    user: { avatar: '300-11.png', name: 'Dr. Budi Santoso', email: 'budi.santoso@hospital.id' },
    role: 'Doctor',
    roleNames: ['Doctor'],
    hospital: 'RS Medika Utama',
    department: 'Radiology',
    status: 'Active',
    lastLogin: '1 Mar, 2026 08:15',
    createdAt: '5 Feb, 2025',
  },
  {
    id: '4',
    user: { avatar: '300-2.png', name: 'Dewi Lestari', email: 'dewi.lestari@hospital.id' },
    role: 'Nurse',
    roleNames: ['Nurse'],
    hospital: 'RS Harapan Kita',
    department: 'ICU',
    status: 'Active',
    lastLogin: '28 Feb, 2026 07:30',
    createdAt: '10 Feb, 2025',
  },
  {
    id: '5',
    user: { avatar: '300-5.png', name: 'Rudi Hartono', email: 'rudi.hartono@hospital.id' },
    role: 'Pharmacist',
    roleNames: ['Pharmacist'],
    hospital: 'RS Medika Utama',
    department: 'Pharmacy',
    status: 'Active',
    lastLogin: '27 Feb, 2026 16:45',
    createdAt: '15 Feb, 2025',
  },
  {
    id: '6',
    user: { avatar: '300-4.png', name: 'Anita Wijaya', email: 'anita.wijaya@hospital.id' },
    role: 'Lab Technician',
    roleNames: ['Lab Technician'],
    hospital: 'RS Harapan Kita',
    department: 'Laboratory',
    status: 'Inactive',
    lastLogin: '15 Feb, 2026 09:00',
    createdAt: '20 Feb, 2025',
  },
  {
    id: '7',
    user: { avatar: '300-20.png', name: 'Faisal Rahman', email: 'faisal.rahman@hospital.id' },
    role: 'Receptionist',
    roleNames: ['Receptionist'],
    hospital: 'RS Medika Utama',
    department: 'Front Office',
    status: 'Active',
    lastLogin: '1 Mar, 2026 07:00',
    createdAt: '25 Feb, 2025',
  },
  {
    id: '8',
    user: { avatar: '300-23.png', name: 'Maya Sari', email: 'maya.sari@hospital.id' },
    role: 'Finance',
    roleNames: ['Finance'],
    hospital: 'RS Harapan Kita',
    department: 'Finance & Billing',
    status: 'Active',
    lastLogin: '28 Feb, 2026 11:30',
    createdAt: '1 Mar, 2025',
  },
  {
    id: '9',
    user: { avatar: '300-22.png', name: 'Eko Prasetyo', email: 'eko.prasetyo@hospital.id' },
    role: 'Hospital Admin',
    roleNames: ['Hospital Admin'],
    hospital: 'RS Medika Utama',
    department: 'Administration',
    status: 'Suspended',
    lastLogin: '20 Jan, 2026 14:20',
    createdAt: '5 Mar, 2025',
  },
  {
    id: '10',
    user: { avatar: '300-18.png', name: 'Dr. Lisa Permata', email: 'lisa.permata@hospital.id' },
    role: 'Doctor',
    roleNames: ['Doctor'],
    hospital: 'RS Harapan Kita',
    department: 'Cardiology',
    status: 'Active',
    lastLogin: '1 Mar, 2026 09:45',
    createdAt: '10 Mar, 2025',
  },
  {
    id: '11',
    user: { avatar: '300-6.png', name: 'Agus Setiawan', email: 'agus.setiawan@hospital.id' },
    role: 'Nurse',
    roleNames: ['Nurse'],
    hospital: 'RS Medika Utama',
    department: 'Emergency',
    status: 'Active',
    lastLogin: '28 Feb, 2026 06:30',
    createdAt: '15 Mar, 2025',
  },
  {
    id: '12',
    user: { avatar: '300-7.png', name: 'Rina Kusuma', email: 'rina.kusuma@hospital.id' },
    role: 'HR Manager',
    roleNames: ['HR Manager'],
    hospital: 'RS Harapan Kita',
    department: 'Human Resources',
    status: 'Active',
    lastLogin: '1 Mar, 2026 08:00',
    createdAt: '20 Mar, 2025',
  },
  {
    id: '13',
    user: { avatar: '300-8.png', name: 'Hendra Gunawan', email: 'hendra.gunawan@hospital.id' },
    role: 'IT Staff',
    roleNames: ['IT Staff'],
    hospital: 'RS Medika Utama',
    department: 'IT Department',
    status: 'Active',
    lastLogin: '28 Feb, 2026 13:00',
    createdAt: '25 Mar, 2025',
  },
  {
    id: '14',
    user: { avatar: '300-9.png', name: 'Putri Ayu', email: 'putri.ayu@hospital.id' },
    role: 'Receptionist',
    roleNames: ['Receptionist'],
    hospital: 'RS Harapan Kita',
    department: 'Front Office',
    status: 'Active',
    lastLogin: '1 Mar, 2026 07:15',
    createdAt: '1 Apr, 2025',
  },
  {
    id: '15',
    user: { avatar: '300-10.png', name: 'Dr. Irfan Hakim', email: 'irfan.hakim@hospital.id' },
    role: 'Doctor',
    roleNames: ['Doctor'],
    hospital: 'RS Medika Utama',
    department: 'Orthopedics',
    status: 'Active',
    lastLogin: '28 Feb, 2026 10:30',
    createdAt: '5 Apr, 2025',
  },
];

// ===== Status Badge Component =====
const StatusBadge = ({ status }: { status: string }) => {
  const variants: Record<string, { variant: 'primary' | 'destructive' | 'secondary' | 'outline'; label: string }> = {
    Active: { variant: 'primary', label: 'Active' },
    Inactive: { variant: 'secondary', label: 'Inactive' },
    Suspended: { variant: 'destructive', label: 'Suspended' },
  };
  const config = variants[status] || variants.Inactive;
  return (
    <Badge size="sm" variant={config.variant}>
      {config.label}
    </Badge>
  );
};

// ===== Role Badge Component =====
const RoleBadge = ({ role }: { role: string }) => {
  const colorMap: Record<string, string> = {
    'Super Admin': 'bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-400',
    'Hospital Admin': 'bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-400',
    Doctor: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-400',
    Nurse: 'bg-violet-100 text-violet-700 dark:bg-violet-950 dark:text-violet-400',
    Pharmacist: 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-400',
    'Lab Technician': 'bg-cyan-100 text-cyan-700 dark:bg-cyan-950 dark:text-cyan-400',
    Receptionist: 'bg-pink-100 text-pink-700 dark:bg-pink-950 dark:text-pink-400',
    Finance: 'bg-orange-100 text-orange-700 dark:bg-orange-950 dark:text-orange-400',
    'HR Manager': 'bg-green-100 text-green-700 dark:bg-green-950 dark:text-green-400',
    'IT Staff': 'bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-400',
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium ${colorMap[role] || 'bg-gray-100 text-gray-700'}`}>
      {role}
    </span>
  );
};

// ===== Add User Dialog =====
const AddUserDialog = ({ open, onOpenChange }: { open: boolean; onOpenChange: (v: boolean) => void }) => {
  const { data: hospitals } = useHospitals();
  const [formData, setFormData] = useState({
    fullName: '',
    email: '',
    phone: '',
    role: '',
    hospital: '',
    department: '',
    password: '',
    sendInvite: true,
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const createUser = useCreateUser();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      await createUser.mutateAsync({
        email: formData.email,
        full_name: formData.fullName,
        password: formData.password,
        hospital_id: formData.hospital,
        department: formData.department,
        role_names: formData.role ? [formData.role] : [],
      });
      onOpenChange(false);
      setFormData({
        fullName: '',
        email: '',
        phone: '',
        role: '',
        hospital: '',
        department: '',
        password: '',
        sendInvite: true,
      });
    } finally {
      setIsSubmitting(false);
    }
  };

// ===== MultiSelect Role Component =====
const RoleMultiSelect = ({ 
  value, 
  onChange, 
  roles 
}: { 
  value: string[]; 
  onChange: (roles: string[]) => void; 
  roles: Array<{ id: string; name: string; description?: string; metadata_json?: any }>;
}) => {
  const [open, setOpen] = useState(false);
  
  const selectedRoles = roles.filter(r => value.includes(r.name));
  
  const toggleRole = (roleName: string) => {
    if (value.includes(roleName)) {
      onChange(value.filter(r => r !== roleName));
    } else {
      onChange([...value, roleName]);
    }
  };
  
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <div className="relative">
          <Input
            placeholder="Select roles..."
            value={selectedRoles.map(r => r.name.replace(/_/g, ' ')).join(', ')}
            readOnly
            className="cursor-pointer"
            onClick={() => setOpen(true)}
          />
          <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 size-4 text-muted-foreground pointer-events-none" />
        </div>
      </PopoverTrigger>
      <PopoverContent className="w-[300px] p-0" align="start">
        <ScrollArea className="max-h-[250px]">
          <div className="p-2 space-y-1">
            {roles.map(role => {
              const isSelected = value.includes(role.name);
              const meta = role.metadata_json || {};
              const icon = meta.icon || 'Shield';
              const color = meta.color || 'gray';
              
              return (
                <div
                  key={role.id}
                  className={`flex items-center gap-3 p-2 rounded-md cursor-pointer transition-colors ${
                    isSelected ? 'bg-primary/10' : 'hover:bg-muted'
                  }`}
                  onClick={() => toggleRole(role.name)}
                >
                  <Checkbox
                    checked={isSelected}
                    onCheckedChange={() => toggleRole(role.name)}
                    onClick={(e) => e.stopPropagation()}
                  />
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium capitalize truncate">
                      {role.name.replace(/_/g, ' ')}
                    </div>
                    {role.description && (
                      <div className="text-xs text-muted-foreground truncate">
                        {role.description}
                      </div>
                    )}
                  </div>
                  {role.is_system && (
                    <Badge variant="secondary" className="text-xs">System</Badge>
                  )}
                </div>
              );
            })}
          </div>
        </ScrollArea>
      </PopoverContent>
    </Popover>
  );
};

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Add New User</DialogTitle>
          <DialogDescription>
            Create a new user account for the Hospital ERP system.
          </DialogDescription>
        </DialogHeader>
        <DialogBody>
          <form onSubmit={handleSubmit}>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="fullName">Full Name *</Label>
                <Input 
                  id="fullName" 
                  placeholder="Enter full name" 
                  value={formData.fullName}
                  onChange={(e) => setFormData({ ...formData, fullName: e.target.value })}
                  required
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="email">Email Address *</Label>
                <Input 
                  id="email" 
                  type="email" 
                  placeholder="user@hospital.id"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  required
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="phone">Phone Number</Label>
                <Input 
                  id="phone" 
                  placeholder="+62 xxx xxxx xxxx"
                  value={formData.phone}
                  onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="role">Role *</Label>
                <Select value={formData.role} onValueChange={(v) => setFormData({ ...formData, role: v })}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select role" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="super_admin">Super Admin</SelectItem>
                    <SelectItem value="hospital_admin">Hospital Admin</SelectItem>
                    <SelectItem value="doctor">Doctor</SelectItem>
                    <SelectItem value="nurse">Nurse</SelectItem>
                    <SelectItem value="pharmacist">Pharmacist</SelectItem>
                    <SelectItem value="lab_tech">Lab Technician</SelectItem>
                    <SelectItem value="receptionist">Receptionist</SelectItem>
                    <SelectItem value="finance">Finance</SelectItem>
                    <SelectItem value="hr_manager">HR Manager</SelectItem>
                    <SelectItem value="it_staff">IT Staff</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="hospital">Hospital *</Label>
                <Select value={formData.hospital} onValueChange={(v) => setFormData({ ...formData, hospital: v === 'no-hospital' ? '' : v })}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select hospital" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="no-hospital">All Hospitals (None)</SelectItem>
                    {hospitals?.map(hospital => (
                      <SelectItem key={hospital.id} value={hospital.id}>{hospital.name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="department">Department *</Label>
                <Select value={formData.department} onValueChange={(v) => setFormData({ ...formData, department: v })}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select department" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="it">IT Department</SelectItem>
                    <SelectItem value="admin">Administration</SelectItem>
                    <SelectItem value="radiology">Radiology</SelectItem>
                    <SelectItem value="icu">ICU</SelectItem>
                    <SelectItem value="pharmacy">Pharmacy</SelectItem>
                    <SelectItem value="lab">Laboratory</SelectItem>
                    <SelectItem value="frontoffice">Front Office</SelectItem>
                    <SelectItem value="finance">Finance & Billing</SelectItem>
                    <SelectItem value="hr">Human Resources</SelectItem>
                    <SelectItem value="er">Emergency</SelectItem>
                    <SelectItem value="cardiology">Cardiology</SelectItem>
                    <SelectItem value="orthopedics">Orthopedics</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="flex flex-col gap-1.5 sm:col-span-2">
                <Label htmlFor="password">Temporary Password *</Label>
                <Input 
                  id="password" 
                  type="password" 
                  placeholder="Set temporary password"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  required
                />
                <span className="text-xs text-muted-foreground">
                  User will be prompted to change this on first login.
                </span>
              </div>
              <div className="flex items-center gap-2 sm:col-span-2">
                <Switch 
                  id="sendInvite" 
                  size="sm" 
                  checked={formData.sendInvite}
                  onCheckedChange={(checked) => setFormData({ ...formData, sendInvite: checked })}
                />
                <Label htmlFor="sendInvite" className="text-sm">
                  Send invitation email to user
                </Label>
              </div>
            </div>
          </form>
        </DialogBody>
        <DialogFooter>
          <DialogClose asChild>
            <Button variant="outline">Cancel</Button>
          </DialogClose>
          <Button onClick={handleSubmit} disabled={isSubmitting}>
            {isSubmitting ? 'Creating...' : 'Create User'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// ===== Edit User Dialog =====
const EditUserDialog = ({ open, onOpenChange, user }: { open: boolean; onOpenChange: (v: boolean) => void; user: IData | null }) => {
  const { data: hospitals } = useHospitals();
  const [formData, setFormData] = useState({
    fullName: user?.user.name || '',
    email: user?.user.email || '',
    role: user?.role.toLowerCase().replace(/\s/g, '_') || '',
    hospital: user?.hospitalId || '',
    department: user?.department || '',
    status: user?.status.toLowerCase() || 'active',
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isResetting, setIsResetting] = useState(false);
  const updateUser = useUpdateUser();
  const resetPassword = useResetPassword();

  React.useEffect(() => {
    if (user) {
      setFormData({
        fullName: user.user.name,
        email: user.user.email,
        role: user.role.toLowerCase().replace(/\s/g, '_'),
        hospital: user.hospitalId || '',
        department: user.department,
        status: user.status.toLowerCase(),
      });
    }
  }, [user]);

  const handleResetPassword = async () => {
    if (!user) return;
    setIsResetting(true);
    try {
      await resetPassword.mutateAsync(user.id);
    } finally {
      setIsResetting(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setIsSubmitting(true);
    try {
      await updateUser.mutateAsync({
        userId: user.id,
        user: {
          full_name: formData.fullName,
          is_active: formData.status === 'active',
          role_names: formData.role ? [formData.role] : undefined,
          hospital_id: formData.hospital === '' ? null : (formData.hospital || undefined),
        },
      });
      onOpenChange(false);
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!user) return null;
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Edit User</DialogTitle>
          <DialogDescription>
            Update user details for {user.user.name}.
          </DialogDescription>
        </DialogHeader>
        <DialogBody>
          <form onSubmit={handleSubmit}>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="editName">Full Name *</Label>
                <Input 
                  id="editName" 
                  value={formData.fullName}
                  onChange={(e) => setFormData({ ...formData, fullName: e.target.value })}
                  required
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="editEmail">Email Address *</Label>
                <Input 
                  id="editEmail" 
                  type="email" 
                  value={formData.email}
                  disabled
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="editRole">Role *</Label>
                <Select value={formData.role} onValueChange={(v) => setFormData({ ...formData, role: v })}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="super_admin">Super Admin</SelectItem>
                    <SelectItem value="hospital_admin">Hospital Admin</SelectItem>
                    <SelectItem value="doctor">Doctor</SelectItem>
                    <SelectItem value="nurse">Nurse</SelectItem>
                    <SelectItem value="pharmacist">Pharmacist</SelectItem>
                    <SelectItem value="lab_technician">Lab Technician</SelectItem>
                    <SelectItem value="receptionist">Receptionist</SelectItem>
                    <SelectItem value="finance">Finance</SelectItem>
                    <SelectItem value="hr_manager">HR Manager</SelectItem>
                    <SelectItem value="it_staff">IT Staff</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="editHospital">Hospital *</Label>
                <Select value={formData.hospital} onValueChange={(v) => setFormData({ ...formData, hospital: v === 'no-hospital' ? '' : v })}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="no-hospital">All Hospitals (None)</SelectItem>
                    {hospitals?.map(hospital => (
                      <SelectItem key={hospital.id} value={hospital.id}>{hospital.name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="editDept">Department *</Label>
                <Input 
                  id="editDept" 
                  value={formData.department}
                  onChange={(e) => setFormData({ ...formData, department: e.target.value })}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="editStatus">Status *</Label>
                <Select value={formData.status} onValueChange={(v) => setFormData({ ...formData, status: v })}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="active">Active</SelectItem>
                    <SelectItem value="inactive">Inactive</SelectItem>
                    <SelectItem value="suspended">Suspended</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </form>
        </DialogBody>
        <DialogFooter className="sm:justify-between w-full">
          <Button type="button" variant="outline" onClick={handleResetPassword} disabled={isResetting}>
            <Key className="size-4 mr-2" />
            {isResetting ? 'Resetting...' : 'Reset Password'}
          </Button>
          <div className="flex items-center gap-2">
            <DialogClose asChild>
              <Button variant="outline">Cancel</Button>
            </DialogClose>
            <Button onClick={handleSubmit} disabled={isSubmitting}>
              {isSubmitting ? 'Saving...' : 'Save Changes'}
            </Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// ===== Delete User Dialog =====
const DeleteUserDialog = ({ open, onOpenChange, user }: { open: boolean; onOpenChange: (v: boolean) => void; user: IData | null }) => {
  const [isDeleting, setIsDeleting] = useState(false);
  const deleteUser = useDeleteUser();

  const handleDelete = async () => {
    if (!user) return;
    setIsDeleting(true);
    try {
      await deleteUser.mutateAsync(user.id);
      onOpenChange(false);
    } finally {
      setIsDeleting(false);
    }
  };

  if (!user) return null;
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Delete User</DialogTitle>
          <DialogDescription>
            Are you sure you want to delete <strong>{user.user.name}</strong>? This action cannot be undone.
          </DialogDescription>
        </DialogHeader>
        <DialogBody>
          <div className="rounded-lg border border-destructive/20 bg-destructive/5 p-4 text-sm text-destructive">
            <strong>Warning:</strong> All data associated with this user will be permanently removed, including activity logs and assigned permissions.
          </div>
        </DialogBody>
        <DialogFooter>
          <DialogClose asChild>
            <Button variant="outline">Cancel</Button>
          </DialogClose>
          <Button variant="destructive" onClick={handleDelete} disabled={isDeleting}>
            {isDeleting ? 'Deleting...' : 'Delete User'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// ===== User Detail Dialog =====
const UserDetailDialog = ({ open, onOpenChange, user }: { open: boolean; onOpenChange: (v: boolean) => void; user: IData | null }) => {
  const { data: activityLogs, isLoading: loadingLogs } = useUserActivityLogs(user?.id || '');
  const { data: permissions, isLoading: loadingPerms } = useUserPermissions(user?.id || '');
  const resetPassword = useResetPassword();
  const [isResetting, setIsResetting] = useState(false);

  const handleResetPassword = async () => {
    if (!user) return;
    setIsResetting(true);
    try {
      await resetPassword.mutateAsync(user.id);
    } finally {
      setIsResetting(false);
    }
  };

  if (!user) return null;

  const actionLabels: Record<string, string> = {
    'user.created': 'Created',
    'user.updated': 'Updated',
    'user.deleted': 'Deleted',
    'password.reset': 'Password Reset',
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-hidden">
        <DialogHeader>
          <DialogTitle>User Details</DialogTitle>
          <DialogDescription>
            View user information, activity logs, and permissions
          </DialogDescription>
        </DialogHeader>
        <DialogBody className="overflow-y-auto max-h-[70vh]">
          <Tabs defaultValue="profile" className="w-full">
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="profile">Profile</TabsTrigger>
              <TabsTrigger value="activity">Activity Logs</TabsTrigger>
              <TabsTrigger value="permissions">Permissions</TabsTrigger>
            </TabsList>
            
            <TabsContent value="profile" className="space-y-4 mt-4">
              <div className="flex items-center gap-4">
                <img
                  src={toAbsoluteUrl(`/media/avatars/${user.user.avatar}`)}
                  className="size-16 rounded-full"
                  alt={user.user.name}
                />
                <div>
                  <h3 className="text-lg font-semibold">{user.user.name}</h3>
                  <p className="text-muted-foreground">{user.user.email}</p>
                </div>
                <StatusBadge status={user.status} />
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-muted-foreground">Role</Label>
                  <p className="font-medium">{user.role}</p>
                </div>
                <div>
                  <Label className="text-muted-foreground">Department</Label>
                  <p className="font-medium">{user.department}</p>
                </div>
                <div>
                  <Label className="text-muted-foreground">Created At</Label>
                  <p className="font-medium">{user.createdAt}</p>
                </div>
                <div>
                  <Label className="text-muted-foreground">Status</Label>
                  <p className="font-medium">{user.status}</p>
                </div>
              </div>

              <div className="pt-4 border-t">
                <Button variant="outline" onClick={handleResetPassword} disabled={isResetting}>
                  <Key className="size-4 mr-2" />
                  {isResetting ? 'Resetting...' : 'Reset Password'}
                </Button>
              </div>
            </TabsContent>
            
            <TabsContent value="activity" className="mt-4">
              {loadingLogs ? (
                <div className="text-center py-8 text-muted-foreground">Loading activity logs...</div>
              ) : activityLogs && activityLogs.length > 0 ? (
                <div className="space-y-3">
                  {activityLogs.map((log) => (
                    <div key={log.id} className="flex items-start gap-3 p-3 border rounded-lg">
                      <div className="flex-1">
                        <p className="font-medium">{actionLabels[log.action] || log.action}</p>
                        {log.details && <p className="text-sm text-muted-foreground">{log.details}</p>}
                      </div>
                      <span className="text-xs text-muted-foreground">
                        {new Date(log.created_at).toLocaleString()}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-muted-foreground">No activity logs found</div>
              )}
            </TabsContent>
            
            <TabsContent value="permissions" className="mt-4">
              {loadingPerms ? (
                <div className="text-center py-8 text-muted-foreground">Loading permissions...</div>
              ) : permissions ? (
                <div className="space-y-4">
                  <div>
                    <Label className="text-muted-foreground mb-2 block">Roles</Label>
                    <div className="flex flex-wrap gap-2">
                      {permissions.roles.map((role) => (
                        <Badge key={role.id} variant="outline">
                          <Shield className="size-3 mr-1" />
                          {role.name}
                        </Badge>
                      ))}
                    </div>
                  </div>
                  <div>
                    <Label className="text-muted-foreground mb-2 block">Permissions ({permissions.permissions.length})</Label>
                    <div className="flex flex-wrap gap-2">
                      {permissions.permissions.map((perm) => (
                        <Badge key={perm.id} variant="secondary">
                          {perm.name}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="text-center py-8 text-muted-foreground">No permissions found</div>
              )}
            </TabsContent>
          </Tabs>
        </DialogBody>
        <DialogFooter>
          <DialogClose asChild>
            <Button variant="outline">Close</Button>
          </DialogClose>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// ===== Main Users Component =====
const Users = () => {
  const [pagination, setPagination] = useState<PaginationState>({ pageIndex: 0, pageSize: 10 });
  const [sorting, setSorting] = useState<SortingState>([{ id: 'user', desc: false }]);
  const [rowSelection, setRowSelection] = useState<RowSelectionState>({});
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStatuses, setSelectedStatuses] = useState<string[]>([]);
  const [selectedRoles, setSelectedRoles] = useState<string[]>([]);
  const [selectedDepartments, setSelectedDepartments] = useState<string[]>([]);
  const [addOpen, setAddOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [detailOpen, setDetailOpen] = useState(false);
  const [selectedUser, setSelectedUser] = useState<IData | null>(null);

  const exportUsers = useExportUsers();
  const { data: apiUsers, isLoading, isError } = useUsers();

  const tableData = useMemo(() => {
    if (!apiUsers) return data;
    return apiUsers.map(mapApiUserToIData);
  }, [apiUsers]);

  const availableRoles = useMemo(() => {
    const roles = new Set(tableData.map(u => u.role).filter(Boolean));
    return Array.from(roles);
  }, [tableData]);

  const availableDepartments = useMemo(() => {
    const depts = new Set(tableData.map(u => u.department).filter(d => d && d !== '-'));
    return Array.from(depts);
  }, [tableData]);

  const filteredData = useMemo(() => {
    let filtered = tableData;

    if (selectedStatuses.length > 0) {
      filtered = filtered.filter((item) => selectedStatuses.includes(item.status));
    }
    if (selectedRoles.length > 0) {
      filtered = filtered.filter((item) => selectedRoles.includes(item.role));
    }
    if (selectedDepartments.length > 0) {
      filtered = filtered.filter((item) => selectedDepartments.includes(item.department));
    }
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      filtered = filtered.filter(
        (item) =>
          item.user.name.toLowerCase().includes(q) ||
          item.user.email.toLowerCase().includes(q) ||
          item.role.toLowerCase().includes(q) ||
          item.hospital.toLowerCase().includes(q) ||
          item.department.toLowerCase().includes(q),
      );
    }
    return filtered;
  }, [searchQuery, selectedStatuses, selectedRoles, selectedDepartments, tableData]);

  const statusCounts = useMemo(() => {
    return tableData.reduce((acc, item) => {
      acc[item.status] = (acc[item.status] || 0) + 1;
      return acc;
    }, {} as Record<string, number>);
  }, [tableData]);

  const handleStatusChange = (checked: boolean, value: string) => {
    setSelectedStatuses((prev = []) =>
      checked ? [...prev, value] : prev.filter((v) => v !== value),
    );
  };

  const columns = useMemo<ColumnDef<IData>[]>(
    () => [
      {
        accessorKey: 'id',
        header: () => <DataGridTableRowSelectAll />,
        cell: ({ row }) => <DataGridTableRowSelect row={row} />,
        enableSorting: false,
        enableHiding: false,
        enableResizing: false,
        size: 51,
      },
      {
        id: 'user',
        accessorFn: (row) => row.user.name,
        header: ({ column }) => <DataGridColumnHeader title="User" column={column} />,
        cell: ({ row }) => (
          <div className="flex items-center gap-2.5">
            <img
              src={toAbsoluteUrl(`/media/avatars/${row.original.user.avatar}`)}
              className="size-8 rounded-full shrink-0"
              alt={row.original.user.name}
            />
            <div className="flex flex-col">
              <Link className="font-medium text-mono hover:text-primary-active mb-px" to="#">
                {row.original.user.name}
              </Link>
              <span className="text-xs text-secondary-foreground">
                {row.original.user.email}
              </span>
            </div>
          </div>
        ),
        size: 260,
      },
      {
        id: 'role',
        accessorFn: (row) => row.role,
        header: ({ column }) => <DataGridColumnHeader title="Role" column={column} />,
        cell: ({ row }) => <RoleBadge role={row.original.role} />,
        size: 160,
      },
      {
        id: 'hospital',
        accessorFn: (row) => row.hospital,
        header: ({ column }) => <DataGridColumnHeader title="Hospital" column={column} />,
        cell: ({ row }) => (
          <span className="text-sm text-foreground">{row.original.hospital}</span>
        ),
        size: 170,
      },
      {
        id: 'department',
        accessorFn: (row) => row.department,
        header: ({ column }) => <DataGridColumnHeader title="Department" column={column} />,
        cell: ({ row }) => (
          <span className="text-sm text-secondary-foreground">{row.original.department}</span>
        ),
        size: 150,
      },
      {
        id: 'status',
        accessorFn: (row) => row.status,
        header: ({ column }) => <DataGridColumnHeader title="Status" column={column} />,
        cell: ({ row }) => <StatusBadge status={row.original.status} />,
        size: 120,
      },
      {
        id: 'lastLogin',
        accessorFn: (row) => row.lastLogin,
        header: ({ column }) => <DataGridColumnHeader title="Last Login" column={column} />,
        cell: ({ row }) => (
          <span className="text-sm text-secondary-foreground">{row.original.lastLogin}</span>
        ),
        size: 170,
      },
      {
        id: 'actions',
        header: () => <span className="text-sm font-medium">Actions</span>,
        enableSorting: false,
        cell: ({ row }) => {
          return (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                  <MoreHorizontal className="size-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem
                  onClick={() => {
                    setSelectedUser(row.original);
                    setEditOpen(true);
                  }}
                >
                  <Edit className="size-3.5 mr-2" />
                  Edit User
                </DropdownMenuItem>
                <DropdownMenuItem
                  onClick={() => {
                    setSelectedUser(row.original);
                    setDetailOpen(true);
                  }}
                >
                  <Eye className="size-3.5 mr-2" />
                  View Details
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuSub>
                  <DropdownMenuSubTrigger>
                    <Shield className="size-3.5 mr-2" />
                    Assign Role
                  </DropdownMenuSubTrigger>
                  <DropdownMenuSubContent>
                    {['super_admin', 'hospital_admin', 'doctor', 'nurse', 'pharmacist', 'finance', 'hr_manager'].map((role) => (
                      <DropdownMenuItem key={role} onClick={() => {
                        setSelectedUser(row.original);
                      }}>
                        {role.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                      </DropdownMenuItem>
                    ))}
                  </DropdownMenuSubContent>
                </DropdownMenuSub>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  className="text-destructive focus:text-destructive"
                  onClick={() => {
                    setSelectedUser(row.original);
                    setDeleteOpen(true);
                  }}
                >
                  <Trash2 className="size-3.5 mr-2" />
                  Delete User
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          );
        },
        size: 80,
      },
    ],
    [],
  );

  const table = useReactTable({
    columns,
    data: filteredData,
    pageCount: Math.ceil((filteredData?.length || 0) / pagination.pageSize),
    getRowId: (row: IData) => String(row.id),
    state: { pagination, sorting, rowSelection },
    columnResizeMode: 'onChange',
    onPaginationChange: setPagination,
    onSortingChange: setSorting,
    enableRowSelection: true,
    onRowSelectionChange: setRowSelection,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  const Toolbar = () => {
    const { table } = useDataGrid();
    return (
      <CardToolbar>
        <Popover>
          <PopoverTrigger asChild>
            <Button variant="outline" size="sm">
              <Filter className="size-4" />
              Filters
              {(selectedStatuses.length + selectedRoles.length + selectedDepartments.length) > 0 && (
                <Badge size="sm" variant="secondary" className="ml-1">
                  {selectedStatuses.length + selectedRoles.length + selectedDepartments.length}
                </Badge>
              )}
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-72 p-3" align="end">
            <div className="space-y-4">
              <div>
                <div className="text-sm font-medium mb-2">Status</div>
                {['Active', 'Inactive', 'Suspended'].map((status) => (
                  <label key={status} className="flex items-center gap-2 text-sm mb-1">
                    <Checkbox
                      checked={selectedStatuses.includes(status)}
                      onCheckedChange={(checked) =>
                        handleStatusChange(!!checked, status)
                      }
                    />
                    <span>{status}</span>
                    <Badge size="sm" variant="outline" className="ml-auto">
                      {statusCounts[status] || 0}
                    </Badge>
                  </label>
                ))}
              </div>
              
              <div>
                <div className="text-sm font-medium mb-2">Role</div>
                {availableRoles.slice(0, 5).map((role) => (
                  <label key={role} className="flex items-center gap-2 text-sm mb-1">
                    <Checkbox
                      checked={selectedRoles.includes(role)}
                      onCheckedChange={(checked) => {
                        setSelectedRoles(prev => 
                          checked ? [...prev, role] : prev.filter(r => r !== role)
                        );
                      }}
                    />
                    <span>{role}</span>
                  </label>
                ))}
              </div>

              <div>
                <div className="text-sm font-medium mb-2">Department</div>
                {availableDepartments.slice(0, 5).map((dept) => (
                  <label key={dept} className="flex items-center gap-2 text-sm mb-1">
                    <Checkbox
                      checked={selectedDepartments.includes(dept)}
                      onCheckedChange={(checked) => {
                        setSelectedDepartments(prev => 
                          checked ? [...prev, dept] : prev.filter(d => d !== dept)
                        );
                      }}
                    />
                    <span>{dept}</span>
                  </label>
                ))}
              </div>

              {(selectedStatuses.length + selectedRoles.length + selectedDepartments.length) > 0 && (
                <Button
                  variant="ghost"
                  size="sm"
                  className="w-full"
                  onClick={() => {
                    setSelectedStatuses([]);
                    setSelectedRoles([]);
                    setSelectedDepartments([]);
                  }}
                >
                  Clear All Filters
                </Button>
              )}
            </div>
          </PopoverContent>
        </Popover>
        <DataGridColumnVisibility
          table={table}
          trigger={
            <Button variant="outline" size="sm">
              <Settings2 className="size-4" />
              Columns
            </Button>
          }
        />
      </CardToolbar>
    );
  };

  return (
    <>
      <DataGrid table={table} recordCount={filteredData.length}>
        <Card>
          <CardHeader>
            <CardHeading>
              <div className="flex items-center gap-2.5">
                <div className="relative">
                  <Search className="size-4 text-muted-foreground absolute start-3 top-1/2 -translate-y-1/2" />
                  <Input
                    placeholder="Search users..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-56 ps-9"
                  />
                  {searchQuery && (
                    <button
                      className="absolute end-3 top-1/2 -translate-y-1/2"
                      onClick={() => setSearchQuery('')}
                    >
                      <X className="size-3.5 text-muted-foreground" />
                    </button>
                  )}
                </div>
              </div>
            </CardHeading>
            <CardToolbar>
              <Button size="sm" onClick={() => setAddOpen(true)}>
                <Plus className="size-4" />
                Add User
              </Button>
              <Button variant="outline" size="sm" onClick={() => exportUsers.mutate()}>
                <Download className="size-4" />
                Export
              </Button>
              <Button variant="outline" size="sm">
                <Upload className="size-4" />
                Import
              </Button>
              <Toolbar />
            </CardToolbar>
          </CardHeader>
          <CardTable>
            <ScrollArea>
              <DataGridTable />
              <ScrollBar orientation="horizontal" />
            </ScrollArea>
          </CardTable>
          <CardFooter>
            <DataGridPagination />
          </CardFooter>
        </Card>
      </DataGrid>

      <AddUserDialog open={addOpen} onOpenChange={setAddOpen} />
      <EditUserDialog open={editOpen} onOpenChange={setEditOpen} user={selectedUser} />
      <DeleteUserDialog open={deleteOpen} onOpenChange={setDeleteOpen} user={selectedUser} />
      <UserDetailDialog open={detailOpen} onOpenChange={setDetailOpen} user={selectedUser} />
    </>
  );
};

export { Users };
