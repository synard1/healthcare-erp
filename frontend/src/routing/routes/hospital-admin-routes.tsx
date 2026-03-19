import { lazy, Suspense } from 'react';
import { Route, Routes } from 'react-router';
import { ScreenLoader } from '@/components/common/screen-loader';

// Core hospital-admin pages
const HospitalAdminDashboardPage = lazy(() =>
  import('@/pages/hospital-admin/dashboard/hospital-admin-dashboard-page').then(m => ({
    default: m.HospitalAdminDashboardPage,
  }))
);
const HospitalsPage = lazy(() =>
  import('@/pages/hospital-admin/hospitals/hospitals-page').then(m => ({
    default: m.HospitalsPage,
  }))
);

// Patients
const PatientsPage = lazy(() =>
  import('@/pages/hospital-admin/patients').then(m => ({
    default: m.PatientsPage,
  }))
);
const PatientsRegisterPage = lazy(() =>
  import('@/pages/hospital-admin/patients/register').then(m => ({
    default: m.PatientsRegisterPage,
  }))
);
const MedicalRecordsPage = lazy(() =>
  import('@/pages/hospital-admin/patients/medical-records/page').then(m => ({
    default: m.MedicalRecordsPage,
  }))
);

// Clinical
const OutpatientPage = lazy(() =>
  import('@/pages/hospital-admin/outpatient/page').then(m => ({
    default: m.OutpatientPage,
  }))
);
const InpatientPage = lazy(() =>
  import('@/pages/hospital-admin/inpatient/page').then(m => ({
    default: m.InpatientPage,
  }))
);
const EmergencyPage = lazy(() =>
  import('@/pages/hospital-admin/emergency/page').then(m => ({
    default: m.EmergencyPage,
  }))
);
const EmergencyStatusPage = lazy(() =>
  import('@/pages/hospital-admin/emergency/status-page').then(m => ({
    default: m.EmergencyStatusPage,
  }))
);
const EmergencyQueuePage = lazy(() =>
  import('@/pages/hospital-admin/emergency/queue-page').then(m => ({
    default: m.EmergencyQueuePage,
  }))
);
const PoliklinikPage = lazy(() =>
  import('@/pages/hospital-admin/poliklinik/page').then(m => ({
    default: m.PoliklinikPage,
  }))
);

// Pharmacy
const PharmacyMedicationsPage = lazy(() =>
  import('@/pages/hospital-admin/pharmacy/medications-page').then(m => ({
    default: m.PharmacyMedicationsPage,
  }))
);
const PharmacyPrescriptionsPage = lazy(() =>
  import('@/pages/hospital-admin/pharmacy/prescriptions-page').then(m => ({
    default: m.PharmacyPrescriptionsPage,
  }))
);
const PharmacyStockPage = lazy(() =>
  import('@/pages/hospital-admin/pharmacy/stock-page').then(m => ({
    default: m.PharmacyStockPage,
  }))
);

// Laboratory
const LabTestsPage = lazy(() =>
  import('@/pages/hospital-admin/lab/tests-page').then(m => ({
    default: m.LabTestsPage,
  }))
);
const LabResultsPage = lazy(() =>
  import('@/pages/hospital-admin/lab/results-page').then(m => ({
    default: m.LabResultsPage,
  }))
);

// Radiology
const RadiologyTestsPage = lazy(() =>
  import('@/pages/hospital-admin/radiology/tests-page').then(m => ({
    default: m.RadiologyTestsPage,
  }))
);
const RadiologyResultsPage = lazy(() =>
  import('@/pages/hospital-admin/radiology/results-page').then(m => ({
    default: m.RadiologyResultsPage,
  }))
);

// Staff
const StaffPage = lazy(() =>
  import('@/pages/hospital-admin/staff').then(m => ({
    default: m.StaffPage,
  }))
);
const StaffShiftsPage = lazy(() =>
  import('@/pages/hospital-admin/staff/shifts-page').then(m => ({
    default: m.StaffShiftsPage,
  }))
);
const StaffAttendancePage = lazy(() =>
  import('@/pages/hospital-admin/staff/attendance-page').then(m => ({
    default: m.StaffAttendancePage,
  }))
);

// Ambulance
const AmbulanceFleetPage = lazy(() =>
  import('@/pages/hospital-admin/ambulance/fleet-page').then(m => ({
    default: m.AmbulanceFleetPage,
  }))
);
const AmbulanceSchedulePage = lazy(() =>
  import('@/pages/hospital-admin/ambulance/schedule-page').then(m => ({
    default: m.AmbulanceSchedulePage,
  }))
);

// Finance
const FinanceRevenuePage = lazy(() =>
  import('@/pages/hospital-admin/finance/revenue-page').then(m => ({
    default: m.FinanceRevenuePage,
  }))
);
const FinanceExpensesPage = lazy(() =>
  import('@/pages/hospital-admin/finance/expenses-page').then(m => ({
    default: m.FinanceExpensesPage,
  }))
);
const FinanceReceivablesPage = lazy(() =>
  import('@/pages/hospital-admin/finance/receivables-page').then(m => ({
    default: m.FinanceReceivablesPage,
  }))
);
const FinancePayablesPage = lazy(() =>
  import('@/pages/hospital-admin/finance/payables-page').then(m => ({
    default: m.FinancePayablesPage,
  }))
);

// Cashier
const CashierPaymentsPage = lazy(() =>
  import('@/pages/hospital-admin/cashier/payments-page').then(m => ({
    default: m.CashierPaymentsPage,
  }))
);
const CashierRefundsPage = lazy(() =>
  import('@/pages/hospital-admin/cashier/refunds-page').then(m => ({
    default: m.CashierRefundsPage,
  }))
);

// Insurance
const InsurancePatientsPage = lazy(() =>
  import('@/pages/hospital-admin/insurance/patients-page').then(m => ({
    default: m.InsurancePatientsPage,
  }))
);
const InsuranceClaimsPage = lazy(() =>
  import('@/pages/hospital-admin/insurance/claims-page').then(m => ({
    default: m.InsuranceClaimsPage,
  }))
);

// Subscriptions
const SubscriptionsPlansPage = lazy(() =>
  import('@/pages/hospital-admin/subscriptions/plans-page').then(m => ({
    default: m.SubscriptionsPlansPage,
  }))
);
const SubscriptionsBillingPage = lazy(() =>
  import('@/pages/hospital-admin/subscriptions/billing-page').then(m => ({
    default: m.SubscriptionsBillingPage,
  }))
);

// Settings
const SettingsHospitalPage = lazy(() =>
  import('@/pages/hospital-admin/settings/hospital-settings-page').then(m => ({
    default: m.SettingsHospitalPage,
  }))
);
const SettingsDepartmentsPage = lazy(() =>
  import('@/pages/hospital-admin/settings/departments-page').then(m => ({
    default: m.SettingsDepartmentsPage,
  }))
);
const SettingsRoomsPage = lazy(() =>
  import('@/pages/hospital-admin/settings/rooms-page').then(m => ({
    default: m.SettingsRoomsPage,
  }))
);
const SettingsTariffsPage = lazy(() =>
  import('@/pages/hospital-admin/settings/tariffs-page').then(m => ({
    default: m.SettingsTariffsPage,
  }))
);
const SettingsUsersPage = lazy(() =>
  import('@/pages/hospital-admin/settings/users-page').then(m => ({
    default: m.SettingsUsersPage,
  }))
);

// Vendors
const VendorsPage = lazy(() =>
  import('@/pages/hospital-admin/vendors').then(m => ({
    default: m.default,
  }))
);

// Inventory
const InventoryItemsPage = lazy(() =>
  import('@/pages/inventory/items').then(m => ({
    default: m.default,
  }))
);
const InventoryLowStockPage = lazy(() =>
  import('@/pages/inventory/low-stock').then(m => ({
    default: m.default,
  }))
);

// User Management (Hospital Admin)
const HospitalAdminUserManagementPage = lazy(() =>
  import('@/pages/hospital-admin/users/user-management-page').then(m => ({
    default: m.HospitalAdminUserManagementPage,
  }))
);

// Reports
const ReportsDailyPage = lazy(() =>
  import('@/pages/hospital-admin/reports/daily-page').then(m => ({
    default: m.ReportsDailyPage,
  }))
);
const ReportsMonthlyPage = lazy(() =>
  import('@/pages/hospital-admin/reports/monthly-page').then(m => ({
    default: m.ReportsMonthlyPage,
  }))
);
const ReportsFinancePage = lazy(() =>
  import('@/pages/hospital-admin/reports/finance-page').then(m => ({
    default: m.ReportsFinancePage,
  }))
);
const ReportsClinicalPage = lazy(() =>
  import('@/pages/hospital-admin/reports/clinical-page').then(m => ({
    default: m.ReportsClinicalPage,
  }))
);

function P({ children }: { children: React.ReactNode }) {
  return <Suspense fallback={<ScreenLoader />}>{children}</Suspense>;
}

export function HospitalAdminRoutes() {
  return (
    <Routes>
      <Route index element={<P><HospitalAdminDashboardPage /></P>} />
      <Route path="statistics" element={<P><HospitalAdminDashboardPage /></P>} />

      {/* Settings */}
      <Route path="settings" element={<P><SettingsHospitalPage /></P>} />
      <Route path="settings/hospital" element={<P><SettingsHospitalPage /></P>} />
      <Route path="settings/departments" element={<P><SettingsDepartmentsPage /></P>} />
      <Route path="settings/rooms" element={<P><SettingsRoomsPage /></P>} />
      <Route path="settings/tariffs" element={<P><SettingsTariffsPage /></P>} />
      <Route path="settings/users" element={<P><SettingsUsersPage /></P>} />

      {/* User Management */}
      <Route path="users" element={<P><HospitalAdminUserManagementPage /></P>} />

      {/* Vendors */}
      <Route path="vendors" element={<P><VendorsPage /></P>} />

      {/* Inventory */}
      <Route path="inventory" element={<P><InventoryItemsPage /></P>} />
      <Route path="inventory/items" element={<P><InventoryItemsPage /></P>} />
      <Route path="inventory/low-stock" element={<P><InventoryLowStockPage /></P>} />

      {/* Patients */}
      <Route path="patients" element={<P><PatientsPage /></P>} />
      <Route path="patients/register" element={<P><PatientsRegisterPage /></P>} />
      <Route path="patients/medical-records" element={<P><MedicalRecordsPage /></P>} />

      {/* Clinical */}
      <Route path="outpatient" element={<P><OutpatientPage /></P>} />
      <Route path="inpatient" element={<P><InpatientPage /></P>} />
      <Route path="emergency" element={<P><EmergencyPage /></P>} />
      <Route path="emergency/status" element={<P><EmergencyStatusPage /></P>} />
      <Route path="emergency/queue" element={<P><EmergencyQueuePage /></P>} />
      <Route path="poliklinik" element={<P><PoliklinikPage /></P>} />

      {/* Pharmacy */}
      <Route path="pharmacy/medications" element={<P><PharmacyMedicationsPage /></P>} />
      <Route path="pharmacy/prescriptions" element={<P><PharmacyPrescriptionsPage /></P>} />
      <Route path="pharmacy/stock" element={<P><PharmacyStockPage /></P>} />

      {/* Laboratory */}
      <Route path="lab/tests" element={<P><LabTestsPage /></P>} />
      <Route path="lab/results" element={<P><LabResultsPage /></P>} />

      {/* Radiology */}
      <Route path="radiology/tests" element={<P><RadiologyTestsPage /></P>} />
      <Route path="radiology/results" element={<P><RadiologyResultsPage /></P>} />

      {/* Staff */}
      <Route path="staff" element={<P><StaffPage /></P>} />
      <Route path="staff/shifts" element={<P><StaffShiftsPage /></P>} />
      <Route path="staff/attendance" element={<P><StaffAttendancePage /></P>} />

      {/* Ambulance */}
      <Route path="ambulance/fleet" element={<P><AmbulanceFleetPage /></P>} />
      <Route path="ambulance/schedule" element={<P><AmbulanceSchedulePage /></P>} />

      {/* Finance */}
      <Route path="finance" element={<P><FinanceRevenuePage /></P>} />
      <Route path="finance/revenue" element={<P><FinanceRevenuePage /></P>} />
      <Route path="finance/expenses" element={<P><FinanceExpensesPage /></P>} />
      <Route path="finance/receivables" element={<P><FinanceReceivablesPage /></P>} />
      <Route path="finance/payables" element={<P><FinancePayablesPage /></P>} />

      {/* Cashier */}
      <Route path="cashier/payments" element={<P><CashierPaymentsPage /></P>} />
      <Route path="cashier/refunds" element={<P><CashierRefundsPage /></P>} />

      {/* Insurance */}
      <Route path="insurance/patients" element={<P><InsurancePatientsPage /></P>} />
      <Route path="insurance/claims" element={<P><InsuranceClaimsPage /></P>} />

      {/* Subscriptions */}
      <Route path="subscriptions/plans" element={<P><SubscriptionsPlansPage /></P>} />
      <Route path="subscriptions/billing" element={<P><SubscriptionsBillingPage /></P>} />

      {/* Reports */}
      <Route path="reports/daily" element={<P><ReportsDailyPage /></P>} />
      <Route path="reports/monthly" element={<P><ReportsMonthlyPage /></P>} />
      <Route path="reports/finance" element={<P><ReportsFinancePage /></P>} />
      <Route path="reports/clinical" element={<P><ReportsClinicalPage /></P>} />

      {/* Hospital Management */}
      <Route path="hospitals" element={<P><HospitalsPage /></P>} />
    </Routes>
  );
}
