import { PermissionsCheck } from './components';
import { Members } from '../permissions-toggle/components/members';

export function AccountPermissionsCheckContent() {
  return (
    <div className="flex flex-col gap-5 lg:gap-7.5">
      <PermissionsCheck />
      <Members title="Role Members" />
    </div>
  );
}

