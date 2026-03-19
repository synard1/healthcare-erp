import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { usersApi, hospitalsApi, rolesApi, UserCreate, UserUpdate } from '@/api/users';

export const usersKeys = {
  all: ['users'] as const,
  lists: () => [...usersKeys.all, 'list'] as const,
  list: (params: { skip?: number; limit?: number }) => [...usersKeys.lists(), params] as const,
  details: () => [...usersKeys.all, 'detail'] as const,
  detail: (id: string) => [...usersKeys.details(), id] as const,
  current: () => [...usersKeys.all, 'me'] as const,
  activityLogs: (userId: string) => [...usersKeys.all, 'activity-logs', userId] as const,
  permissions: (userId: string) => [...usersKeys.all, 'permissions', userId] as const,
};

export const hospitalsKeys = {
  all: ['hospitals'] as const,
  lists: () => [...hospitalsKeys.all, 'list'] as const,
};

export const rolesKeys = {
  all: ['roles'] as const,
  lists: () => [...rolesKeys.all, 'list'] as const,
};

export function useUsers(params?: { skip?: number; limit?: number }) {
  return useQuery({
    queryKey: usersKeys.list(params || {}),
    queryFn: () => usersApi.list(params?.skip, params?.limit),
    retry: false,           // Don't retry — page has mock fallback
    staleTime: 60_000,      // Cache for 1 minute
    refetchOnMount: false,  // Don't refetch when component re-mounts
  });
}

export function useUser(userId: string) {
  return useQuery({
    queryKey: usersKeys.detail(userId),
    queryFn: () => usersApi.get(userId),
    enabled: !!userId,
  });
}

export function useCurrentUser() {
  return useQuery({
    queryKey: usersKeys.current(),
    queryFn: () => usersApi.getCurrentUser(),
    retry: false,
    staleTime: 60_000,
  });
}

export function useUserActivityLogs(userId: string) {
  return useQuery({
    queryKey: usersKeys.activityLogs(userId),
    queryFn: () => usersApi.getActivityLogs(userId),
    enabled: !!userId,
    retry: false,
  });
}

export function useUserPermissions(userId: string) {
  return useQuery({
    queryKey: usersKeys.permissions(userId),
    queryFn: () => usersApi.getPermissions(userId),
    enabled: !!userId,
    retry: false,
  });
}

export function useHospitals() {
  return useQuery({
    queryKey: hospitalsKeys.lists(),
    queryFn: () => hospitalsApi.list(),
    retry: false,
    staleTime: 5 * 60_000, // Hospitals rarely change
  });
}

export function useRoles() {
  return useQuery({
    queryKey: rolesKeys.lists(),
    queryFn: () => rolesApi.list(),
    retry: false,
    staleTime: 5 * 60_000, // Roles rarely change
  });
}

export function useCreateUser() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (user: UserCreate) => usersApi.create(user),
    onSuccess: () => {
      toast.success('User created successfully');
      queryClient.invalidateQueries({ queryKey: usersKeys.lists() });
    },
    onError: (error: Error) => {
      toast.error(error.message || 'Failed to create user');
    },
  });
}

export function useUpdateUser() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ userId, user }: { userId: string; user: UserUpdate }) =>
      usersApi.update(userId, user),
    onSuccess: (_, { userId }) => {
      toast.success('User updated successfully');
      queryClient.invalidateQueries({ queryKey: usersKeys.lists() });
      queryClient.invalidateQueries({ queryKey: usersKeys.detail(userId) });
    },
    onError: (error: Error) => {
      toast.error(error.message || 'Failed to update user');
    },
  });
}

export function useDeleteUser() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (userId: string) => usersApi.delete(userId),
    onSuccess: () => {
      toast.success('User deleted successfully');
      queryClient.invalidateQueries({ queryKey: usersKeys.lists() });
    },
    onError: (error: Error) => {
      toast.error(error.message || 'Failed to delete user');
    },
  });
}

export function useResetPassword() {
  return useMutation({
    mutationFn: (userId: string) => usersApi.resetPassword(userId),
    onSuccess: (data) => {
      toast.success(`Password reset! Temporary: ${data.temporary_password}`);
    },
    onError: (error: Error) => {
      toast.error(error.message || 'Failed to reset password');
    },
  });
}

export function useExportUsers() {
  return useMutation({
    mutationFn: async () => {
      const data = await usersApi.export();
      const blob = new Blob([data.content], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = data.filename;
      a.click();
      window.URL.revokeObjectURL(url);
    },
    onSuccess: () => {
      toast.success('Users exported successfully');
    },
    onError: (error: Error) => {
      toast.error(error.message || 'Failed to export users');
    },
  });
}
