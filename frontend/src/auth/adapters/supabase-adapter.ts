import { AuthModel, UserModel } from '@/auth/lib/models';
import { BackendAdapter } from '@/auth/adapters/backend-adapter';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

/**
 * Backend adapter with hybrid auth:
 * - Backend handles authentication, roles, and permissions (custom JWT with RBAC data)
 * - Frontend does not connect to Supabase directly
 *
 * Login flow:
 * 1. Backend /auth/login → Custom JWT with roles & permissions
 * 2. Store backend JWT in localStorage for role extraction
 */
export const SupabaseAdapter = {
  /**
   * Login with email and password.
   * Calls both Supabase (session) and backend (roles/permissions).
   */
  async login(email: string, password: string): Promise<AuthModel> {
    const backendJwt = await this.exchangeBackendJwtWithPassword(email, password);

    if (!backendJwt) {
      throw new Error('Login failed - no access token received');
    }

    return {
      access_token: backendJwt,
      refresh_token: '',
    };
  },

  async exchangeBackendJwtWithPassword(email: string, password: string): Promise<string | null> {
    try {
      const formData = new URLSearchParams();
      formData.append('username', email);
      formData.append('password', password);

      const backendResponse = await fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: formData.toString(),
      });

      if (!backendResponse.ok) {
        console.warn('SupabaseAdapter: Backend login failed, roles may be unavailable');
        return null;
      }

      const backendData = await backendResponse.json();
      if (backendData?.access_token) {
        localStorage.setItem('backend_jwt', backendData.access_token);
        console.log('SupabaseAdapter: Backend login successful, roles JWT stored');
        return backendData.access_token;
      }

      console.warn('SupabaseAdapter: Backend login returned no access token');
      return null;
    } catch (backendError) {
      console.warn('SupabaseAdapter: Backend login request failed:', backendError);
      return null;
    }
  },

  async handleOAuthCallback(): Promise<AuthModel> {
    const backendJwt = localStorage.getItem('backend_jwt');
    if (backendJwt) {
      return { access_token: backendJwt, refresh_token: '' };
    }

    const user = await BackendAdapter.getCurrentUser();
    if (!user) {
      throw new Error('OAuth login failed - no backend session found');
    }

    const updatedJwt = localStorage.getItem('backend_jwt');
    if (!updatedJwt) {
      throw new Error('OAuth login failed - no access token received');
    }

    return {
      access_token: updatedJwt,
      refresh_token: '',
    };
  },

  /**
   * Login with OAuth provider (Google, GitHub, etc.)
   */
  async signInWithOAuth(
    provider:
      | 'google'
      | 'github'
      | 'facebook'
      | 'twitter'
      | 'discord'
      | 'slack',
    options?: { redirectTo?: string },
  ): Promise<void> {
    const redirectTo =
      options?.redirectTo || `${window.location.origin}/auth/callback`;

    const backendResponse = await fetch(`${API_URL}/auth/oauth/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ provider, redirect_to: redirectTo }),
    });

    if (!backendResponse.ok) {
      const errorBody = await backendResponse.json().catch(() => ({}));
      throw new Error(errorBody.detail || 'Failed to start OAuth login');
    }

    const data = await backendResponse.json();
    const authUrl = data?.auth_url;

    if (!authUrl) {
      throw new Error('OAuth login failed - missing authorization URL');
    }

    window.location.href = authUrl;
  },

  /**
   * Register a new user
   */
  async register(
    email: string,
    password: string,
    password_confirmation: string,
    firstName?: string,
    lastName?: string,
  ): Promise<AuthModel> {
    if (password !== password_confirmation) {
      throw new Error('Passwords do not match');
    }

    const response = await fetch(`${API_URL}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email,
        password,
        password_confirmation,
        first_name: firstName,
        last_name: lastName,
      }),
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      throw new Error(errorBody.detail || 'Registration failed');
    }

    return { access_token: '', refresh_token: '' };
  },

  /**
   * Request password reset
   */
  async requestPasswordReset(email: string): Promise<void> {
    const response = await fetch(`${API_URL}/auth/reset-password`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email }),
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      throw new Error(errorBody.detail || 'Password reset request failed');
    }
  },

  /**
   * Reset password with token
   */
  async resetPassword(
    password: string,
    password_confirmation: string,
    token?: string,
  ): Promise<void> {
    if (password !== password_confirmation) {
      throw new Error('Passwords do not match');
    }

    const response = await fetch(`${API_URL}/auth/reset-password/confirm`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ password, password_confirmation, token }),
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      throw new Error(errorBody.detail || 'Password reset failed');
    }
  },

  /**
   * Request another verification email
   */
  async resendVerificationEmail(email: string): Promise<void> {
    const response = await fetch(`${API_URL}/auth/resend-verification`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email }),
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      throw new Error(errorBody.detail || 'Resend verification failed');
    }
  },

  /**
   * Extract permissions, role names and hospital features from JWT token.
   * Tries the backend JWT first (which has roles/permissions), then
   * falls back to decoding the provided token.
   */
  getPermissionsFromToken(): { permissions: string[]; role_names: string[]; hospital_features: Record<string, boolean> } {
    try {
      // Priority: use backend JWT which has roles & permissions
      const backendJwt = localStorage.getItem('backend_jwt');
      const tokenToDecode = backendJwt;

      if (!tokenToDecode) {
        console.warn('SupabaseAdapter: No backend JWT available for role extraction');
        return { permissions: [], role_names: [], hospital_features: {} };
      }

      const payload = JSON.parse(atob(tokenToDecode.split('.')[1]));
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

  /**
   * Get current user via backend API.
   */
  async getCurrentUser(): Promise<UserModel | null> {
    try {
      return await BackendAdapter.getCurrentUser();
    } catch (error) {
      console.error('SupabaseAdapter: getCurrentUser unexpected error:', error);
      return null;
    }
  },

  /**
   * Update user profile (stored in metadata)
   */
  async updateUserProfile(userData: Partial<UserModel>): Promise<UserModel> {
    throw new Error('Update profile not implemented via backend API');
  },

  /**
   * Logout the current user
   */
  async logout(): Promise<void> {
    await BackendAdapter.logout();
  },
};
