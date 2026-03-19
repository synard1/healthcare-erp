import { ReactNode } from 'react';

export function ModulesProvider({ children }: { children: ReactNode }) {
  // StoreClientProvider and StoreClientWrapper removed 
  // to avoid loading unused e-commerce features (like the shopping cart sheet)
  return <>{children}</>;
}
