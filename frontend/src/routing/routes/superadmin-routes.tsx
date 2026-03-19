import { lazy, Suspense } from 'react';
import { Route, Routes } from 'react-router';
import { ScreenLoader } from '@/components/common/screen-loader';

// Wrapper with Suspense
function P({ children }: { children: React.ReactNode }) {
  return <Suspense fallback={<ScreenLoader />}>{children}</Suspense>;
}

// Dashboard
const DefaultPage = lazy(() =>
  import('@/pages/dashboards/default/default-page').then(m => ({ default: m.DefaultPage }))
);
const Demo1DarkSidebarPage = lazy(() =>
  import('@/pages/dashboards/demo1/dark-sidebar/demo1-dark-sidebar-page').then(m => ({ default: m.Demo1DarkSidebarPage }))
);

// Hospital (SuperAdmin)
const HospitalTenantsPage = lazy(() =>
  import('@/pages/hospital/tenants/hospital-basic-page').then(m => ({ default: m.HospitalTenantsPage }))
);
const HospitalSubscriptionPage = lazy(() =>
  import('@/pages/hospital/subscriptions/hospital-subscription-page').then(m => ({ default: m.HospitalSubscriptionPage }))
);

// Account - Only essential routes
const AccountGetStartedPage = lazy(() =>
  import('@/pages/account/home/get-started/account-basic-page').then(m => ({ default: m.AccountGetStartedPage }))
);
const AccountRolesPage = lazy(() =>
  import('@/pages/account/members/roles/account-basic-page').then(m => ({ default: m.AccountRolesPage }))
);
const AccountPermissionsCheckPage = lazy(() =>
  import('@/pages/account/members/permissions-check/account-basic-page').then(m => ({ default: m.AccountPermissionsCheckPage }))
);
const AccountModulesPage = lazy(() =>
  import('@/pages/account/members/modules/account-basic-page').then(m => ({ default: m.AccountModulesPage }))
);
const AccountPermissionGroupsPage = lazy(() =>
  import('@/pages/account/members/permission-groups/account-basic-page').then(m => ({ default: m.AccountPermissionGroupsPage }))
);
const AccountPermissionsPage = lazy(() =>
  import('@/pages/account/members/permissions/account-basic-page').then(m => ({ default: m.AccountPermissionsPage }))
);
const AccountProductsPage = lazy(() =>
  import('@/pages/account/members/products/account-basic-page').then(m => ({ default: m.AccountProductsPage }))
);
const AccountProductStackPage = lazy(() =>
  import('@/pages/account/members/products/stack/account-basic-page').then(m => ({ default: m.AccountProductStackPage }))
);
const AccountSettingsEnterprisePage = lazy(() =>
  import('@/pages/account/home/settings-enterprise/account-basic-page').then(m => ({ default: m.AccountSettingsEnterprisePage }))
);
const AccountIntegrationsPage = lazy(() =>
  import('@/pages/account/integrations/account-basic-page').then(m => ({ default: m.AccountIntegrationsPage }))
);

// Admin User Management
const SuperAdminUserManagementPage = lazy(() =>
  import('@/pages/admin/users/user-management-page').then(m => ({ default: m.SuperAdminUserManagementPage }))
);

// Admin Hospital Management
const HospitalManagementPage = lazy(() =>
  import('@/pages/admin/hospitals/hospital-management-page').then(m => ({ default: m.HospitalManagementPage }))
);

// Admin Role Management
const RoleManagementPage = lazy(() =>
  import('@/pages/admin/roles/role-management-page').then(m => ({ default: m.RoleManagementPage }))
);

// Admin Audit Logs
const AuditLogPage = lazy(() =>
  import('@/pages/admin/audit-log/audit-log-page').then(m => ({ default: m.AuditLogPage }))
);

// Network - Only essential routes
const NetworkGetStartedPage = lazy(() =>
  import('@/pages/network/get-started/network-basic-page').then(m => ({ default: m.NetworkGetStartedPage }))
);
const NetworkSaasUsersPage = lazy(() =>
  import('@/pages/network/user-table/saas-users/network-basic-page').then(m => ({ default: m.NetworkSaasUsersPage }))
);

// Auth
const AuthAccountDeactivatedPage = lazy(() =>
  import('@/pages/auth/account-deactivated/auth-account-deactivated-page').then(m => ({ default: m.AuthAccountDeactivatedPage }))
);
const AuthWelcomeMessagePage = lazy(() =>
  import('@/pages/auth/welcome-message/auth-welcome-message-page').then(m => ({ default: m.AuthWelcomeMessagePage }))
);

// Store (disabled for now)
const StoreClientPage = lazy(() =>
  import('@/pages/store-client/home/store-client-page').then(m => ({ default: m.StoreClientPage }))
);

export function SuperAdminRoutes() {
  return (
    <Routes>
      {/* Dashboard */}
      <Route path="/" element={<P><DefaultPage /></P>} />
      <Route path="/dark-sidebar" element={<P><Demo1DarkSidebarPage /></P>} />

      {/* Public Profile */}
      <Route path="/public-profile/profiles/default/" element={<P><DefaultPage /></P>} />

      {/* Tenants Management */}
      <Route path="/tenants" element={<P><HospitalTenantsPage /></P>} />
      <Route path="/tenants/:hospitalId/subscription" element={<P><HospitalSubscriptionPage /></P>} />

      {/* Account - Only essential */}
      <Route path="/account/get-started" element={<P><AccountGetStartedPage /></P>} />
      <Route path="/account/home/settings-enterprise" element={<P><AccountSettingsEnterprisePage /></P>} />
      <Route path="/account/integrations" element={<P><AccountIntegrationsPage /></P>} />
      <Route path="/roles" element={<P><AccountRolesPage /></P>} />
      <Route path="/permissions-check" element={<P><AccountPermissionsCheckPage /></P>} />
      <Route path="/modules" element={<P><AccountModulesPage /></P>} />
      <Route path="/permission-groups" element={<P><AccountPermissionGroupsPage /></P>} />
      <Route path="/permissions" element={<P><AccountPermissionsPage /></P>} />
      <Route path="/products" element={<P><AccountProductsPage /></P>} />
      <Route path="/products/:productId/stack" element={<P><AccountProductStackPage /></P>} />

      {/* Admin User Management */}
      <Route path="/admin/users" element={<P><SuperAdminUserManagementPage /></P>} />

      {/* Admin Hospital Management */}
      <Route path="/admin/hospitals" element={<P><HospitalManagementPage /></P>} />

      {/* Admin Role Management */}
      <Route path="/admin/roles" element={<P><RoleManagementPage /></P>} />

      {/* Admin Audit Logs */}
      <Route path="/admin/audit-log" element={<P><AuditLogPage /></P>} />

      {/* Network - Only essential */}
      <Route path="/network/get-started" element={<P><NetworkGetStartedPage /></P>} />
      <Route path="/network/user-table/saas-users" element={<P><NetworkSaasUsersPage /></P>} />

      {/* Auth */}
      <Route path="/auth/welcome-message" element={<P><AuthWelcomeMessagePage /></P>} />
      <Route path="/auth/account-deactivated" element={<P><AuthAccountDeactivatedPage /></P>} />
      <Route path="/auth/get-started" element={<P><AccountGetStartedPage /></P>} />

      {/* Store (disabled) */}
      <Route path="/store-client/home" element={<P><StoreClientPage /></P>} />
    </Routes>
  );
}
