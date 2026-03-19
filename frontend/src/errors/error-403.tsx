import { Link } from 'react-router-dom';
import { toAbsoluteUrl } from '@/lib/helpers';

export function Error403() {
  return (
    <>
      <div className="mb-10">
        <img
          src={toAbsoluteUrl('/media/illustrations/19.svg')}
          className="dark:hidden max-h-[160px]"
          alt="access denied"
        />
        <img
          src={toAbsoluteUrl('/media/illustrations/19-dark.svg')}
          className="hidden dark:block max-h-[160px]"
          alt="access denied"
        />
      </div>

      <span className="badge badge-primary badge-outline mb-3">403 Forbidden</span>

      <h3 className="text-2xl font-semibold text-mono text-center mb-2">
        Access Denied
      </h3>

      <div className="text-base text-center text-secondary-foreground mb-10">
        You don't have permission to access this page.&nbsp;
        <Link
          to="/"
          className="text-primary font-medium hover:text-primary-active"
        >
          Return to Dashboard
        </Link>
        .
      </div>
    </>
  );
}
