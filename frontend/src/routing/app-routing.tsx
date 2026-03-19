import { useEffect, useRef, useState } from 'react';
import { useAuth } from '@/auth/context/auth-context';
import { useLocation, useNavigate } from 'react-router';
import { useLoadingBar } from 'react-top-loading-bar';
import { AppRoutingSetup } from './app-routing-setup';

export function AppRouting() {
  const { start, complete } = useLoadingBar({
    color: 'var(--color-primary)',
    shadow: false,
    waitingTime: 400,
    transitionTime: 200,
    height: 2,
  });

  const { verify, setLoading } = useAuth();
  const [previousLocation, setPreviousLocation] = useState('');
  const location = useLocation();
  const navigate = useNavigate();
  const path = location.pathname.trim();
  const isFirstLoad = useRef(true);

  // First load: verify once then mark loading done
  useEffect(() => {
    if (isFirstLoad.current) {
      isFirstLoad.current = false;
      
      // Clean expired=true parameter from URL immediately on app start
      const searchParams = new URLSearchParams(location.search);
      if (searchParams.has('expired')) {
        console.log('AppRouting: Cleaning expired parameter on app start');
        searchParams.delete('expired');
        const newSearch = searchParams.toString();
        const newUrl = `${location.pathname}${newSearch ? `?${newSearch}` : ''}`;
        
        if (newUrl !== location.pathname + location.search) {
          navigate(newUrl, { replace: true });
        }
      }
      
      console.log('AppRouting: Initial auth verification');
      verify().finally(() => {
        console.log('AppRouting: Auth verification completed');
        setLoading(false);
      }).catch(error => {
        console.error('AppRouting: Verification failed:', error);
        setLoading(false);
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // Run ONCE on mount

  // Route change: show loading bar, but do NOT re-verify auth on every navigation.
  // Auth is verified once on mount; re-verification on every route change was
  // causing the Supabase "user" endpoint to be hammered repeatedly.
  useEffect(() => {
    if (!isFirstLoad.current) {
      start('static');

      // Clean expired=true parameter from URL to prevent infinite loop
      const searchParams = new URLSearchParams(location.search);
      if (searchParams.has('expired')) {
        console.log('AppRouting: Cleaning expired parameter from URL');
        searchParams.delete('expired');
        const newSearch = searchParams.toString();
        const newUrl = `${location.pathname}${newSearch ? `?${newSearch}` : ''}`;
        
        // Only navigate if we're not already on the clean URL
        if (newUrl !== location.pathname + location.search) {
          navigate(newUrl, { replace: true });
        }
      }

      // Small delay for loading bar animation
      const timer = setTimeout(() => {
        setPreviousLocation(path);
        complete();
        if (path === previousLocation) {
          setPreviousLocation('');
        }
      }, 100);

      return () => clearTimeout(timer);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location]);

  // Scroll to top on route change
  useEffect(() => {
    if (!CSS.escape(window.location.hash)) {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }, [previousLocation]);

  return <AppRoutingSetup />;
}
