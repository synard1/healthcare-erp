import { Fragment } from 'react';
import { ChevronRight } from 'lucide-react';
import { useLocation } from 'react-router';
import { MENU_SIDEBAR } from '@/config/menu.config';
import { MenuItem } from '@/config/types';
import { cn } from '@/lib/utils';
import { useMenu } from '@/hooks/use-menu';

export function Breadcrumb() {
  const { pathname } = useLocation();
  const { getBreadcrumb, isActive } = useMenu(pathname);
  
  const items: MenuItem[] = getBreadcrumb(MENU_SIDEBAR);

  if (items.length === 0) {
    return null;
  }

  return (
    <div className="flex items-center gap-1.5 text-xs font-medium text-gray-600 dark:text-gray-400">
      {items.map((item, index) => {
        const active = isActive(item.path);
        const isLast = index === items.length - 1;

        return (
          <Fragment key={index}>
            <span
              className={cn(
                'transition-colors duration-200',
                active ? 'text-primary' : 'hover:text-primary cursor-pointer'
              )}
            >
              {item.title}
            </span>
            {!isLast && <ChevronRight className="size-3 text-gray-400" />}
          </Fragment>
        );
      })}
    </div>
  );
}
