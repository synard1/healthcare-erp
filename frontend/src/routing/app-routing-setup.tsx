import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router';
import { AuthRouting } from '@/auth/auth-routing';
import { RequireAuth } from '@/auth/require-auth';
import { ErrorRouting } from '@/errors/error-routing';
import { ScreenLoader } from '@/components/common/screen-loader';
import { ProtectedLayout } from './protected-layout';

// ─── Lazy-load LAYOUTS so they are code-split ─────────────────────
// This is the key: Demo1Layout eagerly imports StoreClientTopbar and
// other heavy components. By lazy-loading the layout itself, we prevent
// the entire SuperAdmin module tree from loading when a HospitalAdmin logs in.
const Demo1Layout = lazy(() =>
  import('@/layouts/demo1/layout').then(m => ({ default: m.Demo1Layout }))
);
const HospitalAdminLayout = lazy(() =>
  import('@/layouts/hospital-admin/layout').then(m => ({ default: m.HospitalAdminLayout }))
);

// ─── Lazy-load route groups as single chunks ──────────────────────
// Instead of importing from barrel files (which chain-load everything
// in Vite dev mode), we lazy-load entire route groups.
const SuperAdminRoutes = lazy(() =>
  import('./routes/superadmin-routes').then(m => ({ default: m.SuperAdminRoutes }))
);
const HospitalAdminRoutes = lazy(() =>
  import('./routes/hospital-admin-routes').then(m => ({ default: m.HospitalAdminRoutes || m.default }))
);

// ─── Suspense wrapper ─────────────────────────────────────────────
function LazyPage({ children }: { children: React.ReactNode }) {
  return <Suspense fallback={<ScreenLoader />}>{children}</Suspense>;
}

export function AppRoutingSetup() {
  return (
    <Routes>
      <Route element={<RequireAuth />}>
        <Route element={<ProtectedLayout />}>
          <Route element={<LazyPage><Demo1Layout /></LazyPage>}>
            <Route path="/*" element={<LazyPage><SuperAdminRoutes /></LazyPage>} />
          </Route>

          <Route element={<LazyPage><HospitalAdminLayout /></LazyPage>}>
            <Route path="/hospital-admin/*" element={<LazyPage><HospitalAdminRoutes /></LazyPage>} />
          </Route>
        </Route>
      </Route>
      <Route path="error/*" element={<ErrorRouting />} />
      <Route path="auth/*" element={<AuthRouting />} />
      <Route path="*" element={<Navigate to="/error/404" />} />
    </Routes>
  );
}
