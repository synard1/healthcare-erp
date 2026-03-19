'use client';

import { JSX, useCallback, useMemo } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { MenuConfig, MenuItem } from '@/config/types';
import { cn } from '@/lib/utils';
import {
  AccordionMenu,
  AccordionMenuClassNames,
  AccordionMenuGroup,
  AccordionMenuItem,
  AccordionMenuLabel,
  AccordionMenuSub,
  AccordionMenuSubContent,
  AccordionMenuSubTrigger,
} from '@/components/ui/accordion-menu';
import { useAuth } from '@/auth/context/auth-context';
import { isFeatureEnabled } from '@/config/permissions';
import { HOSPITAL_ADMIN_MENU } from '../menu.config';

export function SidebarMenu() {
  const menu = HOSPITAL_ADMIN_MENU;
  const loading = false;
  const { pathname } = useLocation();
  const { user } = useAuth();

  const filteredMenu = useMemo(() => {
    if (!user) return menu;
    
    // First pass: filter out items user doesn't have features for
    const validItems: MenuConfig = [];
    for (const item of menu) {
      if (item.heading) {
        validItems.push(item);
      } else {
        if (item.featureKey && !isFeatureEnabled(user.hospital_features, item.featureKey)) {
          continue;
        }
        // Could also filter nested children here if featureKeys were on children
        validItems.push(item);
      }
    }

    // Second pass: clean up empty headings
    const finalMenu: MenuConfig = [];
    for (let i = 0; i < validItems.length; i++) {
      const current = validItems[i];
      if (current.heading) {
        // Skip if this is the last item OR the next item is also a heading
        const next = validItems[i + 1];
        if (!next || next.heading) {
          continue;
        }
      }
      finalMenu.push(current);
    }
    
    return finalMenu;
  }, [menu, user]);

  const matchPath = useCallback(
    (path: string): boolean =>
      path === pathname || (path.length > 1 && pathname.startsWith(path)),
    [pathname],
  );

  const classNames: AccordionMenuClassNames = {
    root: 'lg:ps-1 space-y-3',
    group: 'gap-px',
    label:
      'uppercase text-xs font-medium text-muted-foreground/70 pt-2.25 pb-px',
    separator: '',
    item: 'h-8 hover:bg-transparent text-accent-foreground hover:text-primary data-[selected=true]:text-primary data-[selected=true]:bg-muted data-[selected=true]:font-medium',
    sub: '',
    subTrigger:
      'h-8 hover:bg-transparent text-accent-foreground hover:text-primary data-[selected=true]:text-primary data-[selected=true]:bg-muted data-[selected=true]:font-medium',
    subContent: 'py-0',
    indicator: '',
  };

  const buildMenu = (items: MenuConfig): JSX.Element[] => {
    return items.map((item: MenuItem, index: number) => {
      if (item.heading) {
        return buildMenuHeading(item, index);
      } else if (item.disabled) {
        return buildMenuItemRootDisabled(item, index);
      } else {
        return buildMenuItemRoot(item, index);
      }
    });
  };

  const buildMenuItemRoot = (item: MenuItem, index: number): JSX.Element => {
    if (item.children) {
      return (
        <AccordionMenuSub key={index} value={item.path || `root-${index}`}>
          <AccordionMenuSubTrigger className="text-sm font-medium">
            {item.icon && <item.icon className="size-4" data-slot="accordion-menu-icon" />}
            <span data-slot="accordion-menu-title">{item.title}</span>
          </AccordionMenuSubTrigger>
          <AccordionMenuSubContent
            type="single"
            collapsible
            parentValue={item.path || `root-${index}`}
            className="ps-6"
          >
            <AccordionMenuGroup>
              {buildMenuItemChildren(item.children, 1)}
            </AccordionMenuGroup>
          </AccordionMenuSubContent>
        </AccordionMenuSub>
      );
    } else {
      return (
        <AccordionMenuItem
          key={index}
          value={item.path || ''}
          className="text-sm font-medium"
        >
          <Link
            to={item.path || '#'}
            className="flex items-center justify-between grow gap-2"
          >
            {item.icon && <item.icon className="size-4" data-slot="accordion-menu-icon" />}
            <span data-slot="accordion-menu-title">{item.title}</span>
          </Link>
        </AccordionMenuItem>
      );
    }
  };

  const buildMenuItemRootDisabled = (
    item: MenuItem,
    index: number,
  ): JSX.Element => {
    return (
      <AccordionMenuItem
        key={index}
        value={item.path || ''}
        className="text-sm font-medium opacity-50 cursor-not-allowed"
        disabled
      >
        <span className="flex items-center gap-2">
          {item.icon && <item.icon className="size-4" data-slot="accordion-menu-icon" />}
          <span data-slot="accordion-menu-title">{item.title}</span>
        </span>
      </AccordionMenuItem>
    );
  };

  const buildMenuHeading = (item: MenuItem, index: number): JSX.Element => {
    return (
      <AccordionMenuLabel key={index} className="uppercase text-xs font-medium text-muted-foreground/70 pt-2.25 pb-px">
        {item.title}
      </AccordionMenuLabel>
    );
  };

  const buildMenuItemChildren = (
    children: MenuConfig,
    level: number,
  ): JSX.Element[] => {
    return children.map((item: MenuItem, index: number) => {
      if (item.heading) {
        return buildMenuHeading(item, index);
      } else if (item.disabled) {
        return buildMenuItemDisabled(item, index);
      } else if (item.children) {
        return buildMenuItemWithChildren(item, index, level);
      } else {
        return buildMenuItemSimple(item, index);
      }
    });
  };

  const buildMenuItemSimple = (item: MenuItem, index: number): JSX.Element => {
    return (
      <AccordionMenuItem
        key={index}
        value={item.path || ''}
        className="text-sm font-medium"
      >
        <Link
          to={item.path || '#'}
          className="flex items-center justify-between grow gap-2"
        >
          <span data-slot="accordion-menu-title">{item.title}</span>
        </Link>
      </AccordionMenuItem>
    );
  };

  const buildMenuItemDisabled = (
    item: MenuItem,
    index: number,
  ): JSX.Element => {
    return (
      <AccordionMenuItem
        key={index}
        value={item.path || ''}
        className="text-sm font-medium opacity-50 cursor-not-allowed"
        disabled
      >
        <span data-slot="accordion-menu-title">{item.title}</span>
      </AccordionMenuItem>
    );
  };

  const buildMenuItemWithChildren = (
    item: MenuItem,
    index: number,
    level: number,
  ): JSX.Element => {
    return (
      <AccordionMenuSub key={index} value={item.path || `sub-${index}`}>
        <AccordionMenuSubTrigger className="text-sm font-medium">
          <span data-slot="accordion-menu-title">{item.title}</span>
        </AccordionMenuSubTrigger>
        <AccordionMenuSubContent
          type="single"
          collapsible
          parentValue={item.path || `sub-${index}`}
          className={cn('ps-4', level > 1 && 'ps-8')}
        >
          <AccordionMenuGroup>
            {item.children && buildMenuItemChildren(item.children, level + 1)}
          </AccordionMenuGroup>
        </AccordionMenuSubContent>
      </AccordionMenuSub>
    );
  };

  return (
    <div className="kt-scrollable-y-hover flex grow shrink-0 py-5 px-5 lg:max-h-[calc(100vh-5.5rem)]">
      {loading && filteredMenu.length === 0 ? (
        <div className="flex flex-col gap-4 w-full animate-pulse">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="h-8 bg-muted rounded-md w-full" />
          ))}
        </div>
      ) : (
        <AccordionMenu
          selectedValue={pathname}
          matchPath={matchPath}
          type="single"
          collapsible
          classNames={classNames}
        >
          <AccordionMenuGroup>{buildMenu(filteredMenu)}</AccordionMenuGroup>
        </AccordionMenu>
      )}
    </div>
  );
}
