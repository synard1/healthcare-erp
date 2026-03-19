import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { ScreenLoader } from '@/components/common/screen-loader';
import { useAuth } from './context/auth-context';

export function RequireAuth() {
  const { auth, user, loading } = useAuth();
  const location = useLocation();

  // Remove verification from RequireAuth - let AppRouting handle it
  // This prevents race conditions with AppRouting's verify call

  if (loading) {
    console.log('RequireAuth: Showing loading screen');
    return <ScreenLoader />;
  }

  // Check BOTH token AND user — a stale token without a verified user
  // should not grant access (prevents flash of dashboard on expired sessions)
  if (!auth?.access_token || !user) {
    console.log('RequireAuth: No auth token or user, redirecting to login');
    
    // Clean the next path - remove expired parameter to prevent infinite loop
    let nextPath = location.pathname;
    const searchParams = new URLSearchParams(location.search);
    
    // Remove expired parameter if present
    if (searchParams.has('expired')) {
      searchParams.delete('expired');
      nextPath = location.pathname + (searchParams.toString() ? `?${searchParams.toString()}` : '');
      console.log('RequireAuth: Cleaned expired parameter from redirect path');
    }
    
    return (
      <Navigate
        to={`/auth/signin?next=${encodeURIComponent(nextPath)}`}
        replace
      />
    );
  }

  console.log('RequireAuth: Auth valid, rendering outlet');
  return <Outlet />;
}
