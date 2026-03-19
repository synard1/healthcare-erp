const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

/**
 * Fetch helper with JWT authentication
 */
async function apiFetch(endpoint: string, options: RequestInit = {}): Promise<any> {
  const token = localStorage.getItem('access_token');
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
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `HTTP ${response.status}: ${response.statusText}`);
  }

  return response.json();
}

// ==================== Superadmin Dashboard Interfaces ====================

export interface HospitalMetrics {
  total: number;
  active: number;
  inactive: number;
}

export interface PendingOrderInfo {
  order_number: string;
  total_amount: number;
  created_at: string;
}

export interface PendingOrdersMetrics {
  count: number;
  recent: PendingOrderInfo[];
}

export interface LicenseExpirationInfo {
  product_name: string;
  expiration_date: string;
  seat_count: number;
}

export interface LicenseExpirationsMetrics {
  next_30_days: number;
  expiring_soon: LicenseExpirationInfo[];
}

export interface SystemHealthMetrics {
  api_response_time_ms: number;
  db_status: 'ok' | 'degraded' | 'down';
  error_rate_last_hour: number;
}

export interface ActivityLogInfo {
  user_name: string;
  action: string;
  hospital_name: string;
  created_at: string;
}

export interface RevenueSummary {
  today: number;
  this_month: number;
  this_year: number;
}

export interface SuperadminDashboardMetrics {
  hospitals: HospitalMetrics;
  pending_orders: PendingOrdersMetrics;
  license_expirations: LicenseExpirationsMetrics;
  system_health: SystemHealthMetrics;
  recent_activity: ActivityLogInfo[];
  revenue_summary: RevenueSummary;
}

// ==================== Hospital Admin Dashboard Interfaces ====================

export interface ActiveLicenseInfo {
  product_name: string;
  plan_type: string;
  seat_count: number;
  expiration_date: string | null;
}

export interface ShoppingCartMetrics {
  item_count: number;
  estimated_total: number;
}

export interface RecentOrderInfo {
  order_number: string;
  status: string;
  total_amount: number;
  created_at: string;
}

export interface UserCountMetrics {
  total: number;
  active_this_week: number;
}

export interface FeaturedProductInfo {
  id: string;
  name: string;
  description: string | null;
  price: number | null;
  [key: string]: any; // Allow additional product fields
}

export interface NotificationInfo {
  type: string;
  title: string;
  message: string;
  created_at: string;
}

export interface HospitalAdminDashboardMetrics {
  active_licenses: ActiveLicenseInfo[];
  shopping_cart: ShoppingCartMetrics;
  recent_orders: RecentOrderInfo[];
  user_count: UserCountMetrics;
  featured_products: FeaturedProductInfo[];
  notifications: NotificationInfo[];
}

// ==================== API Functions ====================

/**
 * Fetch superadmin dashboard metrics
 */
export async function getSuperadminDashboardMetrics(): Promise<SuperadminDashboardMetrics> {
  return apiFetch('/admin/dashboard/metrics');
}

/**
 * Fetch hospital admin dashboard metrics
 */
export async function getHospitalAdminDashboardMetrics(): Promise<HospitalAdminDashboardMetrics> {
  return apiFetch('/hospital-admin/dashboard/metrics');
}
