'use client';

import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useCreateUser, useUpdateUser } from '@/lib/api/users';
import { useRoles } from '@/lib/api/roles';
import { useDepartments } from '@/lib/api/departments';
import { useProducts, useAssignProductLicense, useRemoveProductLicense } from '@/lib/api/products';
import { useAuth } from '@/auth/context/auth-context';
import { useUserLicenses } from '@/lib/api/users';
import type { User } from '@/lib/types/user';
import { toast } from 'sonner';

const userFormSchema = z.object({
  email: z.string().email('Invalid email address'),
  full_name: z.string().min(1, 'Full name is required'),
  password: z.string().min(8, 'Password must be at least 8 characters').optional(),
  department: z.string().optional(),
  role_ids: z.array(z.string()).optional(),
  product_ids: z.array(z.string()).optional(),
});

type UserFormData = z.infer<typeof userFormSchema>;

interface UserDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'create' | 'edit';
  userId?: string;
  onSuccess?: () => void;
}

export function UserDialog({
  open,
  onOpenChange,
  mode,
  userId,
  onSuccess,
}: UserDialogProps) {
  const { user: currentUser } = useAuth();
  const createMutation = useCreateUser();
  const updateMutation = useUpdateUser();
  const { data: roles } = useRoles();
  const { data: departments } = useDepartments({
    hospital_id: currentUser?.hospital_id || undefined,
  });

  const [isSubmitting, setIsSubmitting] = useState(false);
  const assignLicenseMutation = useAssignProductLicense();
  const removeLicenseMutation = useRemoveProductLicense();

  const { data: userLicenses } = useUserLicenses(mode === 'edit' && userId ? userId : '');

  const form = useForm<UserFormData>({
    resolver: zodResolver(userFormSchema),
    defaultValues: {
      email: '',
      full_name: '',
      password: '',
      department: '',
      role_ids: [],
      product_ids: [],
    },
  });

  // Load user data for edit mode
  const { data: existingUser } = useUsers({
    hospital_id: currentUser?.hospital_id,
  });

  useEffect(() => {
    if (mode === 'edit' && userId && existingUser) {
      const user = existingUser.find(u => u.id === userId);
      if (user) {
        form.reset({
          email: user.email,
          full_name: user.full_name,
          password: undefined, // Don't prefill password
          department: user.department || '',
          role_ids: user.roles?.map(r => r.id) || [],
        });
      }
    } else if (mode === 'create') {
      form.reset({
        email: '',
        full_name: '',
        password: '',
        department: '',
        role_ids: [],
      });
    }
  }, [mode, userId, existingUser, form]);

  const handleSubmit = async (data: UserFormData) => {
    setIsSubmitting(true);
    try {
      if (mode === 'create') {
        await createMutation.mutateAsync({
          email: data.email,
          full_name: data.full_name,
          password: data.password,
          department: data.department || undefined,
          role_ids: data.role_ids,
          hospital_id: currentUser?.hospital_id || undefined,
        } as any);
        toast.success('User created successfully');
      } else if (userId) {
        const updateData: any = {};
        if (data.full_name) updateData.full_name = data.full_name;
        if (data.department) updateData.department = data.department;
        if (data.password) updateData.password = data.password;
        if (data.role_ids) updateData.role_ids = data.role_ids;

        await updateMutation.mutateAsync({
          id: userId,
          data: updateData,
        });
        toast.success('User updated successfully');
      }

      onOpenChange(false);
      onSuccess?.();
    } catch (error: any) {
      toast.error(
        error?.response?.data?.detail || 'Failed to save user'
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>
            {mode === 'create' ? 'Create New User' : 'Edit User'}
          </DialogTitle>
          <DialogDescription>
            {mode === 'create'
              ? 'Add a new user to your organization'
              : 'Update user information and roles'}
          </DialogDescription>
        </DialogHeader>

        <Form {...form}>
          <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
            <FormField
              control={form.control}
              name="email"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Email</FormLabel>
                  <FormControl>
                    <Input type="email" {...field} disabled={mode === 'edit'} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="full_name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Full Name</FormLabel>
                  <FormControl>
                    <Input {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {mode === 'create' && (
              <FormField
                control={form.control}
                name="password"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Password</FormLabel>
                    <FormControl>
                      <Input type="password" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            )}

            <FormField
              control={form.control}
              name="department"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Department</FormLabel>
                  <Select
                    value={field.value}
                    onValueChange={field.onChange}
                  >
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder="Select department" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value="">None</SelectItem>
                      {departments?.map((dept: any) => (
                        <SelectItem key={dept.id} value={dept.id}>
                          {dept.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="role_ids"
              render={() => (
                <FormItem>
                  <FormLabel>Roles</FormLabel>
                  <div className="space-y-2 border rounded-md p-3">
                    {roles?.map((role) => (
                      <div key={role.id} className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          id={`role-${role.id}`}
                          checked={form.watch('role_ids')?.includes(role.id)}
                          onChange={(e) => {
                            const current = form.watch('role_ids') || [];
                            if (e.target.checked) {
                              form.setValue('role_ids', [...current, role.id]);
                            } else {
                              form.setValue(
                                'role_ids',
                                current.filter((id) => id !== role.id)
                              );
                            }
                          }}
                          className="rounded"
                        />
                        <label htmlFor={`role-${role.id}`} className="text-sm">
                          {role.name}
                          {role.description && (
                            <span className="text-muted-foreground">
                              {' '}{role.description}
                            </span>
                          )}
                        </label>
                      </div>
                    ))}
                  </div>
                  <FormMessage />
                </FormItem>
              )}
            />

            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => onOpenChange(false)}
                disabled={isSubmitting}
              >
                Cancel
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting ? 'Saving...' : mode === 'create' ? 'Create User' : 'Update User'}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  );
}

// Import useUsers hook for edit mode data fetching
import { useUsers } from '@/lib/api/users';
