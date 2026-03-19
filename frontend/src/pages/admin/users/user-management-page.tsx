'use client';

import React, { useMemo } from 'react';
import { Container } from '@/components/common/container';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useHospitals } from '@/lib/api/hospitals';
import { useAuth } from '@/auth/context/auth-context';
import { UserManagement } from '@/components/admin/UserManagement';
import { PermissionGuard } from '@/components/auth/PermissionGuard';

export function SuperAdminUserManagementPage() {
  const { data: hospitals = [] } = useHospitals();
  const { user } = useAuth();

  const isSuperadmin = useMemo(() => {
    return user?.role_names?.includes('superadmin') || user?.is_admin === true;
  }, [user]);

  const availableHospitals = useMemo(() => {
    return hospitals.map((h: any) => ({ id: h.id, name: h.name }));
  }, [hospitals]);

  const handleUserCreated = () => {
    console.log('User created');
  };

  const handleUserUpdated = () => {
    console.log('User updated');
  };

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
    <PermissionGuard permission="users:users:read">
      <Container>
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Superadmin User Management</CardTitle>
                  <CardDescription>
                    Manage all users across the platform. Assign roles, hospitals, and product access.
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <UserManagement
                isSuperadmin={true}
                availableHospitals={availableHospitals}
                showProductAccess={true}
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

export default SuperAdminUserManagementPage;