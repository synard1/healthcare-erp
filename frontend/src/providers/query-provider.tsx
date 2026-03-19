'use client';

import { ReactNode, useState, useEffect } from 'react';
import { RiErrorWarningFill } from '@remixicon/react';
import {
  QueryCache,
  QueryClient,
  QueryClientProvider,
  onlineManager,
} from '@tanstack/react-query';
import { toast } from 'sonner';
import { Alert, AlertIcon, AlertTitle } from '@/components/ui/alert';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';

const QueryProvider = ({ children }: { children: ReactNode }) => {
  // Phase 8: Advanced Frontend Caching Setup
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            // Advanced caching: Data is fresh for 5 minutes (won't trigger background refetch)
            staleTime: 1000 * 60 * 5, 
            
            // Data stays in cache for 24 hours even if unused (good for offline/returning)
            gcTime: 1000 * 60 * 60 * 24, 
            
            // Smart refetching
            refetchOnWindowFocus: process.env.NODE_ENV === 'production',
            refetchOnReconnect: 'always', // Critical for offline support
            
            // Advanced Retry Strategy (Offline resilience)
            retry: (failureCount, error: any) => {
              // Don't retry auth or resource not found errors
              if (error?.response?.status >= 400 && error?.response?.status < 500) {
                return false;
              }
              // Only retry up to 3 times for 5xx or network errors
              return failureCount < 3;
            },
            // Exponential backoff for retries
            retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
          },
          mutations: {
            // Optimistic UX pattern: consider network errors for retries
            retry: 1,
            networkMode: 'offlineFirst', // Wait for connection to fire mutations
          }
        },
        queryCache: new QueryCache({
          onError: (error, query) => {
            // Performance/Error monitoring (Phase 8/9 overlap)
            console.error(`Query Failed [${query.queryHash}]:`, error);
            
            const message = error.message || 'Something went wrong. Please try again.';

            toast.custom(
              () => (
                <Alert variant="mono" icon="destructive" close={false}>
                  <AlertIcon>
                    <RiErrorWarningFill />
                  </AlertIcon>
                  <AlertTitle>{message}</AlertTitle>
                </Alert>
              ),
              {
                position: 'top-center',
                id: `query-error-${query.queryHash}`, // Prevent duplicate toasts
              },
            );
          },
          // Phase 8: Performance Monitoring Hook
          onSuccess: (data, query) => {
            // Check time it took for the query to fulfill (simplified tracking)
            if (query.state.dataUpdatedAt > 0 && query.state.fetchMeta) {
              // Can integrate with frontend analytics here
            }
          }
        }),
      }),
  );

  // Setup Network Connection monitoring for Offline Support Refetch
  useEffect(() => {
    // Custom network monitoring for React Query
    const unsubscribe = onlineManager.subscribe((isOnline) => {
      if (isOnline) {
        toast.success("Connection restored. Syncing data...", {
           position: 'bottom-right'
        });
      } else {
        toast.error("You are currently offline. Using cached data.", {
           position: 'bottom-right',
           duration: 5000,
        });
      }
    });
    
    return () => unsubscribe();
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      {children}
      {/* Devtools help with monitoring cache performance during development */}
      <ReactQueryDevtools initialIsOpen={false} position="bottom" />
    </QueryClientProvider>
  );
};

export { QueryProvider };
