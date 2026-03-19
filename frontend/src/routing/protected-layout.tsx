import { useEffect, useState } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { ScreenLoader } from '@/components/common/screen-loader';
import { useAuth } from '@/auth/context/auth-context';

/**
 * ProtectedLayout enforces role-based routing:
 * - SuperAdmin → full access to all SuperAdmin routes
 * - HospitalAdmin → redirected to /hospital-admin/* routes only
 * - Other roles → basic authenticated access (dashboard, own profile)
 * - No permissions at all → redirected to access denied
 * 
 * NOTE: We derive admin status directly from user.role_names
 * because user_metadata.is_admin may not be set in Supabase.
 */
export function ProtectedLayout() {
  const { user, loading } = useAuth();
  const location = useLocation();
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    if (!loading) {
      setIsReady(true);
    }
  }, [loading]);

  if (!isReady) {
    return <ScreenLoader />;
  }

  const path = location.pathname;

  // Derive admin status directly from role_names (JWT-decoded) 
  // to avoid relying on user_metadata.is_admin which may not be set
  const roleNames = user?.role_names || [];
  const isSuperAdmin = user?.is_admin === true || roleNames.includes('superadmin');
  const isHospitalAdmin = user?.is_hospital_admin === true || roleNames.includes('hospital_admin');

  // SuperAdmin has full access to everything
  if (isSuperAdmin) {
    return <Outlet />;
  }

  // HospitalAdmin gets redirected to hospital-admin layout
  if (isHospitalAdmin) {
    if (path.startsWith('/hospital-admin')) {
      return <Outlet />;
    }
    return <Navigate to="/hospital-admin" replace />;
  }

  // Regular authenticated users: block sensitive admin routes
  const adminOnlyPaths = [
    '/tenants',
    '/roles',
    '/permissions-check',
    '/permissions',
    '/permission-groups',
    '/modules',
    '/products',
    '/network/user-table/saas-users',
  ];

  const isAdminRoute = adminOnlyPaths.some(p => path.startsWith(p));
  if (isAdminRoute) {
    // Non-admin, non-hospital-admin trying to access admin pages
    return <Navigate to="/error/403" replace />;
  }

  // All other authenticated routes are accessible
  return <Outlet />;
}
