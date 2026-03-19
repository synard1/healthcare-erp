import { forwardRef } from 'react';
import { Hospitals, HospitalsRef } from './components';

export const HospitalTenantsContent = forwardRef<HospitalsRef>((props, ref) => {
  return (
    <div className="grid gap-5 lg:gap-7.5">
      <Hospitals ref={ref} />
    </div>
  );
});

HospitalTenantsContent.displayName = 'HospitalTenantsContent';
