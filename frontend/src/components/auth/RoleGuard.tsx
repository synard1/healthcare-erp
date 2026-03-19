import { ReactNode } from 'react';
import { usePermissions } from '@/hooks/usePermissions';

export interface RoleGuardProps {
  /**
   * Single role or array of roles to check
   */
  role: string | string[];
  
  /**
   * Children to render if user has the role
   */
  children: ReactNode;
  
  /**
   * Fallback component to render if user doesn't have the role
   * Defaults to null (renders nothing)
   */
  fallback?: ReactNode;
  
  /**
   * If true, user must have ALL roles (AND logic).
   * If false, user needs ANY of the roles (OR logic).
   * Default: false (OR logic)
   */
  requireAll?: boolean;
  
  /**
   * If true, show nothing when access is denied (default).
   * If false, render fallback even if no fallback provided.
   */
  hideOnDeny?: boolean;
}

export function RoleGuard({
  role,
  children,
  fallback = null,
  requireAll = false,
  hideOnDeny = true,
}: RoleGuardProps) {
  const { hasRole, hasAnyRole, hasAllRoles } = usePermissions();

  // Convert role to array for consistent checking
  const roleList = Array.isArray(role) ? role : [role];
  
  // Check roles
  const hasAccess = requireAll 
    ? hasAllRoles(roleList)
    : hasAnyRole(roleList);

  if (!hasAccess) {
    if (hideOnDeny && fallback === null) {
      return null;
    }
    return <>{fallback}</>;
  }

  return <>{children}</>;
}

/**
 * Check if user is superadmin
 */
export function SuperAdminGuard({
  children,
  fallback = null,
}: {
  children: ReactNode;
  fallback?: ReactNode;
}) {
  const { isSuperAdmin } = usePermissions();
  
  if (!isSuperAdmin) {
    return <>{fallback}</>;
  }
  
  return <>{children}</>;
}

/**
 * Check if user is hospital admin
 */
export function HospitalAdminGuard({
  children,
  fallback = null,
}: {
  children: ReactNode;
  fallback?: ReactNode;
}) {
  const { isHospitalAdmin, isSuperAdmin } = usePermissions();
  
  // Super admins can also access hospital admin features
  if (!isHospitalAdmin && !isSuperAdmin) {
    return <>{fallback}</>;
  }
  
  return <>{children}</>;
}

export default RoleGuard;
