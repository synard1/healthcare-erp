/**
 * Comprehensive Permission System for Hospital ERP
 * 
 * Hierarchical Permission Structure:
 * Format: module:submodule:action
 * 
 * Examples:
 * - billing:invoices:read
 * - billing:invoices:create
 * - billing:payments:refund
 * - billing:reports:revenue:view
 * - billing:reports:revenue:export
 */

export const PERMISSION_MODULES = {
  DASHBOARD: 'dashboard',
  USERS: 'users',
  ROLES: 'roles',
  PERMISSIONS: 'permissions',
  HOSPITALS: 'hospitals',
  PATIENTS: 'patients',
  RADIOLOGY: 'radiology',
  PHARMACY: 'pharmacy',
  LAB: 'lab',
  BILLING: 'billing',
  APPOINTMENTS: 'appointments',
  FINANCE: 'finance',
  HR: 'hr',
  INVENTORY: 'inventory',
  REPORTS: 'reports',
  SETTINGS: 'settings',
  AUDIT: 'audit',
} as const;

export const PERMISSION_ACTIONS = {
  READ: 'read',
  CREATE: 'create',
  UPDATE: 'update',
  DELETE: 'delete',
  EXPORT: 'export',
  PRINT: 'print',
  SEND: 'send',
  APPROVE: 'approve',
  REJECT: 'reject',
  PROCESS: 'process',
  REFUND: 'refund',
  CANCEL: 'cancel',
  VIEW: 'view',
  MANAGE: 'manage',
  UPLOAD: 'upload',
  DISPENSE: 'dispense',
} as const;

export type PermissionModule = typeof PERMISSION_MODULES[keyof typeof PERMISSION_MODULES];
export type PermissionAction = typeof PERMISSION_ACTIONS[keyof typeof PERMISSION_ACTIONS];

export interface PermissionGroup {
  key: string;
  label: string;
  permissions: string[];
}

export interface ModulePermissionConfig {
  module: PermissionModule;
  label: string;
  description: string;
  icon?: string;
  featureKey: string;  // Maps to hospital features JSONB column
  groups: {
    key: string;
    label: string;
    actions: PermissionAction[];
  }[];
}

// Hospital features - maps module to feature key
export const MODULE_TO_FEATURE_MAP: Record<string, string> = {
  'Dashboard & Analytics': 'dashboard',
  'User Management': 'patients',  // Uses patients feature
  'Role Management': 'patients',
  'Permission Management': 'patients',
  'Hospital / Tenant Management': 'hospitals',
  'Patient Records (EMR)': 'patients',
  'Radiology (RIS/PACS)': 'radiology',
  'Pharmacy': 'pharmacy',
  'Laboratory': 'lab',
  'Billing': 'billing',
  'Appointments': 'appointments',
  'Finance': 'finance',
  'Human Resources': 'hr',
  'Inventory': 'inventory',
  'Reports': 'reports',
  'Settings': 'settings',
  'Audit Logs': 'audit',
};

// Available hospital features
export const HOSPITAL_FEATURES = {
  dashboard: { label: 'Dashboard & Analytics', description: 'Main dashboard and reporting' },
  patients: { label: 'Patient Records (EMR)', description: 'Electronic Medical Records' },
  appointments: { label: 'Appointments', description: 'Scheduling and appointments' },
  billing: { label: 'Billing & Invoicing', description: 'Invoices, payments, claims' },
  pharmacy: { label: 'Pharmacy', description: 'Pharmacy management' },
  lab: { label: 'Laboratory', description: 'Lab tests and results' },
  radiology: { label: 'Radiology', description: 'Medical imaging (RIS/PACS)' },
  finance: { label: 'Finance', description: 'Financial management' },
  hr: { label: 'Human Resources', description: 'HR and payroll' },
  inventory: { label: 'Inventory', description: 'Inventory and procurement' },
  reports: { label: 'Reports', description: 'Reports and analytics' },
  settings: { label: 'Settings', description: 'System settings' },
  audit: { label: 'Audit Logs', description: 'Activity logging' },
} as const;

export const DEFAULT_HOSPITAL_FEATURES: Record<string, boolean> = {
  dashboard: true,
  patients: true,
  appointments: true,
  billing: true,
  pharmacy: true,
  lab: true,
  radiology: true,
  finance: true,
  hr: true,
  inventory: true,
  reports: true,
  settings: true,
  audit: true,
};

export const PERMISSIONS: Record<PermissionModule, ModulePermissionConfig> = {
  [PERMISSION_MODULES.DASHBOARD]: {
    module: PERMISSION_MODULES.DASHBOARD,
    label: 'Dashboard & Analytics',
    description: 'Main analytics dashboard and reporting',
    featureKey: 'dashboard',
    groups: [
      { key: 'view', label: 'View Dashboard', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'export', label: 'Export Reports', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.USERS]: {
    module: PERMISSION_MODULES.USERS,
    label: 'User Management',
    description: 'Manage system users and access',
    featureKey: 'patients',
    groups: [
      { key: 'users', label: 'Users', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'profile', label: 'Profile', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.ROLES]: {
    module: PERMISSION_MODULES.ROLES,
    label: 'Role Management',
    description: 'Manage roles and permissions',
    featureKey: 'patients',
    groups: [
      { key: 'roles', label: 'Role Management', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.PERMISSIONS]: {
    module: PERMISSION_MODULES.PERMISSIONS,
    label: 'Permission Management',
    description: 'Manage permissions',
    featureKey: 'patients',
    groups: [
      { key: 'permissions', label: 'Permission Management', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.HOSPITALS]: {
    module: PERMISSION_MODULES.HOSPITALS,
    label: 'Hospital / Tenant Management',
    description: 'Manage hospitals and tenants',
    featureKey: 'settings',
    groups: [
      { key: 'hospitals', label: 'Hospitals', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'departments', label: 'Departments', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'rooms', label: 'Rooms', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.PATIENTS]: {
    module: PERMISSION_MODULES.PATIENTS,
    label: 'Patient Records (EMR)',
    description: 'Electronic Medical Records',
    featureKey: 'patients',
    groups: [
      { key: 'patients', label: 'Patients', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'medical_records', label: 'Medical Records', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'prescriptions', label: 'Prescriptions', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT, PERMISSION_ACTIONS.APPROVE] },
    ],
  },
  
  [PERMISSION_MODULES.RADIOLOGY]: {
    module: PERMISSION_MODULES.RADIOLOGY,
    label: 'Radiology (RIS/PACS)',
    description: 'Radiology Information System and PACS',
    featureKey: 'radiology',
    groups: [
      { key: 'imaging', label: 'Imaging', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT, PERMISSION_ACTIONS.UPLOAD] },
      { key: 'reports', label: 'Imaging Reports', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.PHARMACY]: {
    module: PERMISSION_MODULES.PHARMACY,
    label: 'Pharmacy',
    description: 'Pharmacy management and prescriptions',
    featureKey: 'pharmacy',
    groups: [
      { key: 'medications', label: 'Medications', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'stock', label: 'Stock', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'prescriptions', label: 'Prescriptions', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT, PERMISSION_ACTIONS.PROCESS, PERMISSION_ACTIONS.DISPENSE] },
    ],
  },
  
  [PERMISSION_MODULES.LAB]: {
    module: PERMISSION_MODULES.LAB,
    label: 'Laboratory',
    description: 'Laboratory Information System',
    featureKey: 'lab',
    groups: [
      { key: 'tests', label: 'Tests', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'results', label: 'Results', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.BILLING]: {
    module: PERMISSION_MODULES.BILLING,
    label: 'Billing',
    description: 'Billing and invoicing management',
    featureKey: 'billing',
    groups: [
      { key: 'invoices', label: 'Invoices', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT, PERMISSION_ACTIONS.PRINT, PERMISSION_ACTIONS.SEND] },
      { key: 'payments', label: 'Payments', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT, PERMISSION_ACTIONS.REFUND, PERMISSION_ACTIONS.CANCEL] },
      { key: 'claims', label: 'Insurance Claims', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT, PERMISSION_ACTIONS.APPROVE, PERMISSION_ACTIONS.REJECT, PERMISSION_ACTIONS.PROCESS] },
      { key: 'reports:revenue', label: 'Revenue Reports', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'reports:outstanding', label: 'Outstanding Reports', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'reports:insurance', label: 'Insurance Reports', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'settings:tariffs', label: 'Tariffs', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'settings:payment_methods', label: 'Payment Methods', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'settings:discounts', label: 'Discounts', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.APPOINTMENTS]: {
    module: PERMISSION_MODULES.APPOINTMENTS,
    label: 'Appointments',
    description: 'Appointment scheduling and management',
    featureKey: 'appointments',
    groups: [
      { key: 'appointments', label: 'Appointments', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'schedule', label: 'Schedule', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.FINANCE]: {
    module: PERMISSION_MODULES.FINANCE,
    label: 'Finance',
    description: 'Financial management',
    featureKey: 'finance',
    groups: [
      { key: 'transactions', label: 'Transactions', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'reports', label: 'Financial Reports', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.HR]: {
    module: PERMISSION_MODULES.HR,
    label: 'Human Resources',
    description: 'HR and payroll management',
    featureKey: 'hr',
    groups: [
      { key: 'employees', label: 'Employees', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'attendance', label: 'Attendance', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'shifts', label: 'Shifts', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'payroll', label: 'Payroll', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.INVENTORY]: {
    module: PERMISSION_MODULES.INVENTORY,
    label: 'Inventory',
    description: 'Inventory and procurement',
    featureKey: 'inventory',
    groups: [
      { key: 'items', label: 'Items', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'stock', label: 'Stock', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'suppliers', label: 'Suppliers', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'purchasing', label: 'Purchasing', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT, PERMISSION_ACTIONS.APPROVE] },
    ],
  },
  
  [PERMISSION_MODULES.REPORTS]: {
    module: PERMISSION_MODULES.REPORTS,
    label: 'Reports',
    description: 'Reports and analytics',
    featureKey: 'reports',
    groups: [
      { key: 'reports', label: 'Reports', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'templates', label: 'Templates', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.SETTINGS]: {
    module: PERMISSION_MODULES.SETTINGS,
    label: 'Settings',
    description: 'System settings',
    featureKey: 'settings',
    groups: [
      { key: 'general', label: 'General Settings', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'system', label: 'System Settings', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
      { key: 'notifications', label: 'Notifications', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
  
  [PERMISSION_MODULES.AUDIT]: {
    module: PERMISSION_MODULES.AUDIT,
    label: 'Audit Logs',
    description: 'System audit logs',
    featureKey: 'audit',
    groups: [
      { key: 'logs', label: 'Audit Logs', actions: [PERMISSION_ACTIONS.READ, PERMISSION_ACTIONS.CREATE, PERMISSION_ACTIONS.UPDATE, PERMISSION_ACTIONS.DELETE, PERMISSION_ACTIONS.EXPORT] },
    ],
  },
};

export function getPermission(module: PermissionModule, group: string, action: PermissionAction): string {
  return `${module}:${group}:${action}`;
}

export function getModulePermissions(module: PermissionModule): string[] {
  const config = PERMISSIONS[module];
  if (!config) return [];
  
  const permissions: string[] = [];
  for (const group of config.groups) {
    for (const action of group.actions) {
      permissions.push(getPermission(module, group.key, action));
    }
  }
  return permissions;
}

export function getAllPermissions(): string[] {
  const allPermissions: string[] = [];
  const modules = Object.keys(PERMISSIONS) as PermissionModule[];
  
  for (const module of modules) {
    allPermissions.push(...getModulePermissions(module));
  }
  return allPermissions;
}

export function parsePermission(permission: string): { module: string; group: string; action: string } | null {
  const parts = permission.split(':');
  if (parts.length < 3) return null;
  
  return {
    module: parts[0],
    group: parts[1],
    action: parts.slice(2).join(':'),
  };
}

export function hasModuleAccess(userPermissions: string[], module: PermissionModule): boolean {
  return userPermissions.some(p => p.startsWith(`${module}:`));
}

export function hasGroupAccess(userPermissions: string[], module: PermissionModule, group: string): boolean {
  return userPermissions.some(p => p === `${module}:${group}:read` || p === `${module}:${group}:view`);
}

export function hasActionPermission(
  userPermissions: string[], 
  module: PermissionModule, 
  group: string, 
  action: PermissionAction
): boolean {
  return userPermissions.includes(getPermission(module, group, action));
}

export function getFeatureKeyForModule(moduleLabel: string): string | null {
  return MODULE_TO_FEATURE_MAP[moduleLabel] || null;
}

export function isFeatureEnabled(
  hospitalFeatures: Record<string, boolean> | null | undefined,
  featureKey: string
): boolean {
  if (!hospitalFeatures) return true;
  return hospitalFeatures[featureKey] ?? false;
}

export function getEnabledModules(
  hospitalFeatures: Record<string, boolean> | null | undefined
): string[] {
  if (!hospitalFeatures) return Object.keys(HOSPITAL_FEATURES);
  return Object.entries(hospitalFeatures)
    .filter(([_, enabled]) => enabled)
    .map(([key]) => key);
}

export function filterPermissionsByFeatures(
  permissions: string[],
  hospitalFeatures: Record<string, boolean> | null | undefined
): string[] {
  if (!hospitalFeatures) return permissions;
  
  return permissions.filter(perm => {
    const parsed = parsePermission(perm);
    if (!parsed) return true;
    
    const featureKey = MODULE_TO_FEATURE_MAP[parsed.module];
    if (!featureKey) return true;
    
    return hospitalFeatures[featureKey] ?? false;
  });
}
