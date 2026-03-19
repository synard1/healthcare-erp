import { ReactNode } from 'react';
import { CardIntegration } from '@/partials/cards';
import { Switch } from '@/components/ui/switch';

interface IIntegrationsItem {
  logo: string;
  path: string;
  name: string;
  description: string;
  actions: ReactNode;
}
type IIntegrationsItems = Array<IIntegrationsItem>;

const Integrations = () => {
  const items: IIntegrationsItems = [
    {
      logo: 'inferno.svg',
      path: '/account/integrations/ris',
      name: 'RIS',
      description: 'Radiology Information System. Manage radiology scheduling, imaging, and diagnostic reporting.',
      actions: <Switch id="size-sm" size="sm" defaultChecked />,
    },
    {
      logo: 'google-webdev.svg',
      path: '/account/integrations/hris',
      name: 'HRIS',
      description: 'Human Resource Information System. Comprehensive employee, payroll, and shift management.',
      actions: <Switch id="size-sm" size="sm" defaultChecked />,
    }
  ];

  const renderItem = (item: IIntegrationsItem, index: number) => {
    return (
      <CardIntegration
        logo={item.logo}
        path={item.path}
        name={item.name}
        description={item.description}
        actions={item.actions}
        key={index}
      />
    );
  };

  return (
    <div id="integrations_cards">
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-5 lg:gap-7.5">
        {items.map((item, index) => {
          return renderItem(item, index);
        })}
      </div>
    </div>
  );
};

export { Integrations, type IIntegrationsItem, type IIntegrationsItems };
