import { Fragment, useRef } from 'react';
import {
  Toolbar,
  ToolbarActions,
  ToolbarDescription,
  ToolbarHeading,
  ToolbarPageTitle,
} from '@/partials/common/toolbar';
import { useSettings } from '@/providers/settings-provider';
import { Button } from '@/components/ui/button';
import { Container } from '@/components/common/container';
import { HospitalTenantsContent, HospitalsRef } from '.';

export function HospitalTenantsPage() {
  const { settings } = useSettings();
  const hospitalsRef = useRef<HospitalsRef>(null);

  const handleAddHospital = () => {
    hospitalsRef.current?.openAddDialog();
  };

  return (
    <Fragment>
      {settings?.layout === 'demo1' && (
        <Container>
          <Toolbar>
            <ToolbarHeading>
              <ToolbarPageTitle text="Hospitals / Tenants" />
              <ToolbarDescription>
                Manage hospital tenants in the system.
              </ToolbarDescription>
            </ToolbarHeading>
            <ToolbarActions>
              <Button variant="primary" id="hospital-add-btn" onClick={handleAddHospital}>
                Add Hospital
              </Button>
            </ToolbarActions>
          </Toolbar>
        </Container>
      )}
      <Container>
        <HospitalTenantsContent ref={hospitalsRef} />
      </Container>
    </Fragment>
  );
}
