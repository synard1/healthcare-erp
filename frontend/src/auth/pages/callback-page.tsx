import { useEffect, useState } from 'react';
import { useAuth } from '@/auth/context/auth-context';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { SupabaseAdapter } from '@/auth/adapters/supabase-adapter';

/**
 * Callback page for OAuth authentication redirects.
 * This component handles the authentication flow after a user signs in with a third-party provider.
 */
export function CallbackPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const { saveAuth, setUser: setCurrentUser } = useAuth();

  useEffect(() => {
    // Get error parameters
    const errorParam = searchParams.get('error');
    const errorDescription = searchParams.get('error_description');

    if (errorParam) {
      setError(errorDescription || 'Authentication failed');
        // After a delay, redirect to signin page with error params
        setTimeout(() => {
          navigate(
            `/auth/signin?error=${errorParam}&error_description=${encodeURIComponent(errorDescription || 'Authentication failed')}`,
            { replace: true }
          );
        }, 1500);
      return;
    }

    const handleCallback = async () => {
      try {
        console.log('Processing OAuth callback');

        const authModel = await SupabaseAdapter.handleOAuthCallback();

        // Save auth data to context and local storage
        saveAuth(authModel);
        console.log('Auth data saved to context');

        // Get the next URL - either from query param or default to root
        // Clean expired=true parameter to prevent infinite loop
        let nextPath = searchParams.get('next') || '/';
        
        if (nextPath.includes('expired=true')) {
          const url = new URL(nextPath, window.location.origin);
          url.searchParams.delete('expired');
          url.searchParams.delete('error');
          url.searchParams.delete('error_description');
          nextPath = url.pathname + url.search;
          console.log('CallbackPage: Cleaned expired parameter from next path');
        }

        // Navigate to the target page
        console.log('Redirecting to:', nextPath);
        navigate(nextPath);
      } catch (err) {
        console.error('Error processing OAuth callback:', err);
        setError('An unexpected error occurred during authentication');

        // Redirect to login page after showing error
        setTimeout(() => {
          navigate(
            '/auth/signin?error=auth_callback_error&error_description=Failed to complete authentication',
          );
        }, 1500);
      }
    };

    handleCallback();
  }, [navigate, searchParams, saveAuth, setCurrentUser]);

  return (
    <div className="flex flex-col items-center justify-center min-h-screen p-4 text-center">
      {error ? (
        <div className="space-y-4">
          <h2 className="text-xl font-semibold text-destructive">
            Authentication Error
          </h2>
          <p className="text-muted-foreground">{error}</p>
          <p className="text-sm">Redirecting to sign-in page...</p>
        </div>
      ) : null}
    </div>
  );
}
