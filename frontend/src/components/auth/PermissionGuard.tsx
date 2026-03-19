import { ReactNode } from 'react';
import { usePermissions } from '@/hooks/usePermissions';
import {
  PERMISSION_MODULES,
  PERMISSIONS,
  type PermissionModule,
  type PermissionAction,
  getPermission,
} from '@/config/permissions';

export interface PermissionGuardProps {
  permission?: string | string[];
  
  module?: PermissionModule;
  group?: string;
  action?: PermissionAction;
  
  children: ReactNode;
  
  fallback?: ReactNode;
  
  requireAll?: boolean;
  
  role?: string | string[];
  
  hideOnDeny?: boolean;
}

export function PermissionGuard({
  permission,
  module,
  group,
  action,
  children,
  fallback = null,
  requireAll = false,
  role,
  hideOnDeny = true,
}: PermissionGuardProps) {
  const { 
    hasPermission, 
    hasAnyPermission, 
    hasAllPermissions, 
    hasRole, 
    hasAnyRole,
    hasModulePermission,
    hasGroupPermission,
    hasAction,
  } = usePermissions({
    requireAll,
  });

  let hasAccess = true;

  if (permission && permission.length > 0) {
    const permissionList = Array.isArray(permission) ? permission : [permission];
    hasAccess = requireAll 
      ? hasAllPermissions(permissionList)
      : hasAnyPermission(permissionList);
  }

  if (module && hasAccess) {
    if (group && action) {
      hasAccess = hasAction(module, group, action);
    } else if (group) {
      hasAccess = hasGroupPermission(module, group);
    } else {
      hasAccess = hasModulePermission(module);
    }
  }

  if (role && hasAccess) {
    const roleList = Array.isArray(role) ? role : [role];
    hasAccess = hasAccess && hasAnyRole(roleList);
  }

  if (!hasAccess) {
    if (hideOnDeny && fallback === null) {
      return null;
    }
    return <>{fallback}</>;
  }

  return <>{children}</>;
}

export interface ModuleGuardProps {
  module: PermissionModule;
  children: ReactNode;
  fallback?: ReactNode;
  hideOnDeny?: boolean;
}

export function ModuleGuard({
  module,
  children,
  fallback = null,
  hideOnDeny = true,
}: ModuleGuardProps) {
  const { hasModulePermission } = usePermissions();
  
  if (!hasModulePermission(module)) {
    if (hideOnDeny && fallback === null) {
      return null;
    }
    return <>{fallback}</>;
  }
  
  return <>{children}</>;
}

export interface GroupGuardProps {
  module: PermissionModule;
  group: string;
  children: ReactNode;
  fallback?: ReactNode;
  hideOnDeny?: boolean;
}

export function GroupGuard({
  module,
  group,
  children,
  fallback = null,
  hideOnDeny = true,
}: GroupGuardProps) {
  const { hasGroupPermission } = usePermissions();
  
  if (!hasGroupPermission(module, group)) {
    if (hideOnDeny && fallback === null) {
      return null;
    }
    return <>{fallback}</>;
  }
  
  return <>{children}</>;
}

export interface ActionGuardProps {
  module: PermissionModule;
  group: string;
  action: PermissionAction;
  children: ReactNode;
  fallback?: ReactNode;
  hideOnDeny?: boolean;
}

export function ActionGuard({
  module,
  group,
  action,
  children,
  fallback = null,
  hideOnDeny = true,
}: ActionGuardProps) {
  const { hasAction } = usePermissions();
  
  if (!hasAction(module, group, action)) {
    if (hideOnDeny && fallback === null) {
      return null;
    }
    return <>{fallback}</>;
  }
  
  return <>{children}</>;
}

export function withPermissionGuard<P extends object>(
  Component: React.ComponentType<P>,
  permission: string | string[],
  requireAll: boolean = false
) {
  return function WrappedComponent(props: Omit<P, 'permissionGuardProps'>) {
    return (
      <PermissionGuard permission={permission} requireAll={requireAll}>
        <Component {...(props as P)} />
      </PermissionGuard>
    );
  };
}

export { PERMISSION_MODULES, PERMISSIONS, getPermission };
export type { PermissionModule, PermissionAction };
export default PermissionGuard;
