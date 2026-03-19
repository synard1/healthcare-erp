import { Fragment } from 'react';
import { ChevronRight } from 'lucide-react';
import { useLocation } from 'react-router';
import { HOSPITAL_ADMIN_MENU } from '../menu.config';
import { useMenu } from '@/hooks/use-menu';
import { cn } from '@/lib/utils';

export function Breadcrumb() {
  const { pathname } = useLocation();
  const { getBreadcrumb, isActive } = useMenu(pathname);
  const breadcrumb = getBreadcrumb(HOSPITAL_ADMIN_MENU);

  if (breadcrumb.length === 0) {
    return null;
  }

  return (
    <div className="flex items-center gap-1.5 text-xs font-medium text-gray-600 dark:text-gray-400">
      {breadcrumb.map((item, index) => {
        const active = isActive(item.path);
        const isLast = index === breadcrumb.length - 1;

        return (
          <Fragment key={index}>
            <span
              className={cn(
                'transition-colors duration-200',
                active ? 'text-primary font-semibold' : 'hover:text-primary cursor-pointer',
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
