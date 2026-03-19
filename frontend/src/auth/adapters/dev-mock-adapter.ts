import { AuthModel, UserModel } from '@/auth/lib/models';
import { jwt } from 'jsonwebtoken';

/**
 * Development mock adapter that provides fake authentication
 * for testing the permission groups interface without requiring
 * actual Supabase login.
 */
export const DevMockAdapter = {
  /**
   * Generate a mock JWT token for development
   */
  generateMockToken(): AuthModel {
    // Use the same secret as the backend expects
    const SUPABASE_JWT_SECRET = 'gc+Ys8OtbVdBccbPvKLW8t8LxaRasTxW5UdVjWFDtg9LUsYkc3PDhEy60M+qDX+rDWA/UrXCxRCLey0cMxdZgg==';
    
    const payload = {
      sub: 'dev-user-id',
      email: 'dev@example.com',
      roles: ['superadmin'],
      exp: Math.floor(Date.now() / 1000) + 3600 // 1 hour from now
    };

    // In a real implementation, we'd use jwt.sign() here
    // For now, we'll just return a mock token structure
    return {
      access_token: 'dev-mock-token',
      refresh_token: 'dev-mock-refresh-token'
    };
  },

  /**
   * Mock login that returns a fake auth token
   */
  async login(email: string, password: string): Promise<AuthModel> {
    console.log('🔧 DevMockAdapter: Using mock authentication');
    return this.generateMockToken();
  },

  /**
   * Mock register
   */
  async register(
    email: string,
    password: string,
    password_confirmation: string,
    firstName?: string,
    lastName?: string,
  ): Promise<AuthModel> {
    console.log('🔧 DevMockAdapter: Using mock registration');
    return this.generateMockToken();
  },

  /**
   * Mock getCurrentUser
   */
  async getCurrentUser(): Promise<UserModel | null> {
    console.log('🔧 DevMockAdapter: Returning mock user');
    return {
      id: 'dev-user-id',
      email: 'dev@example.com',
      email_verified: true,
      username: 'devuser',
      first_name: 'Dev',
      last_name: 'User',
      fullname: 'Dev User',
      occupation: 'Developer',
      company_name: 'Hospital ERP',
      phone: '',
      roles: [],
      role_names: ['superadmin'],
      permissions: [],
      hospital_features: {},
      pic: '',
      language: 'en',
      is_admin: true,
      is_hospital_admin: true,
      hospital_id: '',
      hospital_name: '',
      hospital_code: '',
      department: '',
      is_active: true,
      created_at: new Date().toISOString(),
    };
  },

  /**
   * Mock logout
   */
  async logout(): Promise<void> {
    console.log('🔧 DevMockAdapter: Mock logout');
  },

  /**
   * Mock password reset
   */
  async requestPasswordReset(email: string): Promise<void> {
    console.log('🔧 DevMockAdapter: Mock password reset request');
  },

  /**
   * Mock reset password
   */
  async resetPassword(password: string, password_confirmation: string): Promise<void> {
    console.log('🔧 DevMockAdapter: Mock password reset');
  },

  /**
   * Mock resend verification email
   */
  async resendVerificationEmail(email: string): Promise<void> {
    console.log('🔧 DevMockAdapter: Mock resend verification');
  },

  /**
   * Mock update user profile
   */
  async updateUserProfile(userData: Partial<UserModel>): Promise<UserModel> {
    console.log('🔧 DevMockAdapter: Mock profile update');
    return await this.getCurrentUser() as UserModel;
  },

  /**
   * Mock permissions extraction
   */
  async getPermissionsFromToken(accessToken: string): Promise<{ permissions: string[]; role_names: string[]; hospital_features: Record<string, boolean> }> {
    return {
      permissions: ['permissions:permissions:read', 'permissions:permissions:create', 'permissions:permissions:update', 'permissions:permissions:delete'],
      role_names: ['superadmin'],
      hospital_features: {}
    };
  }
};