'use client';

import React, { useMemo } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useCurrentUser } from '@/hooks/use-users';
import { UserManagement } from '@/components/admin/UserManagement';
import { PermissionGuard } from '@/components/auth/PermissionGuard';
import { ContentLoader } from '@/components/common/content-loader';
import { Users as UsersIcon } from 'lucide-react';

export function HospitalAdminUserManagementPage() {
  const { data: currentUser, isLoading: isLoadingUser } = useCurrentUser();

  const isHospitalAdmin = useMemo(() => {
    return currentUser?.role_names?.includes('hospital_admin') ||
           currentUser?.roles?.some((r: any) => r.name === 'hospital_admin');
  }, [currentUser]);

  const currentHospitalId = useMemo(() => {
    return currentUser?.hospital_id || '';
  }, [currentUser]);

  const handleUserCreated = () => {
    console.log('Staff created');
  };

  const handleUserUpdated = () => {
    console.log('Staff updated');
  };

  if (isLoadingUser) {
    return (
      <Container>
        <ContentLoader />
      </Container>
    );
  }

  if (!isHospitalAdmin) {
    return (
      <Container>
        <Card>
          <CardContent className="py-16">
            <div className="text-center">
              <UsersIcon className="mx-auto h-12 w-12 text-muted-foreground" />
              <h3 className="mt-4 text-lg font-medium">Access Denied</h3>
              <p className="text-sm text-muted-foreground">
                Only hospital admin users can access this page.
              </p>
            </div>
          </CardContent>
        </Card>
      </Container>
    );
  }

  return (
    <PermissionGuard permission="users:users:read">
      <Container>
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Staff Management</CardTitle>
                  <CardDescription>
                    Manage your hospital staff. Create user accounts and assign roles.
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <UserManagement
                isSuperadmin={false}
                initialHospitalId={currentHospitalId}
                showProductAccess={false}
                onUserCreated={handleUserCreated}
                onUserUpdated={handleUserUpdated}
              />
            </CardContent>
          </Card>
        </div>
      </Container>
    </PermissionGuard>
  );
}

export default HospitalAdminUserManagementPage;