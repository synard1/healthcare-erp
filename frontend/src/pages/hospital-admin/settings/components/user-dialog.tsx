import { useEffect, useState, useMemo } from 'react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Checkbox } from '@/components/ui/checkbox';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Separator } from '@/components/ui/separator';
import { Badge } from '@/components/ui/badge';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useCreateUser, useUpdateUser } from '@/lib/api/users';
import { useRoles } from '@/lib/api/roles';
import type { UserCreate, UserUpdate, User } from '@/lib/types/user';
import { useAuth } from '@/auth/context/auth-context';
import { toast } from 'sonner';
import { Loader2, Mail, User as UserIcon, Lock, Shield, CheckCircle, XCircle, AlertCircle } from 'lucide-react';

const userSchema = z.object({
  email: z.string().email('Email tidak valid').min(1, 'Email wajib diisi'),
  full_name: z.string().min(1, 'Nama lengkap wajib diisi'),
  password: z.string().min(6, 'Password minimal 6 karakter').optional().or(z.literal('')),
  is_active: z.boolean().default(true),
  role_ids: z.array(z.string()).min(1, 'Pilih setidaknya satu peran'),
});

type UserFormData = z.infer<typeof userSchema>;

interface UserDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  user?: User | null;
  onSuccess?: () => void;
}

export function UserDialog({ open, onOpenChange, mode, user, onSuccess }: UserDialogProps) {
  const createMutation = useCreateUser();
  const updateMutation = useUpdateUser();
  const { data: rolesData, isLoading: rolesLoading } = useRoles();
  const { user: currentUser } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
    reset,
    setValue,
    watch,
  } = useForm<UserFormData>({
    resolver: zodResolver(userSchema),
    defaultValues: {
      email: user?.email || '',
      full_name: user?.full_name || '',
      password: '',
      is_active: user?.is_active ?? true,
      role_ids: user?.roles?.map(r => r.id) || [],
    },
  });

  const selectedRoles = watch('role_ids');
  const passwordValue = watch('password');

  // Filter roles: non-superadmin users cannot see or assign superadmin role
  const filteredRoles = useMemo(() => {
    if (!rolesData) return [];
    const isCurrentUserSuperadmin = currentUser?.role_names?.includes('superadmin') ||
                                     currentUser?.roles?.some((r: any) => r.name === 'superadmin') ||
                                     currentUser?.is_admin === true;
    if (isCurrentUserSuperadmin) {
      return rolesData;
    }
    // Exclude superadmin role for non-superadmin users
    return rolesData.filter(role => role.name !== 'superadmin');
  }, [rolesData, currentUser]);

  const passwordStrength = useMemo(() => {
    if (!passwordValue) return { score: 0, label: '', color: '' };

    let score = 0;
    if (passwordValue.length >= 6) score++;
    if (passwordValue.length >= 10) score++;
    if (/[a-z]/.test(passwordValue) && /[A-Z]/.test(passwordValue)) score++;
    if (/\d/.test(passwordValue)) score++;
    if (/[^a-zA-Z0-9]/.test(passwordValue)) score++;

    if (score <= 2) return { score, label: 'Lemah', color: 'bg-red-500' };
    if (score === 3 || score === 4) return { score, label: 'Sedang', color: 'bg-yellow-500' };
    return { score, label: 'Kuat', color: 'bg-green-500' };
  }, [passwordValue]);

  useEffect(() => {
    if (open) {
      reset({
        email: user?.email || '',
        full_name: user?.full_name || '',
        password: '',
        is_active: user?.is_active ?? true,
        role_ids: user?.roles?.map(r => r.id) || [],
      });
    }
  }, [open, user, reset]);

  const onSubmit = async (data: UserFormData) => {
    try {
      const payload: UserCreate | UserUpdate = {
        ...data,
        hospital_id: currentUser?.hospital_id || undefined,
      };

      // Remove password if empty in edit mode
      if (mode === 'edit' && !data.password) {
        delete payload.password;
      }

      if (mode === 'create') {
        await createMutation.mutateAsync(payload as UserCreate);
        toast.success('Pengguna berhasil dibuat');
      } else if (user) {
        await updateMutation.mutateAsync({ id: user.id, data: payload as UserUpdate });
        toast.success('Pengguna berhasil diperbarui');
      }

      onOpenChange(false);
      if (onSuccess) {
        onSuccess();
      }
      reset();
    } catch (error: any) {
      console.error('Error submitting user:', error);
      const message = error?.response?.data?.detail || 'Gagal menyimpan pengguna';
      toast.error(message);
    }
  };

  const handleRoleToggle = (roleId: string, checked: boolean) => {
    if (checked) {
      setValue('role_ids', [...selectedRoles, roleId]);
    } else {
      setValue('role_ids', selectedRoles.filter(id => id !== roleId));
    }
  };

  const getRoleBadgeVariant = (roleName: string) => {
    if (roleName === 'superadmin') return 'destructive';
    if (roleName === 'hospital_admin') return 'default';
    return 'secondary';
  };

  if (rolesLoading) {
    return (
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent className="max-w-4xl max-h-[90vh] flex items-center justify-center">
          <div className="flex flex-col items-center gap-4 py-12">
            <Loader2 className="w-8 h-8 animate-spin text-primary" />
            <p className="text-sm text-muted-foreground">Memuat data peran...</p>
          </div>
        </DialogContent>
      </Dialog>
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto p-0">
        <DialogHeader className="px-8 pt-8 pb-4 border-b bg-gradient-to-r from-muted/50 to-muted/20">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
              <UserIcon className="h-6 w-6 text-primary" />
            </div>
            <div>
              <DialogTitle className="text-xl">
                {mode === 'create' ? 'Tambah Pengguna Baru' : 'Edit Pengguna'}
              </DialogTitle>
              <DialogDescription className="mt-1">
                {mode === 'create'
                  ? 'Buat akun pengguna baru dengan akses ke sistem'
                  : 'Perbarui informasi dan peran pengguna'}
              </DialogDescription>
            </div>
          </div>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="p-8">
          <Tabs defaultValue="account" className="w-full">
            <TabsList className="grid w-full grid-cols-2 mb-6">
              <TabsTrigger value="account" className="gap-2">
                <UserIcon className="h-4 w-4" />
                Informasi Akun
              </TabsTrigger>
              <TabsTrigger value="roles" className="gap-2">
                <Shield className="h-4 w-4" />
                Peran & Izin
              </TabsTrigger>
            </TabsList>

            <TabsContent value="account" className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Email */}
                <div className="space-y-2.5">
                  <Label htmlFor="email" className="text-sm font-medium flex items-center gap-2">
                    <Mail className="h-4 w-4 text-muted-foreground" />
                    Email Address
                  </Label>
                  <Input
                    id="email"
                    type="email"
                    {...register('email')}
                    placeholder="user@example.com"
                    disabled={mode === 'edit'}
                    className={errors.email ? 'border-red-500 focus-visible:ring-red-500' : ''}
                  />
                  {errors.email && (
                    <div className="flex items-center gap-1.5 text-sm text-red-600">
                      <XCircle className="h-4 w-4" />
                      <span>{errors.email.message}</span>
                    </div>
                  )}
                  <p className="text-xs text-muted-foreground">
                    Email yang valid akan digunakan untuk login
                  </p>
                </div>

                {/* Full Name */}
                <div className="space-y-2.5">
                  <Label htmlFor="full_name" className="text-sm font-medium flex items-center gap-2">
                    <UserIcon className="h-4 w-4 text-muted-foreground" />
                    Nama Lengkap
                  </Label>
                  <Input
                    id="full_name"
                    {...register('full_name')}
                    placeholder="John Doe"
                    className={errors.full_name ? 'border-red-500 focus-visible:ring-red-500' : ''}
                  />
                  {errors.full_name && (
                    <div className="flex items-center gap-1.5 text-sm text-red-600">
                      <XCircle className="h-4 w-4" />
                      <span>{errors.full_name.message}</span>
                    </div>
                  )}
                </div>

                {/* Password */}
                <div className="space-y-2.5">
                  <Label htmlFor="password" className="text-sm font-medium flex items-center gap-2">
                    <Lock className="h-4 w-4 text-muted-foreground" />
                    {mode === 'create' ? 'Password' : 'Password Baru (Opsional)'}
                  </Label>
                  <div className="relative">
                    <Input
                      id="password"
                      type="password"
                      {...register('password')}
                      placeholder={mode === 'create' ? 'Minimal 6 karakter' : '••••••••'}
                      className={errors.password ? 'border-red-500 focus-visible:ring-red-500' : ''}
                    />
                    {passwordValue && passwordStrength.score > 0 && (
                      <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-muted overflow-hidden rounded-b-md">
                        <div
                          className={`h-full ${passwordStrength.color} transition-all duration-300`}
                          style={{ width: `${(passwordStrength.score / 5) * 100}%` }}
                        />
                      </div>
                    )}
                  </div>
                  {errors.password ? (
                    <div className="flex items-center gap-1.5 text-sm text-red-600">
                      <XCircle className="h-4 w-4" />
                      <span>{errors.password.message}</span>
                    </div>
                  ) : passwordValue && passwordStrength.score > 0 ? (
                    <div className="flex items-center gap-1.5 text-sm">
                      {passwordStrength.score >= 4 ? (
                        <CheckCircle className="h-4 w-4 text-green-600" />
                      ) : (
                        <AlertCircle className="h-4 w-4 text-yellow-600" />
                      )}
                      <span className={passwordStrength.score >= 4 ? 'text-green-600' : 'text-yellow-600'}>
                        Kekuatan password: {passwordStrength.label}
                      </span>
                    </div>
                  ) : null}
                  <p className="text-xs text-muted-foreground">
                    {mode === 'create'
                      ? 'Minimal 6 karakter untuk keamanan yang baik'
                      : 'Kosongkan jika tidak ingin mengubah password'}
                  </p>
                </div>

                {/* Active Status */}
                <div className="space-y-2.5">
                  <Label className="text-sm font-medium">Status Akun</Label>
                  <div className="flex items-center justify-between rounded-lg border p-4 bg-muted/20">
                    <div className="space-y-1">
                      <p className="text-sm font-medium">
                        {watch('is_active') ? 'Aktif' : 'Nonaktif'}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {watch('is_active')
                          ? 'Pengguna dapat masuk ke sistem'
                          : 'Pengguna tidak dapat mengakses sistem'}
                      </p>
                    </div>
                    <Switch
                      checked={watch('is_active')}
                      onCheckedChange={(checked) => setValue('is_active', checked)}
                    />
                  </div>
                </div>
              </div>
            </TabsContent>

            <TabsContent value="roles" className="space-y-6">
              <div className="space-y-4">
                <div className="flex items-start gap-3 rounded-lg border p-4 bg-muted/20">
                  <Shield className="h-5 w-5 text-primary mt-0.5" />
                  <div className="space-y-1">
                    <p className="text-sm font-medium">Pilih Peran</p>
                    <p className="text-xs text-muted-foreground">
                      Pilih minimal satu peran untuk memberikan akses ke sistem. Peran menentukan izin dan kemampuan yang dimiliki pengguna.
                    </p>
                  </div>
                </div>

                {selectedRoles.length === 0 && errors.role_ids && (
                  <div className="rounded-lg bg-destructive/10 p-4 border border-destructive/20">
                    <div className="flex items-center gap-2 text-destructive">
                      <XCircle className="h-5 w-5" />
                      <span className="font-medium">Pilih setidaknya satu peran</span>
                    </div>
                  </div>
                )}

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {filteredRoles?.map((role) => {
                    const isChecked = selectedRoles.includes(role.id);
                    return (
                      <div
                        key={role.id}
                        className={`relative rounded-lg border-2 p-4 cursor-pointer transition-all ${
                          isChecked
                            ? 'border-primary bg-primary/5'
                            : 'border-border hover:border-primary/50 hover:bg-muted/10'
                        }`}
                        onClick={() => handleRoleToggle(role.id, !isChecked)}
                      >
                        <div className="flex items-start gap-3">
                          <Checkbox
                            id={`role-${role.id}`}
                            checked={isChecked}
                            onCheckedChange={(checked) => handleRoleToggle(role.id, checked as boolean)}
                            className="mt-1"
                          />
                          <div className="grid gap-1.5 flex-1">
                            <div className="flex items-center gap-2">
                              <label
                                htmlFor={`role-${role.id}`}
                                className="text-sm font-semibold leading-none cursor-pointer"
                                onClick={(e) => e.stopPropagation()}
                              >
                                {role.name}
                              </label>
                              <Badge variant={getRoleBadgeVariant(role.name)} className="text-[10px] h-4 px-1.5">
                                {role.name.replace('_', ' ')}
                              </Badge>
                            </div>
                            {role.description && (
                              <p className="text-xs text-muted-foreground leading-relaxed">
                                {role.description}
                              </p>
                            )}
                            {isChecked && (
                              <div className="flex items-center gap-1 mt-2">
                                <CheckCircle className="h-3.5 w-3.5 text-primary" />
                                <span className="text-xs text-primary font-medium">Dipilih</span>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                  {filteredRoles && filteredRoles.length === 0 && (
                    <div className="col-span-2 text-center py-8 text-muted-foreground">
                      <Shield className="h-12 w-12 mx-auto mb-3 opacity-50" />
                      <p>Tidak ada peran tersedia</p>
                    </div>
                  )}
                </div>
              </div>
            </TabsContent>
          </Tabs>

          <Separator className="my-6" />

          {/* Footer Actions */}
          <div className="flex items-center justify-between gap-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              className="gap-2"
            >
              Batal
            </Button>
            <div className="flex items-center gap-2">
              {mode === 'edit' && (
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => {
                    reset();
                    onOpenChange(false);
                  }}
                  className="gap-2"
                >
                  Reset Form
                </Button>
              )}
              <Button
                type="submit"
                disabled={isSubmitting || createMutation.isPending || updateMutation.isPending}
                className="gap-2 min-w-[120px]"
              >
                {(createMutation.isPending || updateMutation.isPending) && (
                  <Loader2 className="h-4 w-4 animate-spin" />
                )}
                {mode === 'create' ? 'Tambah Pengguna' : 'Simpan Perubahan'}
              </Button>
            </div>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
