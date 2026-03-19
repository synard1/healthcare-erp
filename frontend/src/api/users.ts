
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export interface UserResponse {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  hospital_id: string | null;
  department: string | null;
  created_at: string;
  roles: Array<{
    id: string;
    name: string;
  }>;
}

export interface PermissionResponse {
  id: string;
  name: string;
  description: string | null;
  module: string;
  category_name: string | null;
  permission_group: string | null;
  module_id?: string;
  permission_group_id?: string;
  module_ref?: {
    id: string;
    name: string;
    label: string;
  };
  permission_group_ref?: {
    id: string;
    name: string;
    label: string;
  };
}

export interface RoleCreate {
  name: string;
  description?: string;
  hospital_id?: string;
  permission_ids?: string[];
  metadata_json?: Record<string, unknown>;
}

export interface RoleUpdate {
  name?: string;
  description?: string;
  permission_ids?: string[];
  metadata_json?: Record<string, unknown>;
}

export interface PermissionCreate {
  name: string;
  description?: string;
  module: string;
  category_name?: string;
  permission_group?: string;
  module_id?: string;
  permission_group_id?: string;
}

export interface PermissionUpdate {
  name?: string;
  description?: string;
  module?: string;
  category_name?: string;
  permission_group?: string;
  module_id?: string;
  permission_group_id?: string;
}

// Basic interfaces moved to consolidated section below

// Basic interfaces moved to consolidated section below

export interface SubModuleCreate {
  module_id: string;
  name: string;
  label: string;
  description?: string;
  icon?: string;
  path?: string;
  sort_order?: number;
  is_active?: boolean;
  is_premium?: boolean;
  tier_level?: number;
}

export interface SubModuleUpdate {
  name?: string;
  label?: string;
  description?: string;
  icon?: string;
  path?: string;
  sort_order?: number;
  is_active?: boolean;
  is_premium?: boolean;
  tier_level?: number;
}

export interface ActivityLogResponse {
  id: string;
  user_id: string;
  user_name?: string; // Added by admin endpoint for convenience
  action: string;
  details: string | null;
  ip_address: string | null;
  hospital_id: string | null;
  created_at: string;
}

export interface UserPermissionsResponse {
  user_id: string;
  roles: Array<{
    id: string;
    name: string;
  }>;
  permissions: PermissionResponse[];
}

export interface UserCreate {
  email: string;
  full_name: string;
  password: string;
  hospital_id?: string;
  department?: string;
  role_names?: string[];
}

export interface UserUpdate {
  full_name?: string;
  is_active?: boolean;
  password?: string;
  role_names?: string[];
  hospital_id?: string;
  department?: string;
}

// Cache the auth token for 30s to prevent calling getSession() on every API request
let cachedToken: string | null = null;
let tokenExpiry = 0;

async function getAuthToken(): Promise<string> {
  const now = Date.now();
  if (cachedToken && now < tokenExpiry) {
    return cachedToken;
  }
  
  // PRIMARY: Try to get the backend JWT first (contains RBAC roles & permissions)
  const backendJwt = localStorage.getItem('backend_jwt');
  if (backendJwt) {
    cachedToken = backendJwt;
    tokenExpiry = now + 30_000;
    return backendJwt;
  }

  return '';
}

// Function to handle global 401 errors
function handleUnauthorized() {
  console.warn('⚠️ Unauthorized access detected (401). Redirecting to login...');
  // Clear any local state/cache if necessary
  cachedToken = null;
  tokenExpiry = 0;
  
  // Redirect to login page
  const currentPath = window.location.pathname;
  if (!currentPath.includes('/auth/signin')) {
    window.location.href = `/auth/signin?next=${encodeURIComponent(currentPath)}`;
  }
}

async function apiFetch<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = await getAuthToken();
  
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  if (token) {
    (headers as Record<string, string>)['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    // Check for 401 Unauthorized
    if (response.status === 401) {
      handleUnauthorized();
    }
    
    const error = await response.json().catch(() => ({ detail: 'An error occurred' }));
    throw new Error(error.detail || `HTTP error ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json();
}

export const usersApi = {
  list: async (skip = 0, limit = 100): Promise<UserResponse[]> => {
    return apiFetch<UserResponse[]>(`/users/?skip=${skip}&limit=${limit}`);
  },

  get: async (userId: string): Promise<UserResponse> => {
    return apiFetch<UserResponse>(`/users/${userId}`);
  },

  create: async (user: UserCreate): Promise<UserResponse> => {
    return apiFetch<UserResponse>('/users/', {
      method: 'POST',
      body: JSON.stringify(user),
    });
  },

  update: async (userId: string, user: UserUpdate): Promise<UserResponse> => {
    return apiFetch<UserResponse>(`/users/${userId}`, {
      method: 'PATCH',
      body: JSON.stringify(user),
    });
  },

  delete: async (userId: string): Promise<void> => {
    return apiFetch<void>(`/users/${userId}`, {
      method: 'DELETE',
    });
  },

  getCurrentUser: async (): Promise<UserResponse> => {
    return apiFetch<UserResponse>('/users/me');
  },

  export: async (): Promise<{ filename: string; content: string }> => {
    return apiFetch<{ filename: string; content: string }>('/users/export');
  },

  getActivityLogs: async (userId: string, skip = 0, limit = 20): Promise<ActivityLogResponse[]> => {
    return apiFetch<ActivityLogResponse[]>(`/users/${userId}/activity-logs?skip=${skip}&limit=${limit}`);
  },

  getPermissions: async (userId: string): Promise<UserPermissionsResponse> => {
    return apiFetch<UserPermissionsResponse>(`/users/${userId}/permissions`);
  },

  resetPassword: async (userId: string): Promise<{ success: boolean; message: string; temporary_password: string }> => {
    return apiFetch<{ success: boolean; message: string; temporary_password: string }>(`/users/${userId}/reset-password`, {
      method: 'POST',
    });
  },

  // Activity Logs (Admin Audit)
  getAdminActivityLogs: async (params: {
    skip?: number;
    limit?: number;
    tenant_id?: string;
    user_id?: string;
    action?: string;
    created_at_after?: string;
    created_at_before?: string;
  } = {}): Promise<any[]> => {
    const query = new URLSearchParams();
    if (params.skip !== undefined) query.append('skip', params.skip.toString());
    if (params.limit !== undefined) query.append('limit', params.limit.toString());
    if (params.tenant_id) query.append('tenant_id', params.tenant_id);
    if (params.user_id) query.append('user_id', params.user_id);
    if (params.action) query.append('action', params.action);
    if (params.created_at_after) query.append('created_at_after', params.created_at_after);
    if (params.created_at_before) query.append('created_at_before', params.created_at_before);
    const queryString = query.toString();
    const url = queryString ? `/admin/activity-logs?${queryString}` : '/admin/activity-logs';
    return apiFetch<any[]>(url);
  },
};

export const hospitalsApi = {
  list: async (): Promise<Array<{ id: string; name: string }>> => {
    const res = await apiFetch<{ items: Array<{ id: string; name: string }> }>('/tenants?limit=100');
    return res.items || [];
  },
};

export const permissionsApi = {
  list: async (): Promise<PermissionResponse[]> => {
    return apiFetch<PermissionResponse[]>('/permissions');
  },
  create: async (permission: PermissionCreate): Promise<PermissionResponse> => {
    return apiFetch<PermissionResponse>('/permissions', {
      method: 'POST',
      body: JSON.stringify(permission),
    });
  },
  update: async (permissionId: string, permission: PermissionUpdate): Promise<PermissionResponse> => {
    return apiFetch<PermissionResponse>(`/permissions/${permissionId}`, {
      method: 'PATCH',
      body: JSON.stringify(permission),
    });
  },
  delete: async (permissionId: string): Promise<void> => {
    return apiFetch<void>(`/permissions/${permissionId}`, {
      method: 'DELETE',
    });
  },
  sync: async (): Promise<{ message: string; results: object }> => {
    return apiFetch<{ message: string; results: object }>('/sync-permissions', {
      method: 'POST',
    });
  },
};

export interface ModuleResponse {
  id: string;
  name: string;
  label: string;
  description: string | null;
  icon: string | null;
  category: string | null;
  is_addon: boolean;
  addon_price_monthly: number | null;
  addon_price_yearly: number | null;
  feature_key: string;
  is_active: boolean;
  sort_order: number;
  created_at: string;
  updated_at: string;
  product_id: string | null;
  product?: ProductResponse | null;
  sub_modules: SubModuleResponse[];
}

export interface ModuleCreate {
  name: string;
  label: string;
  description?: string;
  icon?: string;
  category?: string;
  is_addon?: boolean;
  addon_price_monthly?: number;
  addon_price_yearly?: number;
  feature_key: string;
  is_active?: boolean;
  sort_order?: number;
}

export interface ModuleUpdate {
  name?: string;
  label?: string;
  description?: string;
  icon?: string;
  category?: string;
  is_addon?: boolean;
  is_premium?: boolean;
  addon_price_monthly?: number;
  addon_price_yearly?: number;
  feature_key?: string;
  is_active?: boolean;
  sort_order?: number;
  tier_level?: number;
}

export interface SubModuleCreate {
  module_id: string;
  name: string;
  label: string;
  description?: string;
  icon?: string;
  path?: string;
  sort_order?: number;
  is_active?: boolean;
  is_premium?: boolean;
  tier_level?: number;
}

export interface SubModuleUpdate {
  name?: string;
  label?: string;
  description?: string;
  icon?: string;
  path?: string;
  sort_order?: number;
  is_active?: boolean;
  is_premium?: boolean;
  tier_level?: number;
}

export interface PermissionGroupResponse {
  id: string;
  module_id: string;
  name: string;
  label: string;
  description: string | null;
  icon: string | null;
  path: string | null;
  sort_order: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  module: ModuleResponse | null;
  features: FeatureResponse[];
}

export interface RoleResponse {
  id: string;
  name: string;
  description: string | null;
  is_system: boolean;
  hospital_id: string | null;
  metadata_json: {
    icon?: string;
    color?: string;
    subTitle?: string;
    teamSize?: string;
  } | null;
  permissions: PermissionResponse[];
}

export const modulesApi = {
  list: async (): Promise<ModuleResponse[]> => {
    return apiFetch<ModuleResponse[]>('/modules');
  },
  get: async (moduleId: string): Promise<ModuleResponse> => {
    return apiFetch<ModuleResponse>(`/modules/${moduleId}`);
  },
  create: async (module: ModuleCreate): Promise<ModuleResponse> => {
    return apiFetch<ModuleResponse>('/modules', {
      method: 'POST',
      body: JSON.stringify(module),
    });
  },
  update: async (moduleId: string, module: ModuleUpdate): Promise<ModuleResponse> => {
    return apiFetch<ModuleResponse>(`/modules/${moduleId}`, {
      method: 'PATCH',
      body: JSON.stringify(module),
    });
  },
  delete: async (moduleId: string): Promise<void> => {
    return apiFetch<void>(`/modules/${moduleId}`, {
      method: 'DELETE',
    });
  },
};

export const permissionGroupsApi = {
  list: async (moduleId?: string): Promise<PermissionGroupResponse[]> => {
    const url = moduleId ? `/sub-modules?module_id=${moduleId}` : '/sub-modules';
    return apiFetch<PermissionGroupResponse[]>(url);
  },
  get: async (groupId: string): Promise<PermissionGroupResponse> => {
    return apiFetch<PermissionGroupResponse>(`/sub-modules/${groupId}`);
  },
  create: async (group: SubModuleCreate): Promise<PermissionGroupResponse> => {
    return apiFetch<PermissionGroupResponse>('/sub-modules', {
      method: 'POST',
      body: JSON.stringify(group),
    });
  },
  update: async (groupId: string, group: SubModuleUpdate): Promise<PermissionGroupResponse> => {
    return apiFetch<PermissionGroupResponse>(`/sub-modules/${groupId}`, {
      method: 'PATCH',
      body: JSON.stringify(group),
    });
  },
  delete: async (groupId: string): Promise<void> => {
    return apiFetch<void>(`/sub-modules/${groupId}`, {
      method: 'DELETE',
    });
  },
};

export const rolesApi = {
  list: async (): Promise<RoleResponse[]> => {
    return apiFetch<RoleResponse[]>('/roles');
  },
  get: async (roleId: string): Promise<RoleResponse> => {
    return apiFetch<RoleResponse>(`/roles/${roleId}?include_permissions=true`);
  },
  create: async (role: RoleCreate): Promise<RoleResponse> => {
    return apiFetch<RoleResponse>('/roles', {
      method: 'POST',
      body: JSON.stringify(role),
    });
  },
  update: async (roleId: string, role: RoleUpdate): Promise<RoleResponse> => {
    return apiFetch<RoleResponse>(`/roles/${roleId}`, {
      method: 'PATCH',
      body: JSON.stringify(role),
    });
  },
  delete: async (roleId: string): Promise<void> => {
    return apiFetch<void>(`/roles/${roleId}`, {
      method: 'DELETE',
    });
  },
  seed: async (): Promise<{ message: string; results: object }> => {
    return apiFetch<{ message: string; results: object }>('/seed-roles', {
      method: 'POST',
    });
  },
  getPermissions: async (roleId: string): Promise<PermissionResponse[]> => {
    return apiFetch<PermissionResponse[]>(`/roles/${roleId}/permissions`);
  },
  assignPermissions: async (roleId: string, permissionIds: string[]): Promise<{ message: string }> => {
    return apiFetch<{ message: string }>(`/roles/${roleId}/permissions`, {
      method: 'POST',
      body: JSON.stringify(permissionIds),
    });
  },
  revokePermission: async (roleId: string, permissionId: string): Promise<void> => {
    return apiFetch<void>(`/roles/${roleId}/permissions/${permissionId}`, {
      method: 'DELETE',
    });
  },
};

// ==================== PRODUCT LED ARCHITECTURE API ====================

export interface ProductResponse {
  id: string;
  name: string;
  sku: string | null;
  description: string | null;
  icon: string | null;
  is_active: boolean;
  is_core: boolean;
  sort_order: number;
  price_monthly: number | null;
  price_yearly: number | null;
  created_at: string;
  updated_at: string;
  modules?: ModuleResponse[];
}

export interface ProductCreate {
  name: string;
  sku?: string;
  description?: string;
  icon?: string;
  is_active?: boolean;
  is_core?: boolean;
  sort_order?: number;
  price_monthly?: number;
  price_yearly?: number;
}

export interface ProductUpdate {
  name?: string;
  sku?: string;
  description?: string;
  icon?: string;
  is_active?: boolean;
  is_core?: boolean;
  sort_order?: number;
  price_monthly?: number;
  price_yearly?: number;
}

export interface SubModuleResponse {
  id: string;
  module_id: string;
  name: string;
  label: string;
  description: string | null;
  icon: string | null;
  path: string | null;
  sort_order: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  module?: ModuleResponse;
  features?: FeatureResponse[];
}

export interface SubModuleCreate {
  module_id: string;
  name: string;
  label: string;
  description?: string;
  icon?: string;
  path?: string;
  sort_order?: number;
  is_active?: boolean;
}

// Consolidated above
export interface SubModuleUpdateLegacy {
  name?: string;
  label?: string;
  description?: string;
  icon?: string;
  path?: string;
  sort_order?: number;
  is_active?: boolean;
}

export interface FeatureResponse {
  id: string;
  sub_module_id: string | null;
  name: string;
  label: string;
  description: string | null;
  icon: string | null;
  path: string | null;
  tier_level: number;
  is_premium: boolean;
  is_active: boolean;
  sort_order: number;
  created_at: string;
  updated_at: string;
  sub_module?: SubModuleResponse;
}

export interface FeatureCreate {
  sub_module_id?: string;
  name: string;
  label: string;
  description?: string;
  icon?: string;
  path?: string;
  is_premium?: boolean;
  is_active?: boolean;
  sort_order?: number;
  tier_level?: number;
}

export interface FeatureUpdate {
  sub_module_id?: string;
  name?: string;
  label?: string;
  description?: string;
  icon?: string;
  path?: string;
  is_premium?: boolean;
  is_active?: boolean;
  sort_order?: number;
  tier_level?: number;
}

export interface HospitalSubscriptionResponse {
  id: string;
  hospital_id: string;
  product_id: string;
  plan_type: string;
  status: string;
  base_price: number;
  discount_percent: number;
  valid_from: string;
  valid_until: string | null;
  trial_ends_at: string | null;
  auto_renew: boolean;
  notes: string | null;
  created_at: string;
  updated_at: string;
  hospital?: { id: string; name: string; code: string };
  product?: ProductResponse;
}

export interface HospitalSubscriptionCreate {
  hospital_id: string;
  product_id: string;
  status?: string;
  valid_until?: string;
}

export interface HospitalSubscriptionUpdate {
  status?: string;
  valid_until?: string;
}

export interface HospitalAddonResponse {
  id: string;
  hospital_id: string;
  module_id: string;
  subscription_id?: string;
  status: string;
  price_monthly?: number;
  price_yearly?: number;
  activated_at: string;
  expires_at?: string;
  notes?: string;
  module?: ModuleResponse;
}

export interface HospitalAddonCreate {
  hospital_id: string;
  module_id: string;
  subscription_id?: string;
  price_monthly?: number;
  price_yearly?: number;
}

export const productsApi = {
  list: async (): Promise<ProductResponse[]> => {
    return apiFetch<ProductResponse[]>('/products');
  },
  get: async (productId: string): Promise<ProductResponse> => {
    return apiFetch<ProductResponse>(`/products/${productId}`);
  },
  create: async (product: ProductCreate): Promise<ProductResponse> => {
    return apiFetch<ProductResponse>('/products', {
      method: 'POST',
      body: JSON.stringify(product),
    });
  },
  update: async (productId: string, product: ProductUpdate): Promise<ProductResponse> => {
    return apiFetch<ProductResponse>(`/products/${productId}`, {
      method: 'PATCH',
      body: JSON.stringify(product),
    });
  },
  delete: async (productId: string): Promise<void> => {
    return apiFetch<void>(`/products/${productId}`, {
      method: 'DELETE',
    });
  },
  assignModule: async (productId: string, moduleId: string): Promise<ModuleResponse> => {
    return apiFetch<ModuleResponse>(`/products/${productId}/modules/${moduleId}`, {
      method: 'POST',
    });
  },
  unassignModule: async (productId: string, moduleId: string): Promise<void> => {
    return apiFetch<void>(`/products/${productId}/modules/${moduleId}`, {
      method: 'DELETE',
    });
  },
  getModules: async (productId: string): Promise<ModuleResponse[]> => {
    return apiFetch<ModuleResponse[]>(`/products/${productId}/modules`);
  },
  getAvailableModules: async (productId: string): Promise<ModuleResponse[]> => {
    return apiFetch<ModuleResponse[]>(`/products/${productId}/available-modules`);
  },
  // Enhanced APIs untuk hierarchical management
  getHierarchy: async (productId: string): Promise<any> => {
    return apiFetch<any>(`/products/${productId}/hierarchy`);
  },
  getAvailableSubmodules: async (productId: string): Promise<any[]> => {
    return apiFetch<any[]>(`/products/${productId}/available-submodules`);
  },
  getUniqueness: async (productId: string): Promise<any> => {
    return apiFetch<any>(`/products/${productId}/uniqueness`);
  },
  suggestBundles: async (targetMarket: string): Promise<any[]> => {
    return apiFetch<any[]>(`/products/suggest-bundles/${targetMarket}`);
  },
  createBundle: async (baseProductId: string, additionalSubmoduleIds: string[]): Promise<any> => {
    return apiFetch<any>(`/products/${baseProductId}/create-bundle`, {
      method: 'POST',
      body: JSON.stringify({ additional_submodule_ids: additionalSubmoduleIds }),
    });
  },
  getGranularDetails: async (productId: string): Promise<any> => {
    return apiFetch<any>(`/products/${productId}/granular-details`);
  },
};

// ==================== PRODUCT PLAN API ====================

export interface ProductPlanModuleResponse {
  id: string;
  plan_id: string;
  module_id: string;
  is_included: boolean;
  is_limited: boolean;
  max_feature_tier: number;
  limit_config: Record<string, any> | null;
  created_at: string;
  module?: ModuleResponse | null;
}

export interface ProductPlanResponse {
  id: string;
  product_id: string;
  name: string;
  sku: string | null;
  description: string | null;
  icon: string | null;
  tier_level: number;
  price_monthly: number | null;
  price_yearly: number | null;
  currency: string;
  max_users: number;
  max_storage_gb: number;
  is_active: boolean;
  is_recommended: boolean;
  sort_order: number;
  highlights: string[] | null;
  created_at: string;
  updated_at: string;
  plan_modules: ProductPlanModuleResponse[];
}

export interface ProductPlanCreate {
  product_id: string;
  name: string;
  sku?: string;
  description?: string;
  icon?: string;
  tier_level?: number;
  price_monthly?: number;
  price_yearly?: number;
  currency?: string;
  max_users?: number;
  max_storage_gb?: number;
  is_active?: boolean;
  is_recommended?: boolean;
  sort_order?: number;
  highlights?: string[];
  module_ids?: string[];
}

export interface ProductPlanUpdate {
  name?: string;
  sku?: string;
  description?: string;
  icon?: string;
  tier_level?: number;
  price_monthly?: number;
  price_yearly?: number;
  currency?: string;
  max_users?: number;
  max_storage_gb?: number;
  is_active?: boolean;
  is_recommended?: boolean;
  sort_order?: number;
  highlights?: string[];
  module_ids?: string[];
}

export const productPlansApi = {
  list: async (productId: string): Promise<ProductPlanResponse[]> => {
    return apiFetch<ProductPlanResponse[]>(`/products/${productId}/plans`);
  },
  get: async (productId: string, planId: string): Promise<ProductPlanResponse> => {
    return apiFetch<ProductPlanResponse>(`/products/${productId}/plans/${planId}`);
  },
  create: async (productId: string, plan: ProductPlanCreate): Promise<ProductPlanResponse> => {
    return apiFetch<ProductPlanResponse>(`/products/${productId}/plans`, {
      method: 'POST',
      body: JSON.stringify({ ...plan, product_id: productId }),
    });
  },
  update: async (productId: string, planId: string, plan: ProductPlanUpdate): Promise<ProductPlanResponse> => {
    return apiFetch<ProductPlanResponse>(`/products/${productId}/plans/${planId}`, {
      method: 'PATCH',
      body: JSON.stringify(plan),
    });
  },
  delete: async (productId: string, planId: string): Promise<void> => {
    return apiFetch<void>(`/products/${productId}/plans/${planId}`, {
      method: 'DELETE',
    });
  },
  toggleModule: async (productId: string, planId: string, moduleId: string): Promise<{ included: boolean }> => {
    return apiFetch<{ included: boolean }>(`/products/${productId}/plans/${planId}/modules/${moduleId}/toggle`, {
      method: 'POST',
    });
  },
};

// ==================== SUBSCRIPTION OVERRIDE (PROMO) API ====================

export interface SubscriptionOverrideResponse {
  id: string;
  subscription_id: string;
  module_id: string;
  override_type: 'promo' | 'trial_upgrade' | 'courtesy' | 'custom_deal';
  reason: string | null;
  promo_code: string | null;
  granted_by: string | null;
  is_active: boolean;
  valid_from: string;
  valid_until: string | null;
  created_at: string;
  updated_at: string;
  module?: ModuleResponse | null;
}

export interface SubscriptionOverrideCreate {
  subscription_id: string;
  module_id: string;
  override_type: string;
  reason?: string;
  promo_code?: string;
  valid_until?: string;
}

export interface SubscriptionOverrideUpdate {
  override_type?: string;
  reason?: string;
  promo_code?: string;
  is_active?: boolean;
  valid_until?: string;
}

export interface BatchGrantRequest {
  module_ids: string[];
  override_type: string;
  promo_code?: string;
  reason?: string;
  valid_until?: string;
}

export interface EffectiveModulesResponse {
  plan: {
    id: string;
    name: string;
    tier_level: number;
    sku: string;
  } | null;
  plan_modules: ModuleResponse[];
  override_modules: {
    module: ModuleResponse;
    override_type: string;
    promo_code: string | null;
    reason: string | null;
    valid_until: string | null;
  }[];
  addon_modules: ModuleResponse[];
  effective_modules: ModuleResponse[];
  total_module_count: number;
}

export const subscriptionOverridesApi = {
  list: async (subscriptionId: string, activeOnly = true): Promise<SubscriptionOverrideResponse[]> => {
    return apiFetch<SubscriptionOverrideResponse[]>(
      `/subscriptions/${subscriptionId}/overrides?active_only=${activeOnly}`
    );
  },
  create: async (subscriptionId: string, data: SubscriptionOverrideCreate): Promise<SubscriptionOverrideResponse> => {
    return apiFetch<SubscriptionOverrideResponse>(`/subscriptions/${subscriptionId}/overrides`, {
      method: 'POST',
      body: JSON.stringify({ ...data, subscription_id: subscriptionId }),
    });
  },
  update: async (subscriptionId: string, overrideId: string, data: SubscriptionOverrideUpdate): Promise<SubscriptionOverrideResponse> => {
    return apiFetch<SubscriptionOverrideResponse>(`/subscriptions/${subscriptionId}/overrides/${overrideId}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  },
  delete: async (subscriptionId: string, overrideId: string): Promise<void> => {
    return apiFetch<void>(`/subscriptions/${subscriptionId}/overrides/${overrideId}`, {
      method: 'DELETE',
    });
  },
  batchGrant: async (subscriptionId: string, data: BatchGrantRequest): Promise<{ granted: number; overrides: string[] }> => {
    return apiFetch<{ granted: number; overrides: string[] }>(`/subscriptions/${subscriptionId}/overrides/batch-grant`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },
  getEffectiveModules: async (subscriptionId: string): Promise<EffectiveModulesResponse> => {
    return apiFetch<EffectiveModulesResponse>(`/subscriptions/${subscriptionId}/effective-modules`);
  },
  getEffectiveFeatures: async (subscriptionId: string, moduleId?: string): Promise<EffectiveFeaturesResponse[]> => {
    const url = moduleId
      ? `/subscriptions/${subscriptionId}/effective-features?module_id=${moduleId}`
      : `/subscriptions/${subscriptionId}/effective-features`;
    return apiFetch<EffectiveFeaturesResponse[]>(url);
  },
};

// ==================== EFFECTIVE FEATURES (TIERED) ====================

export interface EffectiveFeaturesResponse {
  plan: { id: string; name: string; tier_level: number } | null;
  module_id: string;
  module_name: string;
  module_label: string;
  max_feature_tier: number;
  features: FeatureResponse[];
  locked_features: FeatureResponse[];
  total_available: number;
  total_locked: number;
}

// ==================== PLAN MODULE TIER API ====================

export const planModuleTierApi = {
  updateTier: async (productId: string, planId: string, moduleId: string, maxFeatureTier: number) => {
    return apiFetch(`/products/${productId}/plans/${planId}/modules/${moduleId}/tier`, {
      method: 'PATCH',
      body: JSON.stringify({ max_feature_tier: maxFeatureTier }),
    });
  },
};

// ==================== PRODUCT BUNDLES (SUITES) ====================

export interface ProductBundleItemResponse {
  id: string;
  bundle_id: string;
  product_id: string;
  included_plan_id: string | null;
  sort_order: number;
  created_at: string;
  product?: ProductResponse;
  included_plan?: ProductPlanResponse;
}

export interface ProductBundleResponse {
  id: string;
  name: string;
  label: string;
  description: string | null;
  icon: string | null;
  is_active: boolean;
  discount_percent: number;
  sort_order: number;
  created_at: string;
  updated_at: string;
  items: ProductBundleItemResponse[];
}

export interface ProductBundleCreate {
  name: string;
  label: string;
  description?: string;
  icon?: string;
  is_active?: boolean;
  discount_percent?: number;
  sort_order?: number;
  product_ids?: string[];
}

export interface ProductBundleUpdate {
  name?: string;
  label?: string;
  description?: string;
  icon?: string;
  is_active?: boolean;
  discount_percent?: number;
  sort_order?: number;
}

export const bundlesApi = {
  list: async (): Promise<ProductBundleResponse[]> => {
    return apiFetch<ProductBundleResponse[]>('/bundles');
  },
  get: async (bundleId: string): Promise<ProductBundleResponse> => {
    return apiFetch<ProductBundleResponse>(`/bundles/${bundleId}`);
  },
  create: async (data: ProductBundleCreate): Promise<ProductBundleResponse> => {
    return apiFetch<ProductBundleResponse>('/bundles', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },
  update: async (bundleId: string, data: ProductBundleUpdate): Promise<ProductBundleResponse> => {
    return apiFetch<ProductBundleResponse>(`/bundles/${bundleId}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  },
  delete: async (bundleId: string): Promise<void> => {
    return apiFetch<void>(`/bundles/${bundleId}`, { method: 'DELETE' });
  },
  addProduct: async (bundleId: string, productId: string, planId?: string): Promise<ProductBundleItemResponse> => {
    const url = planId
      ? `/bundles/${bundleId}/products/${productId}?plan_id=${planId}`
      : `/bundles/${bundleId}/products/${productId}`;
    return apiFetch<ProductBundleItemResponse>(url, { method: 'POST' });
  },
  removeProduct: async (bundleId: string, productId: string): Promise<void> => {
    return apiFetch<void>(`/bundles/${bundleId}/products/${productId}`, { method: 'DELETE' });
  },
};

export const subModulesApi = {
  list: async (moduleId?: string): Promise<SubModuleResponse[]> => {
    const url = moduleId ? `/sub-modules?module_id=${moduleId}` : '/sub-modules';
    return apiFetch<SubModuleResponse[]>(url);
  },
  get: async (subModuleId: string): Promise<SubModuleResponse> => {
    return apiFetch<SubModuleResponse>(`/sub-modules/${subModuleId}`);
  },
  create: async (subModule: SubModuleCreate): Promise<SubModuleResponse> => {
    return apiFetch<SubModuleResponse>('/sub-modules', {
      method: 'POST',
      body: JSON.stringify(subModule),
    });
  },
  update: async (subModuleId: string, subModule: SubModuleUpdate): Promise<SubModuleResponse> => {
    return apiFetch<SubModuleResponse>(`/sub-modules/${subModuleId}`, {
      method: 'PATCH',
      body: JSON.stringify(subModule),
    });
  },
  delete: async (subModuleId: string): Promise<void> => {
    return apiFetch<void>(`/sub-modules/${subModuleId}`, {
      method: 'DELETE',
    });
  },
};

export const featuresApi = {
  list: async (subModuleId?: string): Promise<FeatureResponse[]> => {
    const url = subModuleId ? `/features?sub_module_id=${subModuleId}` : '/features';
    return apiFetch<FeatureResponse[]>(url);
  },
  get: async (featureId: string): Promise<FeatureResponse> => {
    return apiFetch<FeatureResponse>(`/features/${featureId}`);
  },
  create: async (feature: FeatureCreate): Promise<FeatureResponse> => {
    return apiFetch<FeatureResponse>('/features', {
      method: 'POST',
      body: JSON.stringify(feature),
    });
  },
  update: async (featureId: string, feature: FeatureUpdate): Promise<FeatureResponse> => {
    return apiFetch<FeatureResponse>(`/features/${featureId}`, {
      method: 'PATCH',
      body: JSON.stringify(feature),
    });
  },
  delete: async (featureId: string): Promise<void> => {
    return apiFetch<void>(`/features/${featureId}`, {
      method: 'DELETE',
    });
  },
};

export const subscriptionsApi = {
  list: async (hospitalId?: string): Promise<HospitalSubscriptionResponse[]> => {
    const url = hospitalId ? `/subscriptions?hospital_id=${hospitalId}` : '/subscriptions';
    return apiFetch<HospitalSubscriptionResponse[]>(url);
  },
  create: async (subscription: HospitalSubscriptionCreate): Promise<HospitalSubscriptionResponse> => {
    return apiFetch<HospitalSubscriptionResponse>('/subscriptions', {
      method: 'POST',
      body: JSON.stringify(subscription),
    });
  },
  update: async (subscriptionId: string, subscription: HospitalSubscriptionUpdate): Promise<HospitalSubscriptionResponse> => {
    return apiFetch<HospitalSubscriptionResponse>(`/subscriptions/${subscriptionId}`, {
      method: 'PATCH',
      body: JSON.stringify(subscription),
    });
  },
  delete: async (subscriptionId: string): Promise<void> => {
    return apiFetch<void>(`/subscriptions/${subscriptionId}`, {
      method: 'DELETE',
    });
  },
};

export const addonsApi = {
  list: async (hospitalId: string): Promise<HospitalAddonResponse[]> => {
    return apiFetch<HospitalAddonResponse[]>(`/addons?hospital_id=${hospitalId}`);
  },
  create: async (addon: HospitalAddonCreate): Promise<HospitalAddonResponse> => {
    return apiFetch<HospitalAddonResponse>('/addons', {
      method: 'POST',
      body: JSON.stringify(addon),
    });
  },
  delete: async (hospitalId: string, moduleId: string): Promise<void> => {
    return apiFetch<void>(`/addons/${hospitalId}/${moduleId}`, {
      method: 'DELETE',
    });
  },
  getEffectiveModules: async (hospitalId: string): Promise<ModuleResponse[]> => {
    return apiFetch<ModuleResponse[]>(`/effective-modules/${hospitalId}`);
  },
};

// AI API Interfaces
export interface AiModuleSuggestion {
  type: 'module' | 'submodule' | 'feature';
  module_id?: string;
  module_name: string;
  parent_id?: string;
  parent_name?: string;
  suggested_name?: string;
  suggested_label?: string;
  suggested_description?: string;
  reasoning: string;
}

export const aiApi = {
  suggestProductModules: async (data: {
    product_name: string;
    product_description: string;
    existing_modules: any[];
    available_modules: Array<{ id: string; name: string; label: string }>;
  }): Promise<{ suggestions: AiModuleSuggestion[]; overall_analysis: string }> => {
    return apiFetch('/ai/suggest-product-modules', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  recommendProducts: async (request: {
    target_market: string;
    hospital_size: string;
    budget_range: string;
    existing_modules?: string[];
  }): Promise<any[]> => {
    return apiFetch<any[]>('/ai/recommend-products', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  },
  
  suggestBundles: async (request: {
    base_product_id: string;
    target_features: string[];
    budget_constraint: number;
  }): Promise<any> => {
    return apiFetch<any>('/ai/suggest-bundles', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  },
  
  analyzeUniqueness: async (request: {
    product_configuration: any;
    competitor_products?: any[];
  }): Promise<any> => {
    return apiFetch<any>('/ai/analyze-uniqueness', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  },
  
  optimizePricing: async (request: {
    product_features: string[];
    market_data: any;
    cost_structure: any;
  }): Promise<any> => {
    return apiFetch<any>('/ai/optimize-pricing', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  },
  
  healthCheck: async (): Promise<any> => {
    return apiFetch<any>('/ai/health');
  },
};

// ==================== CART API ====================

export interface CartItemCreate {
  product_id: string;
  plan_id: string;
  billing_cycle: 'monthly' | 'yearly' | 'one-time';
  quantity: number;
  notes?: string;
}

export interface CartItemUpdate {
  quantity?: number;
  notes?: string;
}

export interface CartItemResponse {
  id: string;
  cart_id: string;
  product_id: string;
  plan_id: string;
  billing_cycle: string;
  quantity: number;
  notes: string | null;
  product_name: string;
  plan_name: string;
  unit_price: string;  // Decimal as string
  total_price: string; // Decimal as string
  created_at: string;
  updated_at: string;
}

export interface CartResponse {
  id: string;
  hospital_id: string;
  user_id: string | null;
  session_token: string | null;
  items: CartItemResponse[];
  total_amount: string; // Decimal as string
  created_at: string;
  updated_at: string;
  metadata: Record<string, any> | null;
}

export const cartsApi = {
  get: async (): Promise<CartResponse> => {
    return apiFetch<CartResponse>('/carts');
  },

  addItem: async (item: CartItemCreate): Promise<CartItemResponse> => {
    return apiFetch<CartItemResponse>('/carts/items', {
      method: 'POST',
      body: JSON.stringify(item),
    });
  },

  updateItem: async (itemId: string, item: CartItemUpdate): Promise<CartItemResponse> => {
    return apiFetch<CartItemResponse>(`/carts/items/${itemId}`, {
      method: 'PATCH',
      body: JSON.stringify(item),
    });
  },

  removeItem: async (itemId: string): Promise<void> => {
    return apiFetch<void>(`/carts/items/${itemId}`, {
      method: 'DELETE',
    });
  },

  clear: async (): Promise<void> => {
    return apiFetch<void>('/carts', {
      method: 'DELETE',
    });
  },

  checkout: async (): Promise<{
    order_id: string;
    order_number: string;
    status: string;
    message: string;
  }> => {
    return apiFetch('/carts/checkout', {
      method: 'POST',
    });
  },
};

// ==================== ORDER API ====================

export interface OrderItemResponse {
  id: string;
  order_id: string;
  product_id: string;
  plan_id: string;
  quantity: number;
  billing_cycle: string;
  unit_price: string; // Decimal as string
  total_price: string; // Decimal as string
  license_id?: string;
  created_at: string;
  product_name?: string;
  plan_name?: string;
}

export interface OrderResponse {
  id: string;
  hospital_id: string;
  order_number: string;
  status: string;
  total_amount: string; // Decimal as string
  currency: string;
  billing_cycle?: string;
  ordered_by?: string;
  approved_by?: string;
  approved_at?: string;
  invoice_sent_at?: string;
  payment_received_at?: string;
  completed_at?: string;
  cancelled_by?: string;
  cancelled_at?: string;
  cancellation_reason?: string;
  created_at: string;
  updated_at: string;
  items: OrderItemResponse[];
  is_escalated?: boolean;
}

export interface OrderListResponse {
  data: OrderResponse[];
  total: number;
  page: number;
  size: number;
  total_pages: number;
}

export const ordersApi = {
  list: async (hospitalId?: string, status?: string, page = 1, limit = 20): Promise<OrderListResponse> => {
    const params = new URLSearchParams();
    if (hospitalId) params.append('hospital_id', hospitalId);
    if (status) params.append('status_filter', status);
    params.append('page', page.toString());
    params.append('limit', limit.toString());
    return apiFetch<OrderListResponse>(`/orders?${params.toString()}`);
  },

  get: async (orderId: string): Promise<OrderResponse> => {
    return apiFetch<OrderResponse>(`/orders/${orderId}`);
  },
};

// ==================== INVOICE API ====================

export interface InvoiceResponse {
  id: string;
  invoice_number: string;
  order_id: string;
  hospital_id: string;
  total_amount: string; // Decimal as string
  currency: string;
  pdf_data?: string;
  pdf_size?: number;
  generated_at: string;
  sent_at?: string;
  paid_at?: string;
  created_at: string;
  updated_at: string;
}

export const invoicesApi = {
  list: async (hospitalId?: string, page = 1, limit = 20): Promise<{ data: InvoiceResponse[]; total: number; page: number; size: number; total_pages: number }> => {
    const params = new URLSearchParams();
    if (hospitalId) params.append('hospital_id', hospitalId);
    params.append('page', page.toString());
    params.append('limit', limit.toString());
    return apiFetch(`/invoices?${params.toString()}`);
  },

  get: async (invoiceId: string): Promise<InvoiceResponse> => {
    return apiFetch<InvoiceResponse>(`/invoices/${invoiceId}`);
  },

  download: async (invoiceId: string): Promise<Blob> => {
    const token = await getAuthToken();
    const response = await fetch(`${API_URL}/invoices/${invoiceId}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) {
      throw new Error(`Failed to download invoice: ${response.statusText}`);
    }
    return response.blob();
  },

  generate: async (orderId: string): Promise<{ message: string; invoice: InvoiceResponse }> => {
    return apiFetch(`/invoices/${orderId}/generate`, { method: 'POST' });
  },
};
