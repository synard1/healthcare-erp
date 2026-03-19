import { useMemo } from 'react';
import { useAuth } from '@/auth/context/auth-context';
import {
  PERMISSION_MODULES,
  PERMISSIONS,
  hasModuleAccess,
  hasGroupAccess,
  hasActionPermission,
  type PermissionModule,
  type PermissionAction,
} from '@/config/permissions';

export interface PermissionCheckOptions {
  requireAll?: boolean;
}

export function usePermissions(options: PermissionCheckOptions = { requireAll: false }) {
  const { user } = useAuth();

  // Filter permissions based on hospital features
  const permissions = useMemo(() => {
    const userPermissions = user?.permissions || [];
    const hospitalFeatures = user?.hospital_features || {};
    
    // If no features defined or superadmin, return all permissions
    if (Object.keys(hospitalFeatures).length === 0 || user?.is_admin) {
      return userPermissions;
    }
    
    // Filter permissions based on enabled modules
    return userPermissions.filter(permission => {
      const module = permission.split(':')[0];
      const moduleKey = module.toLowerCase().replace(/\s+/g, '_');
      
      // Always allow dashboard, settings, and user management
      const alwaysAllowedModules = ['dashboard', 'settings', 'users'];
      if (alwaysAllowedModules.includes(moduleKey)) {
        return true;
      }
      
      // Check if module is enabled in hospital features
      return hospitalFeatures[moduleKey] === true;
    });
  }, [user?.permissions, user?.hospital_features, user?.is_admin]);

  const roleNames = useMemo(() => {
    return user?.role_names || [];
  }, [user?.role_names]);

  const isSuperAdmin = user?.is_admin === true || roleNames.includes('superadmin');
  const isHospitalAdmin = user?.is_hospital_admin === true || roleNames.includes('hospital_admin');

  const hasPermission = (permission: string): boolean => {
    if (isSuperAdmin) {
      return true;
    }
    return permissions.includes(permission);
  };

  const hasAnyPermission = (permissionList: string[]): boolean => {
    if (isSuperAdmin) {
      return true;
    }
    return permissionList.some(permission => permissions.includes(permission));
  };

  const hasAllPermissions = (permissionList: string[]): boolean => {
    if (isSuperAdmin) {
      return true;
    }
    return permissionList.every(permission => permissions.includes(permission));
  };

  const hasRole = (role: string): boolean => {
    if (isSuperAdmin) {
      return true;
    }
    return roleNames.includes(role);
  };

  const hasAnyRole = (roleList: string[]): boolean => {
    if (isSuperAdmin) {
      return true;
    }
    return roleList.some(role => roleNames.includes(role));
  };

  const hasAllRoles = (roleList: string[]): boolean => {
    if (isSuperAdmin) {
      return true;
    }
    return roleList.every(role => roleNames.includes(role));
  };

  const checkPermission = (permissionOrList: string | string[]): boolean => {
    const permList = Array.isArray(permissionOrList) ? permissionOrList : [permissionOrList];
    
    if (options.requireAll) {
      return hasAllPermissions(permList);
    }
    return hasAnyPermission(permList);
  };

  const hasModulePermission = (module: PermissionModule): boolean => {
    if (isSuperAdmin) {
      return true;
    }
    return hasModuleAccess(permissions, module);
  };

  const hasGroupPermission = (module: PermissionModule, group: string): boolean => {
    if (isSuperAdmin) {
      return true;
    }
    return hasGroupAccess(permissions, module, group);
  };

  const hasAction = (
    module: PermissionModule, 
    group: string, 
    action: PermissionAction
  ): boolean => {
    if (isSuperAdmin) {
      return true;
    }
    return hasActionPermission(permissions, module, group, action);
  };

  const canAccessBilling = useMemo(() => ({
    invoices: {
      read: hasAction(PERMISSION_MODULES.BILLING, 'invoices', 'read'),
      create: hasAction(PERMISSION_MODULES.BILLING, 'invoices', 'create'),
      update: hasAction(PERMISSION_MODULES.BILLING, 'invoices', 'update'),
      delete: hasAction(PERMISSION_MODULES.BILLING, 'invoices', 'delete'),
      export: hasAction(PERMISSION_MODULES.BILLING, 'invoices', 'export'),
      print: hasAction(PERMISSION_MODULES.BILLING, 'invoices', 'print'),
      send: hasAction(PERMISSION_MODULES.BILLING, 'invoices', 'send'),
    },
    payments: {
      read: hasAction(PERMISSION_MODULES.BILLING, 'payments', 'read'),
      create: hasAction(PERMISSION_MODULES.BILLING, 'payments', 'create'),
      refund: hasAction(PERMISSION_MODULES.BILLING, 'payments', 'refund'),
      cancel: hasAction(PERMISSION_MODULES.BILLING, 'payments', 'cancel'),
      export: hasAction(PERMISSION_MODULES.BILLING, 'payments', 'export'),
    },
    claims: {
      read: hasAction(PERMISSION_MODULES.BILLING, 'claims', 'read'),
      create: hasAction(PERMISSION_MODULES.BILLING, 'claims', 'create'),
      approve: hasAction(PERMISSION_MODULES.BILLING, 'claims', 'approve'),
      reject: hasAction(PERMISSION_MODULES.BILLING, 'claims', 'reject'),
      process: hasAction(PERMISSION_MODULES.BILLING, 'claims', 'process'),
      export: hasAction(PERMISSION_MODULES.BILLING, 'claims', 'export'),
    },
    reports: {
      revenue: {
        read: hasAction(PERMISSION_MODULES.BILLING, 'reports:revenue', 'read'),
        export: hasAction(PERMISSION_MODULES.BILLING, 'reports:revenue', 'export'),
      },
      outstanding: {
        read: hasAction(PERMISSION_MODULES.BILLING, 'reports:outstanding', 'read'),
        export: hasAction(PERMISSION_MODULES.BILLING, 'reports:outstanding', 'export'),
      },
      insurance: {
        read: hasAction(PERMISSION_MODULES.BILLING, 'reports:insurance', 'read'),
        export: hasAction(PERMISSION_MODULES.BILLING, 'reports:insurance', 'export'),
      },
    },
    settings: {
      tariffs: {
        read: hasAction(PERMISSION_MODULES.BILLING, 'settings:tariffs', 'read'),
        update: hasAction(PERMISSION_MODULES.BILLING, 'settings:tariffs', 'update'),
      },
      paymentMethods: {
        read: hasAction(PERMISSION_MODULES.BILLING, 'settings:payment_methods', 'read'),
        update: hasAction(PERMISSION_MODULES.BILLING, 'settings:payment_methods', 'update'),
      },
      discounts: {
        read: hasAction(PERMISSION_MODULES.BILLING, 'settings:discounts', 'read'),
        update: hasAction(PERMISSION_MODULES.BILLING, 'settings:discounts', 'update'),
      },
    },
  }), [permissions, isSuperAdmin]);

  const canAccessPatients = useMemo(() => ({
    patients: {
      read: hasAction(PERMISSION_MODULES.PATIENTS, 'patients', 'read'),
      create: hasAction(PERMISSION_MODULES.PATIENTS, 'patients', 'create'),
      update: hasAction(PERMISSION_MODULES.PATIENTS, 'patients', 'update'),
      delete: hasAction(PERMISSION_MODULES.PATIENTS, 'patients', 'delete'),
    },
    medicalRecords: {
      read: hasAction(PERMISSION_MODULES.PATIENTS, 'medical_records', 'read'),
      create: hasAction(PERMISSION_MODULES.PATIENTS, 'medical_records', 'create'),
      update: hasAction(PERMISSION_MODULES.PATIENTS, 'medical_records', 'update'),
    },
    prescriptions: {
      read: hasAction(PERMISSION_MODULES.PATIENTS, 'prescriptions', 'read'),
      create: hasAction(PERMISSION_MODULES.PATIENTS, 'prescriptions', 'create'),
      approve: hasAction(PERMISSION_MODULES.PATIENTS, 'prescriptions', 'approve'),
    },
  }), [permissions, isSuperAdmin]);

  return {
    permissions,
    roleNames,
    hasPermission,
    hasAnyPermission,
    hasAllPermissions,
    hasRole,
    hasAnyRole,
    hasAllRoles,
    checkPermission,
    isSuperAdmin,
    isHospitalAdmin,
    hasModulePermission,
    hasGroupPermission,
    hasAction,
    canAccessBilling,
    canAccessPatients,
    PERMISSIONS,
    PERMISSION_MODULES,
  };
}

export default usePermissions;
