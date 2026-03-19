import { useState } from 'react';
import { HexagonBadge } from '@/partials/common/hexagon-badge';
import {
  BarChart3, Building, CreditCard, FileText, Heart, LucideIcon, Map,
  MousePointerClick, Pill, Settings, ShieldCheck, ShieldOff, Store, Users,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Switch } from '@/components/ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Dialog, DialogBody, DialogClose, DialogContent, DialogDescription,
  DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';

interface IPermissionsToggleItem {
  icon: LucideIcon;
  title: string;
  description: string;
  checked: boolean;
  module: string;
}
type IPermissionsToggleItems = Array<IPermissionsToggleItem>;

// ===== Add Permission Dialog =====
const AddPermissionDialog = ({ open, onOpenChange }: { open: boolean; onOpenChange: (v: boolean) => void }) => (
  <Dialog open={open} onOpenChange={onOpenChange}>
    <DialogContent className="max-w-lg">
      <DialogHeader>
        <DialogTitle>Add New Permission</DialogTitle>
        <DialogDescription>Define a new permission module for the ERP system.</DialogDescription>
      </DialogHeader>
      <DialogBody>
        <div className="space-y-4">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="permName">Permission Name *</Label>
            <Input id="permName" placeholder="e.g., Inventory Management" />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="permModule">Module Category *</Label>
            <Select><SelectTrigger><SelectValue placeholder="Select category" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="clinical">Clinical</SelectItem>
                <SelectItem value="operational">Operational</SelectItem>
                <SelectItem value="administrative">Administrative</SelectItem>
                <SelectItem value="financial">Financial</SelectItem>
                <SelectItem value="system">System</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="permDesc">Description</Label>
            <Textarea id="permDesc" placeholder="What does this permission control?" rows={2} />
          </div>
          <div className="flex items-center gap-2">
            <Switch id="permDefault" size="sm" />
            <Label htmlFor="permDefault" className="text-sm">Enable by default for new roles</Label>
          </div>
        </div>
      </DialogBody>
      <DialogFooter>
        <DialogClose asChild><Button variant="outline">Cancel</Button></DialogClose>
        <Button>Add Permission</Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
);

const PermissionsToggle = () => {
  const [selectedRole, setSelectedRole] = useState('hospital_admin');
  const [addOpen, setAddOpen] = useState(false);

  const items: IPermissionsToggleItems = [
    { icon: Settings, title: 'System Settings', description: 'View and update global ERP system configuration and preferences.', checked: true, module: 'System' },
    { icon: Users, title: 'User Management', description: 'Create, edit, deactivate user accounts and assign roles.', checked: true, module: 'Administration' },
    { icon: Building, title: 'Hospital Management', description: 'Manage hospital profiles, departments, and branch settings.', checked: true, module: 'Administration' },
    { icon: ShieldCheck, title: 'Roles & Permissions', description: 'Define and modify role-based access control policies.', checked: true, module: 'System' },
    { icon: Heart, title: 'Patient Records', description: 'Access and manage patient demographic and medical information.', checked: false, module: 'Clinical' },
    { icon: CreditCard, title: 'Billing & Finance', description: 'Process invoices, manage insurance claims, and financial reports.', checked: false, module: 'Financial' },
    { icon: Pill, title: 'Pharmacy & Inventory', description: 'Manage drug inventory, dispense medication, track stock levels.', checked: false, module: 'Clinical' },
    { icon: FileText, title: 'Medical Reports', description: 'Generate, view, and print clinical and diagnostic reports.', checked: false, module: 'Clinical' },
    { icon: BarChart3, title: 'Analytics & Dashboard', description: 'Access KPI dashboards, charts, and performance analytics.', checked: true, module: 'Operational' },
    { icon: Map, title: 'Appointment Scheduling', description: 'Manage patient appointments, doctor schedules, and calendar.', checked: true, module: 'Operational' },
    { icon: MousePointerClick, title: 'Integration APIs', description: 'Configure third-party integrations (RIS, HRIS, Lab systems).', checked: true, module: 'System' },
    { icon: ShieldOff, title: 'Audit Logs', description: 'View system audit trail, user activity, and security events.', checked: true, module: 'System' },
    { icon: Store, title: 'Procurement', description: 'Create purchase orders, manage vendors, and track deliveries.', checked: false, module: 'Operational' },
  ];

  const renderItem = (item: IPermissionsToggleItem, index: number) => (
    <div key={index} className="rounded-xl border p-4 flex items-center justify-between gap-2.5">
      <div className="flex items-center gap-3.5">
        <HexagonBadge stroke="stroke-input" fill="fill-muted/30" size="size-[45px]"
          badge={<item.icon className="text-lg text-muted-foreground" />} />
        <div className="flex flex-col gap-1">
          <span className="flex items-center gap-1.5 leading-none font-medium text-sm text-mono">
            {item.title}
            <span className="text-xs font-normal text-muted-foreground px-1.5 py-0.5 rounded bg-muted/50">{item.module}</span>
          </span>
          <span className="text-sm text-secondary-foreground">{item.description}</span>
        </div>
      </div>
      <Switch id={`perm-${index}`} size="sm" defaultChecked={item.checked} />
    </div>
  );

  return (
    <>
      <Card>
        <CardHeader className="flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            Role Permissions for{' '}
            <Select value={selectedRole} onValueChange={setSelectedRole}>
              <SelectTrigger className="w-48 h-8"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="super_admin">Super Admin</SelectItem>
                <SelectItem value="hospital_admin">Hospital Admin</SelectItem>
                <SelectItem value="doctor">Doctor</SelectItem>
                <SelectItem value="nurse">Nurse</SelectItem>
                <SelectItem value="pharmacist">Pharmacist</SelectItem>
                <SelectItem value="lab_tech">Lab Technician</SelectItem>
                <SelectItem value="receptionist">Receptionist</SelectItem>
                <SelectItem value="finance">Finance</SelectItem>
                <SelectItem value="hr_manager">HR Manager</SelectItem>
                <SelectItem value="viewer">Viewer</SelectItem>
              </SelectContent>
            </Select>
          </CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 lg:grid-cols-2 gap-5 py-5 lg:py-7.5">
          {items.map((item, index) => renderItem(item, index))}
        </CardContent>
        <CardFooter className="justify-between py-3.5">
          <Button variant="outline" onClick={() => setAddOpen(true)}>New Permission</Button>
          <Button>Save Changes</Button>
        </CardFooter>
      </Card>
      <AddPermissionDialog open={addOpen} onOpenChange={setAddOpen} />
    </>
  );
};

export { PermissionsToggle, type IPermissionsToggleItem, type IPermissionsToggleItems };
