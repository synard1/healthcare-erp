import { AuthModel, UserModel } from '@/auth/lib/models';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

interface BackendUser {
  id: string;
  email: string;
  full_name?: string;
  hospital_id?: string;
  role_names: string[];
  permissions: string[];
  is_admin: boolean;
  is_hospital_admin: boolean;
  hospital_code?: string;
  department?: string;
  is_active: boolean;
}

/**
 * Backend API adapter - all requests go through the backend API.
 * No direct Supabase calls.
 */
export const BackendAdapter = {
  /**
   * Login with email and password via backend API.
   */
  async login(email: string, password: string): Promise<AuthModel> {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    const response = await fetch(`${API_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData.toString(),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Login failed');
    }

    const data = await response.json();
    
    // Store JWT for future requests - use localStorage for persistence
    localStorage.setItem('backend_jwt', data.access_token);

    return {
      access_token: data.access_token,
      refresh_token: '',
    };
  },

  /**
   * Get current user from backend API.
   */
  async getCurrentUser(): Promise<UserModel | null> {
    const token = localStorage.getItem('backend_jwt');
    if (!token) {
      return null;
    }

    try {
      const response = await fetch(`${API_URL}/auth/me`, {
        headers: { 
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        console.warn('BackendAdapter: Failed to get current user');
        return null;
      }

      const user: BackendUser = await response.json();

      return {
        id: user.id,
        email: user.email,
        email_verified: true,
        username: user.email.split('@')[0],
        first_name: user.full_name?.split(' ')[0] || '',
        last_name: user.full_name?.split(' ').slice(1).join(' ') || '',
        fullname: user.full_name || '',
        occupation: '',
        company_name: '',
        phone: '',
        roles: user.role_names,
        role_names: user.role_names,
        permissions: user.permissions,
        hospital_features: {},
        pic: '',
        language: 'en',
        is_admin: user.is_admin,
        is_hospital_admin: user.is_hospital_admin,
        hospital_id: user.hospital_id || '',
        hospital_name: '',
        hospital_code: user.hospital_code || '',
        department: user.department || '',
        is_active: user.is_active,
        created_at: '',
      };
    } catch (error) {
      console.error('BackendAdapter: Error getting current user:', error);
      return null;
    }
  },

  /**
   * Logout - clear tokens.
   */
  async logout(): Promise<void> {
    localStorage.removeItem('backend_jwt');
  },

  /**
   * Get permissions from stored JWT.
   */
  getPermissionsFromToken(): { permissions: string[]; role_names: string[]; hospital_features: Record<string, boolean> } {
    try {
      const backendJwt = localStorage.getItem('backend_jwt');
      if (!backendJwt) {
        return { permissions: [], role_names: [], hospital_features: {} };
      }

      const payload = JSON.parse(atob(backendJwt.split('.')[1]));
      return {
        permissions: payload.permissions || [],
        role_names: payload.roles || [],
        hospital_features: payload.hospital_features || {},
      };
    } catch (error) {
      console.error('Error decoding token:', error);
      return { permissions: [], role_names: [], hospital_features: {} };
    }
  },
};

/**
 * Legacy Supabase adapter - kept for reference but should not be used directly.
 * @deprecated Use BackendAdapter instead.
 */
export const SupabaseAdapter = {
  async login(email: string, password: string): Promise<AuthModel> {
    throw new Error('Use BackendAdapter.login() instead');
  },
  async getCurrentUser(): Promise<UserModel | null> {
    return await BackendAdapter.getCurrentUser();
  },
  async logout(): Promise<void> {
    await BackendAdapter.logout();
  },
  getPermissionsFromToken() {
    return BackendAdapter.getPermissionsFromToken();
  },
};
