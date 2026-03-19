# Dokumentasi Komprehensif: Arsitektur Fitur & Menu Dinamis (Hospital ERP Base)

Dokumen ini menjelaskan secara spesifik cara kerja pengelolaan fitur hingga proses *rendering* menu secara dinamis di *frontend*, berdasarkan rancangan arsitektur _Role-Based Access Control_ (RBAC) pada Hospital SaaS ERP ini.

---

## 1. Konsep Hierarki Data (Backend & Database)

Penyusunan fitur di dalam database mengikuti struktur hierarkis untuk mendukung Multi-Tenancy SaaS. Struktur utamanya adalah:

1. **`products` (Produk/Suite)**
   Puncak hierarki (contoh: "Hospital Core", "Elite Health Suite", "Clinical Suite"). Rumah sakit akan berlangganan *product* ini.
2. **`modules` (Modul Utama)**
   Grup fitur tingkat atas (contoh: "User Management", "Radiology (RIS/PACS)", "Appointments"). Modul ini terikat ke produk melalui tabel relasi `product_modules`. Fitur khusus juga dapat didaftarkan sebagai `is_addon` tambahan.
3. **`sub_modules` (Sub-Modul / Permission Group)**
   Pengelompokan fitur di dalam modul (contoh: di Modul "User Management", terdapat Sub-modul "Users" dan "Profile"). Sub-modul ini secara historis dan konseptual memiliki fungsi ganda sebagai `permission_groups`.
4. **`features` (Level Fitur Terendah)**
   Fitur individual (contoh: "AI Diagnosis Assistant", "Export Reports"). Memiliki path masing-masing serta *flag* `is_premium` untuk membedakan level layanan.
5. **`permissions` (Hak Akses)**
   Granularitas aksi per fitur atau per sub-modul (contoh: `users:read`, `users:create`).

---

## 2. Cara Input Data (Level Fitur & Sub-Modul)

Proses _input_ atau registrasi fitur baru ke dalam ekosistem dilakukan lewat _endpoint_ terpusat (hanya dapat diakses oleh Role "superadmin"). 

### Langkah-Langkah Input:

#### A. Mendaftarkan Produk (Jika Belum Ada)
- **Endpoint**: `POST /rbac/products`  
- Input: `name`, `sku`, `price_monthly`, `price_yearly`, dll.
  
#### B. Mendaftarkan Modul Utama
- **Endpoint**: `POST /rbac/modules`
- Input: `name`, `label`, `description`, `icon` (nama icon Lucide), `path` (url router).

#### C. Menautkan Modul ke Produk
- **Endpoint**: `POST /rbac/products/{product_id}/modules/{module_id}`
- Relasi disimpan pada tabel `product_modules`.

#### D. Mendaftarkan Sub-Modul (sebagai Grup Permisi/Menu Anak)
- **Endpoint**: `POST /rbac/sub-modules` (sebelumnya: `/rbac/permission-groups`)
- Input: `module_id`, `name`, `label`, `icon`, `path`.

#### E. Mendaftarkan Fitur Detail
- **Endpoint**: `POST /rbac/features`
- Input: `sub_module_id`, `name`, `label`, `path`, `icon`, `is_premium`.
- Proses input ini menentukan *path endpoint* terdalam untuk fitur atau *page url* terkecil.

#### F. Mendaftarkan Node *Permissions* (C.R.U.D dsb)
- **Endpoint**: `POST /rbac/permissions`
- Node ini ditautkan ke tabel `features` via `feature_id` atau `permissions.module_id` / `permission_group_id`.

**Catatan Superadmin:** Superadmin (berbasis konfigurasi proyek) memegang otorisasi penuh ini. Semua *payload* masuk melalui validasi Pydantic Schema V2 di FastAPI.

---

## 3. Sistem Multi-Tenant: Hospital Subscriptions

Bagaimana sebuah Rumah Sakit (Tenant) bisa mendapatkan fitur?

1. Rumah sakit mendaftar atau didaftarkan pada tabel `hospitals`.
2. Dibuat sebuah `hospital_subscriptions` yang mengkaitkan `hospital_id` dan `product_id`.
3. Validasi waktu lisensi `valid_from` hingga `valid_until` dan `status = 'active'`.
4. (*Opsional*) Jika klinik/RS butuh modul tambahan mandiri di luar produk dasar, dapat ditambahkan pada tabel `hospital_addons` menggunakan fungsi `POST /rbac/addons`.

---

## 4. Mekanisme Generate & Fetching "Menu Dinamis"

Menu navigasi lateral yang muncul di *frontend* bagi setiap *user* tidak di-_hardcode_, melainkan digenerate sesuai profil langganan produk RS miliknya.

### Flow Backend (The Menu Service Builder)
File: `backend/app/domain/rbac/menu_service.py` (`MenuService.get_hospital_menu`)

1. Pada saat *frontend* memanggil _endpoint_ `GET /rbac/menu`, sistem membaca `hospital_id` *user* dari *token payload*.
2. Memuat kueri **Product -> Modules -> Sub-Modules -> Features** khusus untuk `Product` yang memiliki status `HospitalSubscription = "active"`.
3. Menyeleksi rekaman berdasarkan `is_active == True`. 
4. Menyusun iterasi data (diurutkan berdasarkan `sort_order` dari tiap tabel) dan mengonversi menjadi struktur _Nested Directory_ `JSON`.
5. Di level *Sub-Module* dan *Features*, `path` serta `icon` di-_extract_ untuk membentuk node properti `children`.

### Flow Frontend & React Hooks (The Dynamic Renderer)
File: `frontend/src/hooks/use-dynamic-menu.ts` (`useDynamicMenu`)

1. Menggunakan _React Custom Hook_ untuk *fetch* dari `/rbac/menu`.
2. **Icon Mapper:** Properti `icon` berbentuk teks (`snake_case` atau `kebab-case`) dari *backend* akan diubah menjadi format komponen `LucideIcons` via `mapIcon`.
3. **Data Adaptation:** Mapping _response JSON Array_ dari struktur asli ke `MenuConfig` (`{id, title, icon, path, children}`).
4. **Caching Mechanism:** Struktur adaptasi disimpan pada _Local Storage_ dengan *Key* `dynamic_menu_cache`. Terdapat masa hangus (_TTL_ 24 Jam) menggunakan pola *stale-while-revalidate* sehingga pengguna tidak selalu *freeze* di awal _loading screen_ tiap *refresh*.

---

## 5. Ringkasan Keseluruhan Lifecycle

1. **Penetapan Bisnis / Business Analyst:** Tentukan sebuah fungsionalitas masuk sebagai *Produk*, *Modul*, *Sub-Modul*, atau *Fitur*.
2. **Input:** Superadmin/Developer mengeksekusi *API* (atau *Seeder Database*) `POST` untuk fitur bersangkutan. Input mencantumkan icon *Lucide* dan *path routing* secara konkrit.
3. **Assignation:** Klien rumah sakit disubskripsikan ke paket Produk tersebut.
4. **Propagation:** RS tersebut mendapatkan kumpulan menu spesifik begitu Staff _Login_ (`auth_token` di-decode).
5. **Render UI:** `useDynamicMenu()` mengambil _hierarchy tree_ -> Menerjemahkan *string* menjadi Komponen Icon _Lucide_ -> Sidebar akan menginisasi tombol Navigasi _Router_ secara dinamis.

Diciptakan dan dianalisis menggunakan keahlian `@business-analyst`, `@backend-architect`, dan `@code-review`.
