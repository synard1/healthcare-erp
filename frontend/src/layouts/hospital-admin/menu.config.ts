import {
  Activity,
  AlertCircle,
  ClipboardList,
  FileText,
  LayoutDashboard,
  Package,
  Pill,
  Receipt,
  Settings,
  Stethoscope,
  TestTube,
  TrainFront,
  User,
  Users,
  Wallet,
  Store,
  Box,
} from 'lucide-react';
import { type MenuConfig } from '@/config/types';

export const HOSPITAL_ADMIN_MENU: MenuConfig = [
  {
    title: 'Dashboard',
    icon: LayoutDashboard,
    children: [
      { title: 'Beranda', path: '/hospital-admin' },
      { title: 'Statistik', path: '/hospital-admin/statistics' },
    ],
  },
  { heading: 'Manajemen Klinis' },
  {
    title: 'Pasien',
    icon: User,
    featureKey: 'patients',
    children: [
      { title: 'Data Pasien', path: '/hospital-admin/patients' },
      { title: 'Registrasi', path: '/hospital-admin/patients/register' },
      { title: 'Rekam Medis', path: '/hospital-admin/patients/medical-records' },
    ],
  },
  {
    title: 'Pelayanan',
    icon: Stethoscope,
    featureKey: 'patients',
    children: [
      { title: 'Rawat Jalan', path: '/hospital-admin/outpatient' },
      { title: 'Rawat Inap', path: '/hospital-admin/inpatient' },
      { title: 'IGD', path: '/hospital-admin/emergency' },
      { title: 'Poliklinik', path: '/hospital-admin/poliklinik' },
    ],
  },
  {
    title: 'Apotek',
    icon: Pill,
    featureKey: 'pharmacy',
    children: [
      { title: 'Obat', path: '/hospital-admin/pharmacy/medications' },
      { title: 'Resep', path: '/hospital-admin/pharmacy/prescriptions' },
      { title: 'Stok Obat', path: '/hospital-admin/pharmacy/stock' },
    ],
  },
  {
    title: 'Laboratorium',
    icon: TestTube,
    featureKey: 'lab',
    children: [
      { title: 'Pemeriksaan', path: '/hospital-admin/lab/tests' },
      { title: 'Hasil Lab', path: '/hospital-admin/lab/results' },
    ],
  },
  {
    title: 'Radiologi',
    icon: Activity,
    featureKey: 'radiology',
    children: [
      { title: 'Pemeriksaan', path: '/hospital-admin/radiology/tests' },
      { title: 'Hasil Radiologi', path: '/hospital-admin/radiology/results' },
    ],
  },
  { heading: 'SDM & Operasional' },
  {
    title: 'Kepegawaian',
    icon: Users,
    featureKey: 'hr',
    children: [
      { title: 'Data Pegawai', path: '/hospital-admin/staff' },
      { title: 'Jadwal Shift', path: '/hospital-admin/staff/shifts' },
      { title: 'Kehadiran', path: '/hospital-admin/staff/attendance' },
    ],
  },
  {
    title: 'Ambulans',
    icon: TrainFront,
    featureKey: 'patients',
    children: [
      { title: 'Armada', path: '/hospital-admin/ambulance/fleet' },
      { title: 'Jadwal Jemput', path: '/hospital-admin/ambulance/schedule' },
    ],
  },
  {
    title: 'IGD & Emergensi',
    icon: AlertCircle,
    featureKey: 'patients',
    children: [
      { title: 'Status IGD', path: '/hospital-admin/emergency/status' },
      { title: 'Antrian', path: '/hospital-admin/emergency/queue' },
    ],
  },
  { heading: 'Keuangan' },
  {
    title: 'Keuangan',
    icon: Wallet,
    featureKey: 'finance',
    children: [
      { title: 'Dashboard', path: '/hospital-admin/finance' },
      { title: 'Pendapatan', path: '/hospital-admin/finance/revenue' },
      { title: 'Pengeluaran', path: '/hospital-admin/finance/expenses' },
      { title: 'Piutang', path: '/hospital-admin/finance/receivables' },
      { title: 'Hutang', path: '/hospital-admin/finance/payables' },
    ],
  },
  {
    title: 'Kasir',
    icon: Receipt,
    featureKey: 'billing',
    children: [
      { title: 'Pembayaran', path: '/hospital-admin/cashier/payments' },
      { title: 'Refund', path: '/hospital-admin/cashier/refunds' },
    ],
  },
  {
    title: 'Asuransi',
    icon: ClipboardList,
    featureKey: 'billing',
    children: [
      { title: 'Pasien Asuransi', path: '/hospital-admin/insurance/patients' },
      { title: 'Klaim', path: '/hospital-admin/insurance/claims' },
    ],
  },
  { heading: 'Admin & Pengaturan' },
  {
    title: 'Langganan Produk',
    icon: Package,
    children: [
      { title: 'Berlangganan', path: '/hospital-admin/subscriptions/plans' },
      { title: 'Tagihan / Invoice', path: '/hospital-admin/subscriptions/billing' },
    ]
  },
  { heading: 'Manajemen Data' },
  {
    title: 'Inventory',
    icon: Box,
    featureKey: 'inventory',
    children: [
      { title: 'Items', path: '/hospital-admin/inventory/items' },
      { title: 'Low Stock Alerts', path: '/hospital-admin/inventory/low-stock' },
    ],
  },
  {
    title: 'Vendor',
    icon: Store,
    featureKey: 'vendors',
    children: [
      { title: 'Daftar Vendor', path: '/hospital-admin/vendors' },
    ],
  },
  { heading: 'Admin & Pengaturan' },
  {
    title: 'Pengaturan',
    icon: Settings,
    children: [
      { title: 'Profil RS', path: '/hospital-admin/settings/hospital' },
      { title: 'Departemen', path: '/hospital-admin/settings/departments' },
      { title: 'Ruang', path: '/hospital-admin/settings/rooms' },
      { title: 'Tarif', path: '/hospital-admin/settings/tariffs' },
      { title: 'Users', path: '/hospital-admin/settings/users' },
    ],
  },
  {
    title: 'Laporan',
    icon: FileText,
    featureKey: 'reports',
    children: [
      { title: 'Laporan Harian', path: '/hospital-admin/reports/daily' },
      { title: 'Laporan Bulanan', path: '/hospital-admin/reports/monthly' },
      { title: 'Laporan Keuangan', path: '/hospital-admin/reports/finance' },
      { title: 'Laporan Klinis', path: '/hospital-admin/reports/clinical' },
    ],
  },
];
