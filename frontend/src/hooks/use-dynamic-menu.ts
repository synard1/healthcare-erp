import { useState, useEffect, useCallback } from 'react';
import * as LucideIcons from 'lucide-react';
import { MenuConfig } from '@/config/types';
import { useAuth } from '@/auth/context/auth-context';
import { getData, setData } from '@/lib/storage';

const MENU_CACHE_KEY = 'dynamic_menu_cache';
const CACHE_TTL = 24 * 60 * 60 * 1000; // 24 hours

interface CacheEntry {
  data: MenuConfig;
  timestamp: number;
}

export function useDynamicMenu() {
  const [menu, setMenu] = useState<MenuConfig>([]);
  const [loading, setLoading] = useState(true);
  const { auth, user } = useAuth();

  const mapIcon = (iconName?: string) => {
    if (!iconName) return undefined;
    
    // Convert kebab-case or snake_case to PascalCase for Lucide
    const pascalCase = iconName
      .split(/[-_]/)
      .map(part => part.charAt(0).toUpperCase() + part.slice(1))
      .join('');
    
    return (LucideIcons as any)[pascalCase] || (LucideIcons as any)[iconName] || LucideIcons.HelpCircle;
  };

  const adaptMenu = useCallback((backendMenu: any[]): MenuConfig => {
    return backendMenu.map(item => ({
      id: item.id,
      title: item.title,
      icon: mapIcon(item.icon),
      path: item.path,
      children: item.children ? adaptMenu(item.children) : undefined,
    }));
  }, []);

  const fetchMenu = useCallback(async () => {
    if (!auth?.access_token) {
      setLoading(false);
      return;
    }

    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL}/menu`, {
        headers: {
          'Authorization': `Bearer ${auth.access_token}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) throw new Error('Failed to fetch menu');

      const data = await response.json();
      const adapted = adaptMenu(data);
      
      setMenu(adapted);
      setData(MENU_CACHE_KEY, { data: adapted, timestamp: Date.now() });
    } catch (error) {
      console.error('Error fetching dynamic menu:', error);
      // Fallback to cache if available
      const cached = getData(MENU_CACHE_KEY) as CacheEntry | undefined;
      if (cached) {
        setMenu(cached.data);
      }
    } finally {
      setLoading(false);
    }
  }, [auth?.access_token, adaptMenu]);

  useEffect(() => {
    const cached = getData(MENU_CACHE_KEY) as CacheEntry | undefined;
    
    if (cached && (Date.now() - cached.timestamp < CACHE_TTL)) {
      setMenu(cached.data);
      setLoading(false);
      
      // Still fetch in background to refresh cache (stale-while-revalidate)
      fetchMenu();
    } else {
      fetchMenu();
    }
  }, [fetchMenu, user?.hospital_id]);

  return { menu, loading, refreshMenu: fetchMenu };
}
