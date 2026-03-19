import {
  Building,
  LayoutGrid,
  Shield,
  Users,
  ShoppingCart,
  History,
} from 'lucide-react';
import { type MenuConfig } from './types';

export const ERP_SIDEBAR: MenuConfig = [
  {
    title: 'Dashboards',
    icon: LayoutGrid,
    children: [
      { title: 'Main Dashboard', path: '/' },
    ],
  },
  { heading: 'Hospital Base' },
  {
    title: 'Tenants',
    icon: Building,
    children: [
      { title: 'List', path: '/tenants' },
    ],
  },
  { heading: 'Administration' },
  {
    title: 'User Management',
    icon: Users,
    children: [
      { title: 'Users List', path: '/network/user-table/saas-users' },
    ],
  },
  {
    title: 'Roles & Permissions',
    icon: Shield,
    children: [
      { title: 'Roles', path: '/roles' },
      { title: 'Permissions', path: '/permissions' },
      { title: 'Permission Groups', path: '/permission-groups' },
      { title: 'Modules', path: '/modules' },
    ],
  },
  {
    title: 'Audit Logs',
    icon: History,
    children: [
      { title: 'Activity Logs', path: '/admin/audit-log' },
    ],
  },
  {
    title: 'Products & Subscriptions',
    icon: ShoppingCart,
    children: [
      { title: 'Products', path: '/products' },
    ],
  },
];

// Re-export for compatibility with other demo layouts (lazy-loaded)
export const MENU_SIDEBAR = ERP_SIDEBAR;
export const MENU_MEGA: MenuConfig = ERP_SIDEBAR;
export const MENU_MEGA_MOBILE: MenuConfig = ERP_SIDEBAR;
export const MENU_SIDEBAR_CUSTOM: MenuConfig = [];
export const MENU_SIDEBAR_COMPACT: MenuConfig = ERP_SIDEBAR;
export const MENU_ROOT: MenuConfig = [];
export const MENU_HELP: MenuConfig = [];
