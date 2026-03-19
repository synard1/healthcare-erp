# Dokumentasi Akun Demo Healthcare ERP

Dokumentasi ini berisi informasi mengenai akun demo yang tersedia di Healthcare ERP untuk keperluan testing dan pengembangan.

## Daftar Akun Demo

### 1. Superadmin

Akun **Superadmin** memiliki akses penuh ke seluruh sistem, termasuk pengelolaan semua rumah sakit, pengguna, dan konfigurasi sistem.

| Field | Value |
|-------|-------|
| **Email** | `superadmin@rsharapankita.id` |
| **Password** | `admin123` |
| **Role** | superadmin |
| **Akses** | Semua modul dan fitur |

**Fitur Utama Superadmin:**
- Kelola semua rumah sakit (RS) / Tenant
- Kelola pengguna sistem secara global
- Kelola role dan permissions (termasuk modul sistem)
- Kelola lisensi dan aktivasi produk
- Akses dashboard agregat semua RS
- Konfigurasi sistem tingkat platform
- Audit logs seluruh sistem

---

### 2. Hospital Admin (RS Admin)

Akun **Hospital Admin** memiliki akses penuh untuk mengelola satu rumah sakit tertentu.

#### Akun Demo RS
Saat ini akun demo RS utama menggunakan akun berikut yang memiliki akses tinggi (superadmin level pada lingkup tenant):

| Field | Value |
|-------|-------|
| **Email** | `demo@kt.com` |
| **Password** | `demo123` |
| **Role** | superadmin (Tenant Level) |
| **Akses** | Siloam Hospitals Tanjung Karang (RSP-STK) |

#### Akun Admin RS (Standard)
Akun ini memiliki role `hospital_admin` murni:

| Field | Value |
|-------|-------|
| **Email** | `admin@rsharapankita.id` |
| **Password** | `password123` |
| **Role** | hospital_admin |
| **Akses** | Siloam Hospitals Tanjung Karang (RSP-STK) |

**Fitur Utama Hospital Admin:**
- Kelola departemen, ruangan, dan tarif (Billing Settings)
- Kelola staf, jadwal shift, dan payroll (HR)
- Kelola pasien dan Rekam Medis Elektronik (Patients/EMR)
- Kelola billing, invoice, dan klaim asuransi
- Kelola inventory, stok, dan purchasing
- Aktivitas logging rumah sakit (Audit Logs)

---

## Membuat Akun Demo Baru

### Membuat Akun Hospital Admin Baru

Gunakan script yang tersedia di folder `frontend/scripts/`:

```bash
cd frontend
npm run create-hospital-admin -- "admin@rsharapankita.id" "password123" "Ahmad Admin" "RS Harapan Kita" RSHK
```

**Parameter:**
1. `email` - Email admin
2. `password` - Password admin
3. `full_name` - Nama lengkap admin
4. `hospital_name` - Nama rumah sakit
5. `hospital_code` - Kode unik rumah sakit (misal: RSHK)

### Membuat Akun Demo Biasa

```bash
cd frontend
npm run create-demo-user
```

Script ini akan membuat user dengan:
- Email: `demo@kt.com`
- Password: `demo123`

---

## Struktur Role dan Permissions

### Role yang Tersedia

| Role | Deskripsi |
| :--- | :--- |
| `superadmin` | Akses penuh ke seluruh sistem dan semua RS |
| `hospital_admin` | Admin satu RS tertentu |
| `doctor` | Akses klinis - pasien, rekam medis, resep |
| `nurse` | Perawat - input observasi, proses obat |
| `pharmacist` | Apoteker - manajemen obat dan stok |
| `lab_technician` | Teknisi lab - input hasil tes |
| `radiologist` | Radiologi - analisis imaging / RIS PACS |
| `receptionist` | Resepsionis - registrasi dan jadwal |
| `finance` | Kasir dan billing - invoice, pembayaran, klaim |
| `hr_manager` | HR - manajemen karyawan, attendance, shifts |
| `viewer` | Akses read-only |

### Hak Akses Superadmin

Superadmin memiliki permission lengkap termasuk:
- `dashboard:*` - Semua akses dashboard
- `users:*` - Kelola semua user secara global
- `roles:*` - Kelola role sistem
- `permissions:*` - Kelola permissions (modul/fungsi)
- `hospitals:*` - Kelola RS / Tenant Management
- `patients:*` - Kelola pasien global
- `billing:*` - Semua fitur billing & asuransi
- `inventory:*` - Semua fitur inventory & purchasing
- `hr:*` - Semua fitur HR & Payroll
- `settings:*` - Konfigurasi sistem (global)
- `audit:*` - Semua audit logs sistem

### Hak Akses Hospital Admin

Hospital admin memiliki permission:
- `dashboard:view:read`, `dashboard:view:export`
- `users:*` - Kelola user di RS sendiri
- `roles:*` - Buat/edit role kustom tenant
- `hospitals:hospitals:read`, `hospitals:hospitals:update`
- `hospitals:departments:*` - Kelola departemen (Read/Create/Update/Delete)
- `hospitals:rooms:*` - Kelola ruangan (Read/Create/Update/Delete)
- `patients:patients:*` - Kelola pasien (Read/Create/Update/Delete)
- `patients:medical_records:*` - Kelola Rekam Medis
- `patients:prescriptions:*` - Kelola Resep
- `billing:invoices:*`, `billing:payments:*`, `billing:claims:*`
- `billing:reports:*` - Semua laporan billing (Revenue, Outstanding, Insurance)
- `billing:settings:tariffs:*` - Kelola tarif RS
- `hr:employees:*`, `hr:attendance:*`, `hr:shifts:*`, `hr:payroll:*`
- `inventory:items:*`, `inventory:stock:*`, `inventory:suppliers:*`, `inventory:purchasing:*`
- `settings:general:*` - Pengaturan umum RS (Tenant)
- `audit:logs:read` - Logs aktivitas RS

---

## Cara Login

1. Buka halaman login: `http://localhost:5173/auth/signin`
2. Masukkan email dan password
3. Klik "Sign In"
4. Setelah login berhasil, akan diarahkan ke dashboard sesuai role

---

## Catatan Keamanan

> **PENTING:** Akun demo di atas hanya untuk keperluan development/testing. 
> 
> Untuk production:
> - Ganti semua password default
> - Gunakan password yang kuat
> - Aktifkan 2FA jika tersedia
> - Batasi akses IP jika memungkinkan

---

## Troubleshooting

### Akun Tidak Bisa Login

1. Pastikan email sudah di-confirm di Supabase Auth
2. Cek apakah role sudah di-assign ke user di database
3. Cek apakah hospital_id sudah di-assign (untuk hospital_admin)

### Tidak Ada Akses ke Menu Tertentu

1. Cek role dan permissions user
2. Pastikan user memiliki hospital_id yang valid (untuk hospital_admin)
3. Cek log di `/admin/activity-logs` untuk melihat aktivitas

### Lupa Password

Gunakan fitur "Forgot Password" di halaman login untuk reset password.
