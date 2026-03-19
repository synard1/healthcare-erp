import { PropsWithChildren, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { BackendAdapter } from '@/auth/adapters/backend-adapter';
import { SupabaseAdapter } from '@/auth/adapters/supabase-adapter';
import { AuthContext } from '@/auth/context/auth-context';
import * as authHelper from '@/auth/lib/helpers';
import { AuthModel, UserModel } from '@/auth/lib/models';

export function AuthProvider({ children }: PropsWithChildren) {
  const [loading, setLoading] = useState(true);
  const [auth, setAuth] = useState<AuthModel | undefined>(() => authHelper.getAuth());
  const [currentUser, setCurrentUser] = useState<UserModel | undefined>();
  const [isAdmin, setIsAdmin] = useState(false);
  const [isHospitalAdmin, setIsHospitalAdmin] = useState(false);

  const initRef = useRef(false);

  useEffect(() => {
    if (initRef.current) return;
    initRef.current = true;

    const initAuth = async () => {
      // Check for backend JWT token
      const backendJwt = localStorage.getItem('backend_jwt');
      if (backendJwt) {
        try {
          const user = await BackendAdapter.getCurrentUser();
          if (user) {
            setCurrentUser(user);
            // Also set auth for backward compatibility
            setAuth({
              access_token: backendJwt,
              refresh_token: ''
            });
          } else {
            // Clear invalid token
            localStorage.removeItem('backend_jwt');
            authHelper.removeAuth();
            setAuth(undefined);
            setCurrentUser(undefined);
          }
        } catch {
          // Clear invalid token
          localStorage.removeItem('backend_jwt');
          authHelper.removeAuth();
          setAuth(undefined);
          setCurrentUser(undefined);
        }
      }
      setLoading(false);
    };

    initAuth();
  }, []);

  useEffect(() => {
    const roleNames = currentUser?.role_names || [];
    setIsAdmin(
      currentUser?.is_admin === true || roleNames.includes('superadmin')
    );
    setIsHospitalAdmin(
      currentUser?.is_hospital_admin === true || roleNames.includes('hospital_admin')
    );
  }, [currentUser]);

  const saveAuth = useCallback((newAuth: AuthModel | undefined) => {
    setAuth(newAuth);
    if (newAuth) {
      authHelper.setAuth(newAuth);
    } else {
      authHelper.removeAuth();
    }
  }, []);

  const verify = useCallback(async () => {
    const backendJwt = localStorage.getItem('backend_jwt');
    if (!backendJwt) {
      // No token, clear auth state
      saveAuth(undefined);
      setCurrentUser(undefined);
      return;
    }
    
    try {
      const user = await BackendAdapter.getCurrentUser();
      if (user) {
        setCurrentUser(user);
        // Update auth state for backward compatibility
        setAuth({
          access_token: backendJwt,
          refresh_token: ''
        });
      } else {
        // Invalid token, clear everything
        localStorage.removeItem('backend_jwt');
        authHelper.removeAuth();
        saveAuth(undefined);
        setCurrentUser(undefined);
      }
    } catch {
      // Error verifying token, clear everything
      localStorage.removeItem('backend_jwt');
      authHelper.removeAuth();
      saveAuth(undefined);
      setCurrentUser(undefined);
    }
  }, [saveAuth]);

  const login = useCallback(async (email: string, password: string) => {
    try {
      const newAuth = await BackendAdapter.login(email, password);
      
      if (!newAuth?.access_token) {
        throw new Error('Login failed - no access token received');
      }
      
      // Save auth using both methods for backward compatibility
      saveAuth(newAuth);
      
      const user = await BackendAdapter.getCurrentUser();
      if (user) {
        setCurrentUser(user);
      } else {
        setCurrentUser(undefined);
      }
      
    } catch (error) {
      // Clear all auth data on login failure
      localStorage.removeItem('backend_jwt');
      authHelper.removeAuth();
      saveAuth(undefined);
      setCurrentUser(undefined);
      throw error;
    }
  }, [saveAuth]);

  const register = useCallback(async (
    email: string,
    password: string,
    password_confirmation: string,
    firstName?: string,
    lastName?: string,
  ) => {
    throw new Error('Registration not implemented via backend API');
  }, []);

  const requestPasswordReset = useCallback(async (email: string) => {
    throw new Error('Password reset not implemented via backend API');
  }, []);

  const resetPassword = useCallback(async (
    password: string,
    password_confirmation: string,
    token?: string,
  ) => {
    await SupabaseAdapter.resetPassword(password, password_confirmation, token);
  }, []);

  const resendVerificationEmail = useCallback(async (email: string) => {
    throw new Error('Resend verification not implemented via backend API');
  }, []);

  const getUser = useCallback(async () => {
    return await BackendAdapter.getCurrentUser();
  }, []);

  const updateProfile = useCallback(async (userData: Partial<UserModel>) => {
    throw new Error('Update profile not implemented via backend API');
  }, []);

  const logout = useCallback(() => {
    BackendAdapter.logout();
    // Clear both storage methods
    localStorage.removeItem('backend_jwt');
    authHelper.removeAuth();
    saveAuth(undefined);
    setCurrentUser(undefined);
  }, [saveAuth]);

  const contextValue = useMemo(() => ({
    loading,
    setLoading,
    auth,
    saveAuth,
    user: currentUser,
    setUser: setCurrentUser,
    login,
    register,
    requestPasswordReset,
    resetPassword,
    resendVerificationEmail,
    getUser,
    updateProfile,
    logout,
    verify,
    isAdmin,
    isHospitalAdmin,
    hospitalCode: currentUser?.hospital_code,
  }), [
    loading,
    auth,
    saveAuth,
    currentUser,
    login,
    register,
    requestPasswordReset,
    resetPassword,
    resendVerificationEmail,
    getUser,
    updateProfile,
    logout,
    verify,
    isAdmin,
    isHospitalAdmin,
  ]);

  return (
    <AuthContext.Provider value={contextValue}>
      {children}
    </AuthContext.Provider>
  );
}
