#!/usr/bin/env python3
"""
Seed script for core_db with initial reference data.
Run: python scripts/seed_core_db.py
"""

import asyncio
import os
import sys
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
import json
from datetime import datetime, timedelta

# Load .env
env_path = Path(__file__).parent.parent / '.env'
if not env_path.exists():
    print(f"ERROR: .env file not found at {env_path}")
    sys.exit(1)

env_vars = {}
with open(env_path) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#'):
            key, value = line.split('=', 1)
            env_vars[key.strip()] = value.strip()

# Use CORE_DATABASE_URL if available, otherwise fall back to DATABASE_URL
DATABASE_URL = env_vars.get('CORE_DATABASE_URL') or env_vars.get('DATABASE_URL')
if not DATABASE_URL:
    print("ERROR: CORE_DATABASE_URL or DATABASE_URL not found in .env")
    sys.exit(1)

print(f"Connecting to core database...")
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
)

async def seed_roles(conn):
    """Seed system roles"""
    print("\n[1] Seeding roles...")
    roles = [
        {
            'code': 'SUPER_ADMIN',
            'name': 'Super Administrator',
            'description': 'Platform super administrator with full access',
            'is_system_role': True,
            'is_active': True
        },
        {
            'code': 'TENANT_ADMIN',
            'name': 'Tenant Administrator',
            'description': 'Hospital/clinic administrator',
            'is_system_role': True,
            'is_active': True
        },
        {
            'code': 'DOCTOR',
            'name': 'Doctor',
            'description': 'Medical doctor/physician',
            'is_system_role': False,
            'is_active': True
        },
        {
            'code': 'NURSE',
            'name': 'Nurse',
            'description': 'Registered nurse',
            'is_system_role': False,
            'is_active': True
        },
        {
            'code': 'RADIOLOGIST',
            'name': 'Radiologist',
            'description': 'Radiology specialist',
            'is_system_role': False,
            'is_active': True
        },
        {
            'code': 'LAB_TECHNICIAN',
            'name': 'Laboratory Technician',
            'description': 'Lab technologist',
            'is_system_role': False,
            'is_active': True
        },
        {
            'code': 'PHARMACIST',
            'name': 'Pharmacist',
            'description': 'Pharmacy staff',
            'is_system_role': False,
            'is_active': True
        },
        {
            'code': 'INVENTORY_MANAGER',
            'name': 'Inventory Manager',
            'description': 'Inventory and procurement staff',
            'is_system_role': False,
            'is_active': True
        },
        {
            'code': 'RECEPTIONIST',
            'name': 'Receptionist',
            'description': 'Front desk staff',
            'is_system_role': False,
            'is_active': True
        },
        {
            'code': 'PATIENT',
            'name': 'Patient',
            'description': 'Patient portal user (read-only access)',
            'is_system_role': False,
            'is_active': True
        }
    ]

    role_ids = {}
    for role in roles:
        result = await conn.execute(text("""
            INSERT INTO roles (code, name, description, is_system_role, is_active, created_at)
            VALUES (:code, :name, :description, :is_system_role, :is_active, NOW())
            ON CONFLICT (code) DO UPDATE SET
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                is_active = EXCLUDED.is_active
            RETURNING id
        """), role)
        row = result.fetchone()
        role_ids[role['code']] = str(row[0])
        print(f"  ✓ Role: {role['code']}")

    return role_ids

async def seed_permissions(conn):
    """Seed all permissions"""
    print("\n[2] Seeding permissions...")

    # Define permissions by module and resource
    permissions_data = [
        # Authentication
        ('auth', 'login', 'LOGIN', 'User login', 'Can login to system'),
        ('auth', 'logout', 'LOGOUT', 'User logout', 'Can logout from system'),
        ('auth', 'refresh', 'REFRESH_TOKEN', 'Refresh token', 'Can refresh JWT token'),

        # Tenants
        ('tenants', '*', 'TENANTS_*', 'Tenant management', 'Full access to tenant operations'),
        ('tenants', 'read', 'TENANTS_READ', 'View tenants', 'Can view tenant details'),
        ('tenants', 'create', 'TENANTS_CREATE', 'Create tenant', 'Can create new tenants'),
        ('tenants', 'update', 'TENANTS_UPDATE', 'Update tenant', 'Can update tenant info'),
        ('tenants', 'delete', 'TENANTS_DELETE', 'Delete tenant', 'Can delete tenants'),

        # Users
        ('users', '*', 'USERS_*', 'User management', 'Full access to user operations'),
        ('users', 'read', 'USERS_READ', 'View users', 'Can view user accounts'),
        ('users', 'create', 'USERS_CREATE', 'Create user', 'Can create user accounts'),
        ('users', 'update', 'USERS_UPDATE', 'Update user', 'Can update user accounts'),
        ('users', 'delete', 'USERS_DELETE', 'Delete user', 'Can delete user accounts'),

        # RBAC
        ('rbac', '*', 'RBAC_*', 'Role & permission management', 'Full RBAC access'),
        ('rbac', 'roles.read', 'ROLES_READ', 'View roles', 'Can view roles'),
        ('rbac', 'roles.create', 'ROLES_CREATE', 'Create role', 'Can create roles'),
        ('rbac', 'roles.update', 'ROLES_UPDATE', 'Update role', 'Can update roles'),
        ('rbac', 'roles.delete', 'ROLES_DELETE', 'Delete role', 'Can delete roles'),
        ('rbac', 'permissions.read', 'PERMISSIONS_READ', 'View permissions', 'Can view permissions'),

        # Patients
        ('patients', '*', 'PATIENTS_*', 'Patient management', 'Full patient access'),
        ('patients', 'read', 'PATIENTS_READ', 'View patients', 'Can view patient records'),
        ('patients', 'create', 'PATIENTS_CREATE', 'Create patient', 'Can register patients'),
        ('patients', 'update', 'PATIENTS_UPDATE', 'Update patient', 'Can edit patient info'),
        ('patients', 'delete', 'PATIENTS_DELETE', 'Delete patient', 'Can delete patients'),

        # Staff
        ('staff', '*', 'STAFF_*', 'Staff management', 'Full staff access'),
        ('staff', 'read', 'STAFF_READ', 'View staff', 'Can view staff records'),
        ('staff', 'create', 'STAFF_CREATE', 'Create staff', 'Can add staff'),
        ('staff', 'update', 'STAFF_UPDATE', 'Update staff', 'Can edit staff'),
        ('staff', 'delete', 'STAFF_DELETE', 'Delete staff', 'Can remove staff'),

        # Departments
        ('departments', '*', 'DEPARTMENTS_*', 'Department management', 'Full department access'),
        ('departments', 'read', 'DEPARTMENTS_READ', 'View departments', 'Can view departments'),
        ('departments', 'create', 'DEPARTMENTS_CREATE', 'Create department', 'Can create departments'),
        ('departments', 'update', 'DEPARTMENTS_UPDATE', 'Update department', 'Can edit departments'),
        ('departments', 'delete', 'DEPARTMENTS_DELETE', 'Delete department', 'Can delete departments'),

        # Rooms
        ('rooms', '*', 'ROOMS_*', 'Room management', 'Full room access'),
        ('rooms', 'read', 'ROOMS_READ', 'View rooms', 'Can view rooms'),
        ('rooms', 'create', 'ROOMS_CREATE', 'Create room', 'Can add rooms'),
        ('rooms', 'update', 'ROOMS_UPDATE', 'Update room', 'Can edit rooms'),
        ('rooms', 'delete', 'ROOMS_DELETE', 'Delete room', 'Can delete rooms'),

        # Licenses
        ('licenses', '*', 'LICENSES_*', 'License management', 'Full license access'),
        ('licenses', 'read', 'LICENSES_READ', 'View licenses', 'Can view product licenses'),
        ('licenses', 'create', 'LICENSES_CREATE', 'Create license', 'Can generate license keys'),
        ('licenses', 'update', 'LICENSES_UPDATE', 'Update license', 'Can modify licenses'),
        ('licenses', 'delete', 'LICENSES_DELETE', 'Delete license', 'Can revoke licenses'),

        # Products
        ('products', '*', 'PRODUCTS_*', 'Product catalog management', 'Full product catalog access'),
        ('products', 'read', 'PRODUCTS_READ', 'View products', 'Can view product catalog'),
        ('products', 'create', 'PRODUCTS_CREATE', 'Create product', 'Can add products'),
        ('products', 'update', 'PRODUCTS_UPDATE', 'Update product', 'Can edit products'),
        ('products', 'delete', 'PRODUCTS_DELETE', 'Delete product', 'Can remove products'),

        # Items
        ('items', '*', 'ITEMS_*', 'Item catalog management', 'Full item catalog access'),
        ('items', 'read', 'ITEMS_READ', 'View items', 'Can view item catalog'),
        ('items', 'create', 'ITEMS_CREATE', 'Create item', 'Can add items'),
        ('items', 'update', 'ITEMS_UPDATE', 'Update item', 'Can edit items'),
        ('items', 'delete', 'ITEMS_DELETE', 'Delete item', 'Can remove items'),

        # Integration
        ('integration', '*', 'INTEGRATION_*', 'Integration management', 'Full integration access'),
        ('integration', 'api_keys.read', 'API_KEYS_READ', 'View API keys', 'Can view API keys'),
        ('integration', 'api_keys.create', 'API_KEYS_CREATE', 'Create API key', 'Can generate API keys'),
        ('integration', 'api_keys.update', 'API_KEYS_UPDATE', 'Update API key', 'Can revoke API keys'),
        ('integration', 'webhooks.read', 'WEBHOOKS_READ', 'View webhooks', 'Can view webhook configs'),
        ('integration', 'webhooks.create', 'WEBHOOKS_CREATE', 'Create webhook', 'Can create webhooks'),
        ('integration', 'webhooks.update', 'WEBHOOKS_UPDATE', 'Update webhook', 'Can edit webhooks'),
        ('integration', 'webhooks.delete', 'WEBHOOKS_DELETE', 'Delete webhook', 'Can delete webhooks'),

        # Attendance & Shifts (read-only for most)
        ('attendance', 'read', 'ATTENDANCE_READ', 'View attendance', 'Can view attendance records'),
        ('attendance', 'create', 'ATTENDANCE_CREATE', 'Create attendance', 'Can create attendance records'),
        ('attendance', 'update', 'ATTENDANCE_UPDATE', 'Update attendance', 'Can edit attendance'),
        ('shifts', 'read', 'SHIFTS_READ', 'View shifts', 'Can view shift definitions'),
        ('shifts', 'create', 'SHIFTS_CREATE', 'Create shift', 'Can create shift schedules'),
        ('shifts', 'update', 'SHIFTS_UPDATE', 'Update shift', 'Can edit shifts'),
    ]

    permission_ids = {}
    for module, resource, code, name, description in permissions_data:
        result = await conn.execute(text("""
            INSERT INTO permissions (code, name, description, module, resource, action, is_active, created_at)
            VALUES (:code, :name, :description, :module, :resource, :action, true, NOW())
            ON CONFLICT (code) DO UPDATE SET
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                is_active = EXCLUDED.is_active
            RETURNING id
        """), {
            'code': code,
            'name': name,
            'description': description,
            'module': module,
            'resource': resource,
            'action': resource.split('.')[-1] if '.' in resource else '*'
        })
        row = result.fetchone()
        permission_ids[code] = str(row[0])
        print(f"  ✓ Permission: {code}")

    return permission_ids

async def seed_role_permissions(conn, role_ids, permission_ids):
    """Assign permissions to roles"""
    print("\n[3] Assigning permissions to roles...")

    # Define role-permission mappings (role_code -> list of permission codes)
    role_permissions = {
        'SUPER_ADMIN': [p for p in permission_ids.keys()],  # All permissions
        'TENANT_ADMIN': [
            'TENANTS_READ', 'TENANTS_UPDATE',
            'USERS_READ', 'USERS_CREATE', 'USERS_UPDATE', 'USERS_DELETE',
            'ROLES_READ', 'ROLES_CREATE', 'ROLES_UPDATE', 'ROLES_DELETE',
            'PERMISSIONS_READ',
            'PATIENTS_*', 'STAFF_*', 'DEPARTMENTS_*', 'ROOMS_*',
            'LICENSES_READ', 'LICENSES_CREATE',
            'PRODUCTS_READ', 'PRODUCTS_CREATE', 'PRODUCTS_UPDATE',
            'ITEMS_*', 'VENDORS_*',
            'API_KEYS_*', 'WEBHOOKS_*',
            'ATTENDANCE_*', 'SHIFTS_*',
        ],
        'DOCTOR': [
            'PATIENTS_READ', 'PATIENTS_CREATE', 'PATIENTS_UPDATE',
            'STAFF_READ',
            'DEPARTMENTS_READ', 'ROOMS_READ',
            'ATTENDANCE_READ',
        ],
        'NURSE': [
            'PATIENTS_READ', 'PATIENTS_UPDATE',
            'STAFF_READ',
            'DEPARTMENTS_READ', 'ROOMS_READ',
            'ATTENDANCE_READ',
        ],
        'RADIOLOGIST': [
            # Will have separate RIS permissions in product DB
            'PATIENTS_READ',
            'ATTENDANCE_READ',
        ],
        'LAB_TECHNICIAN': [
            # Will have separate Lab permissions in product DB
            'PATIENTS_READ',
            'ATTENDANCE_READ',
        ],
        'PHARMACIST': [
            'PATIENTS_READ',
            'ITEMS_READ',
            'ATTENDANCE_READ',
        ],
        'INVENTORY_MANAGER': [
            'PRODUCTS_READ',
            'ITEMS_*', 'VENDORS_*',
            'ATTENDANCE_READ',
        ],
        'RECEPTIONIST': [
            'PATIENTS_READ', 'PATIENTS_CREATE',
            'STAFF_READ',
            'DEPARTMENTS_READ', 'ROOMS_READ',
            'ATTENDANCE_READ',
        ],
        'PATIENT': [
            'PATIENTS_READ',  # Only own record (enforced in application)
        ]
    }

    for role_code, perm_codes in role_permissions.items():
        if role_code not in role_ids:
            print(f"  ⚠ Role {role_code} not found, skipping...")
            continue

        role_id = role_ids[role_code]
        count = 0

        for perm_code_pattern in perm_codes:
            # Handle wildcards
            if perm_code_pattern.endswith('_*'):
                perm_code_pattern = perm_code_pattern.replace('_*', '_')
                # Get all permissions matching pattern
                result = await conn.execute(text("""
                    SELECT id FROM permissions
                    WHERE code LIKE :pattern AND is_active = true
                """), {'pattern': f'{perm_code_pattern}%'})
            else:
                result = await conn.execute(text("""
                    SELECT id FROM permissions
                    WHERE code = :code AND is_active = true
                """), {'code': perm_code_pattern})

            for row in result:
                perm_id = str(row[0])
                await conn.execute(text("""
                    INSERT INTO role_permissions (role_id, permission_id, created_at)
                    VALUES (:role_id, :perm_id, NOW())
                    ON CONFLICT (role_id, permission_id) DO NOTHING
                """), {'role_id': role_id, 'perm_id': perm_id})
                count += 1

        print(f"  ✓ Role {role_code}: {count} permissions assigned")

async def seed_products(conn):
    """Seed product catalog"""
    print("\n[4] Seeding products...")

    products = [
        {
            'code': 'RIS',
            'name': 'Radiology Information System (RIS/PACS)',
            'description': 'Complete radiology workflow management with PACS integration',
            'version': '1.0.0',
            'is_active': True,
            'is_featured': True,
            'deployment_type': 'multi_tenant',
            'pricing_model': 'subscription',
            'base_price_monthly': 2000.00,
            'base_price_annual': 20000.00,
            'trial_period_days': 30,
            'requires_setup': True,
            'setup_instructions': 'Configure DICOM nodes, HL7 interfaces, worklist settings',
            'documentation_url': 'https://docs.example.com/ris'
        },
        {
            'code': 'INVENTORY',
            'name': 'Inventory Management System',
            'description': 'Complete inventory control, purchasing, and warehouse management',
            'version': '1.0.0',
            'is_active': True,
            'is_featured': True,
            'deployment_type': 'multi_tenant',
            'pricing_model': 'subscription',
            'base_price_monthly': 1500.00,
            'base_price_annual': 15000.00,
            'trial_period_days': 14,
            'requires_setup': True,
            'setup_instructions': 'Configure warehouses, vendors, item categories',
            'documentation_url': 'https://docs.example.com/inventory'
        },
        {
            'code': 'LAB',
            'name': 'Laboratory Information System (LIS)',
            'description': 'Full-featured LIS with HL7 interface, QC, TAT tracking',
            'version': '1.0.0',
            'is_active': False,  # Coming in Phase 2
            'is_featured': False,
            'deployment_type': 'multi_tenant',
            'pricing_model': 'subscription',
            'base_price_monthly': 2500.00,
            'base_price_annual': 25000.00,
            'trial_period_days': 30,
            'requires_setup': True,
            'setup_instructions': 'Configure analyzers, tests, normal ranges, QC materials',
            'documentation_url': 'https://docs.example.com/lis'
        },
        {
            'code': 'PHARMACY',
            'name': 'Pharmacy Management System',
            'description': 'Prescription management, dispensing, inventory control',
            'version': '1.0.0',
            'is_active': False,  # Future product
            'is_featured': False,
            'deployment_type': 'multi_tenant',
            'pricing_model': 'subscription',
            'base_price_monthly': 1800.00,
            'base_price_annual': 18000.00,
            'trial_period_days': 14,
            'requires_setup': True,
            'setup_instructions': 'Configure drug formulary, dosing rules, interactions',
            'documentation_url': 'https://docs.example.com/pharmacy'
        }
    ]

    product_ids = {}
    for product in products:
        result = await conn.execute(text("""
            INSERT INTO products (
                code, name, description, version, is_active, is_featured,
                deployment_type, pricing_model, base_price_monthly, base_price_annual,
                trial_period_days, requires_setup, setup_instructions, documentation_url,
                created_at
            ) VALUES (
                :code, :name, :description, :version, :is_active, :is_featured,
                :deployment_type, :pricing_model, :base_price_monthly, :base_price_annual,
                :trial_period_days, :requires_setup, :setup_instructions, :documentation_url,
                NOW()
            )
            ON CONFLICT (code) DO UPDATE SET
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                version = EXCLUDED.version,
                is_active = EXCLUDED.is_active,
                is_featured = EXCLUDED.is_featured,
                updated_at = NOW()
            RETURNING id
        """), product)
        row = result.fetchone()
        product_ids[product['code']] = str(row[0])
        print(f"  ✓ Product: {product['code']} - {product['name']}")

    return product_ids

async def seed_plans(conn, product_ids):
    """Seed subscription plans"""
    print("\n[5] Seeding subscription plans...")

    plans_data = [
        # RIS Plans
        ('RIS', 'FREE_TRIAL', 'Free Trial', '30-day free trial', 0, 0, 5, 50, 1000, '["basic_imaging", "worklist", "reporting"]'),
        ('RIS', 'BASIC', 'Basic', 'Essential RIS for small clinics', 500, 5000, 10, 200, 5000, '["basic_imaging", "worklist", "reporting", "dicom_viewer"]'),
        ('RIS', 'PROFESSIONAL', 'Professional', 'Full RIS with advanced features', 1500, 15000, 50, 1000, 50000, '["basic_imaging", "worklist", "reporting", "dicom_viewer", "ai_assist", "advanced_analytics"]'),
        ('RIS', 'ENTERPRISE', 'Enterprise', 'Complete solution with unlimited usage', 5000, 50000, None, None, None, '["all_features"]'),

        # Inventory Plans
        ('INVENTORY', 'FREE_TRIAL', 'Free Trial', '14-day free trial', 0, 0, 5, 10, 500, '["basic_inventory", "purchasing", "reporting"]'),
        ('INVENTORY', 'BASIC', 'Basic', 'Essential inventory for small practices', 300, 3000, 10, 50, 2000, '["basic_inventory", "purchasing", "reporting", "barcode_scanning"]'),
        ('INVENTORY', 'PROFESSIONAL', 'Professional', 'Complete inventory with warehouse management', 800, 8000, 50, 500, 20000, '["basic_inventory", "purchasing", "reporting", "barcode_scanning", "warehouse_management", "vendor_management"]'),
        ('INVENTORY', 'ENTERPRISE', 'Enterprise', 'Multi-location unlimited inventory', 2500, 25000, None, None, None, '["all_features"]'),

        # Lab Plans (future)
        ('LAB', 'FREE_TRIAL', 'Free Trial', '30-day free trial', 0, 0, 5, 20, 1000, '["basic_lab", "result_entry", "reporting"]'),
    ]

    for product_code, plan_code, name, description, price_monthly, price_annual, max_users, max_storage, max_transactions, features in plans_data:
        product_id = product_ids.get(product_code)
        if not product_id:
            print(f"  ⚠ Product {product_code} not found, skipping plan {plan_code}")
            continue

        result = await conn.execute(text("""
            INSERT INTO product_plans (
                product_id, code, name, description, price_monthly, price_annual,
                max_users, max_storage_gb, max_transactions_per_month, features,
                is_active, is_public, created_at
            ) VALUES (
                :product_id, :code, :name, :description, :price_monthly, :price_annual,
                :max_users, :max_storage_gb, :max_transactions, :features::jsonb,
                true, true, NOW()
            )
            ON CONFLICT (product_id, code) DO UPDATE SET
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                price_monthly = EXCLUDED.price_monthly,
                price_annual = EXCLUDED.price_annual,
                max_users = EXCLUDED.max_users,
                max_storage_gb = EXCLUDED.max_storage_gb,
                max_transactions_per_month = EXCLUDED.max_transactions,
                features = EXCLUDED.features,
                updated_at = NOW()
            RETURNING id
        """), {
            'product_id': product_id,
            'code': plan_code,
            'name': name,
            'description': description,
            'price_monthly': price_monthly,
            'price_annual': price_annual,
            'max_users': max_users,
            'max_storage_gb': max_storage,
            'max_transactions': max_transactions,
            'features': features
        })
        row = result.fetchone()
        print(f"  ✓ Plan: {product_code} - {plan_code}")

async def seed_modules(conn, product_ids):
    """Seed modules for each product"""
    print("\n[6] Seeding modules...")

    modules_data = {
        'RIS': [
            ('core', 'Core Imaging', 'Basic RIS functionality', 'core', True),
            ('worklist', 'Worklist Management', 'Modality worklist scheduling', 'workflow', False),
            ('dicom', 'DICOM Viewer', 'Web-based DICOM viewer', 'imaging', False),
            ('reporting', 'Reporting', 'Structured radiology reports', 'reporting', False),
            ('ai_assist', 'AI Assistance', 'AI-powered detection assistance', 'ai', False),
            ('advanced_analytics', 'Advanced Analytics', 'Advanced reporting and BI', 'analytics', False),
        ],
        'INVENTORY': [
            ('core', 'Core Inventory', 'Basic inventory management', 'core', True),
            ('purchasing', 'Purchasing', 'Purchase orders and requisitions', 'procurement', False),
            ('warehouse', 'Warehouse Management', 'Multi-warehouse support', 'logistics', False),
            ('barcode', 'Barcode Scanning', 'Barcode/QR code support', 'scanning', False),
            ('vendor_management', 'Vendor Management', 'Vendor performance tracking', 'procurement', False),
            ('reporting', 'Advanced Reporting', 'Inventory analytics and reports', 'analytics', False),
        ],
        'LAB': [
            ('core', 'Core Lab', 'Basic LIS functionality', 'core', True),
            ('hl7', 'HL7 Interface', 'HL7 v2 ORU/ADT interface', 'integration', False),
            ('qc', 'Quality Control', 'QC tracking and Levey-Jennings', 'quality', False),
            ('tat_tracking', 'TAT Analytics', 'Turnaround time tracking', 'analytics', False),
            ('specimen_tracking', 'Specimen Tracking', 'Barcode specimen workflow', 'workflow', False),
            ('critical_alerts', 'Critical Value Alerts', 'Automated critical result alerts', 'alerts', False),
        ]
    }

    module_ids = {}

    for product_code, modules in modules_data.items():
        product_id = product_ids.get(product_code)
        if not product_id:
            print(f"  ⚠ Product {product_code} not found, skipping modules")
            continue

        for code, name, description, category, is_core in modules:
            result = await conn.execute(text("""
                INSERT INTO modules (
                    product_id, code, name, description, category, is_core, is_active, created_at
                ) VALUES (
                    :product_id, :code, :name, :description, :category, :is_core, true, NOW()
                )
                ON CONFLICT (code) DO UPDATE SET
                    name = EXCLUDED.name,
                    description = EXCLUDED.description,
                    is_core = EXCLUDED.is_core,
                    updated_at = NOW()
                RETURNING id
            """), {
                'product_id': product_id,
                'code': f"{product_code.lower()}_{code}",
                'name': name,
                'description': description,
                'category': category,
                'is_core': is_core
            })
            row = result.fetchone()
            module_ids[f"{product_code}_{code}"] = str(row[0])
            print(f"  ✓ Module: {product_code} - {code}")

    return module_ids

async def seed_sub_modules(conn, module_ids):
    """Seed sub-modules (granular feature units)"""
    print("\n[7] Seeding sub-modules...")

    sub_modules_data = [
        # RIS Sub-modules
        ('ris_worklist', 'Worklist Scheduling', 'Schedule and assign imaging exams'),
        ('ris_order_entry', 'Order Entry', 'Create and manage radiology orders'),
        ('ris_dicom_reception', 'DICOM Reception', 'Receive and manage DICOM studies'),
        ('ris_dictation', 'Voice Dictation', 'Integrated voice dictation'),
        ('ris_transcription', 'AI Transcription', 'Automatic report transcription'),
        ('ris_report_sign', 'Report Sign-off', 'Structured report approval'),
        ('ris_quality_control', 'Quality Control', 'Image quality assurance'),
        ('ris_pacs_archiving', 'PACS Archiving', 'Long-term image storage'),

        # Inventory Sub-modules
        ('inv_stock_management', 'Stock Management', 'Track stock levels'),
        ('inv_purchase_orders', 'Purchase Orders', 'Create and manage POs'),
        ('inv_receiving', 'Goods Receiving', 'Receive items into inventory'),
        ('inv_picking', 'Order Picking', 'Fulfillment and picking'),
        ('inv_shipping', 'Shipping', 'Outbound logistics'),
        ('inv_inventory_adjustments', 'Adjustments', 'Stock corrections'),
        ('inv_expiry_tracking', 'Expiry Tracking', 'Track item expiration'),
        ('inv_serial_tracking', 'Serial Tracking', 'Track serialized items'),

        # Lab Sub-modules
        ('lab_order_entry', 'Lab Order Entry', 'Create lab test orders'),
        ('lab_specimen_receipt', 'Specimen Receipt', 'Check-in and barcode'),
        ('lab_result_entry', 'Result Entry', 'Manual and automated result entry'),
        ('lab_validation', 'Result Validation', 'Technologist and pathologist review'),
        ('lab_reporting', 'Lab Reporting', 'Generate lab reports'),
        ('lab_qc_data_entry', 'QC Data Entry', 'Enter QC run results'),
        ('lab_equipment_monitoring', 'Equipment Monitoring', 'Track analyzer status'),
        ('lab_critical_alerts', 'Critical Alerts', 'Automated critical value notifications'),
    ]

    sub_module_ids = {}

    for code, name, description in sub_modules_data:
        # Extract module prefix from code
        module_prefix = code.split('_')[0]
        module_key = f"{module_prefix}_{code.split('_', 1)[1]}" if '_' in code else f"{module_prefix}_{code}"

        module_id = module_ids.get(module_key)
        if not module_id:
            # Try similar patterns
            module_id = next((mid for mkey, mid in module_ids.items()
                            if mkey.endswith(code.split('_', 1)[1])), None)

        if not module_id:
            print(f"  ⚠ Module for sub-module {code} not found, skipping...")
            continue

        result = await conn.execute(text("""
            INSERT INTO sub_modules (module_id, code, name, description, is_active, created_at)
            VALUES (:module_id, :code, :name, :description, true, NOW())
            ON CONFLICT (module_id, code) DO UPDATE SET
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                updated_at = NOW()
            RETURNING id
        """), {
            'module_id': module_id,
            'code': code,
            'name': name,
            'description': description
        })
        row = result.fetchone()
        sub_module_ids[code] = str(row[0])
        print(f"  ✓ Sub-module: {code}")

    return sub_module_ids

async def seed_features(conn, product_ids, module_ids, sub_module_ids):
    """Seed feature flags"""
    print("\n[8] Seeding feature flags...")

    features_data = [
        # RIS Features
        ('ris_worklist_v2', 'Enhanced Worklist', 'Improved worklist with smart scheduling', 'RIS', 'ris_worklist', None, True),
        ('ris_ai_detection', 'AI Detection Assistant', 'AI-powered pathology detection', 'RIS', 'ris_dicom_reception', 'ris_ai_assist', False),
        ('ris_dark_mode', 'Dark Mode', 'Dark theme for viewing images', 'RIS', None, None, False),

        # Inventory Features
        ('inv_barcode_scanning', 'Barcode Scanning', 'Mobile barcode scanning support', 'INVENTORY', 'inv_stock_management', 'inv_barcode_scanning', True),
        ('inv_smart_reorder', 'Smart Reorder', 'AI-based reorder point optimization', 'INVENTORY', 'inv_stock_management', None, False),
        ('inv_expiry_alerts', 'Expiry Alerts', 'Automatic alerts for near-expiry items', 'INVENTORY', 'inventory', 'inv_expiry_tracking', True),

        # Lab Features
        ('lab_auto_validation', 'Auto Validation', 'Auto-validate results within reference range', 'LAB', 'lab_result_entry', None, False),
        ('lab_direct_connect', 'Direct Connect', 'Direct HL7 connection to analyzers', 'LAB', 'hl7', None, True),
        ('lab_mobile_reporting', 'Mobile Results', 'Mobile app for result review', 'LAB', 'lab_reporting', None, False),
    ]

    for code, name, description, product_code, module_code, sub_module_code, is_active in features_data:
        product_id = product_ids.get(product_code)
        if not product_id:
            print(f"  ⚠ Product {product_code} not found for feature {code}, skipping...")
            continue

        module_id = None
        if module_code:
            module_key = f"{product_code.lower()}_{module_code}"
            module_id = module_ids.get(module_key)
            if not module_id:
                module_id = next((mid for mkey, mid in module_ids.items() if mkey.endswith(module_code)), None)

        sub_module_id = None
        if sub_module_code:
            sub_module_id = sub_module_ids.get(sub_module_code)

        result = await conn.execute(text("""
            INSERT INTO features (
                code, name, description, product_id, module_id, sub_module_id, is_active, created_at
            ) VALUES (
                :code, :name, :description, :product_id, :module_id, :sub_module_id, :is_active, NOW()
            )
            ON CONFLICT (code) DO UPDATE SET
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                is_active = EXCLUDED.is_active,
                updated_at = NOW()
            RETURNING id
        """), {
            'code': code,
            'name': name,
            'description': description,
            'product_id': product_id,
            'module_id': module_id,
            'sub_module_id': sub_module_id,
            'is_active': is_active
        })
        row = result.fetchone()
        print(f"  ✓ Feature: {code}")

async def seed_test_tenant(conn):
    """Seed a test tenant for development"""
    print("\n[9] Seeding test tenant...")

    # Create test tenant
    result = await conn.execute(text("""
        INSERT INTO tenants (
            id, name, code, email, phone, country, is_active, is_verified,
            subscription_plan, subscription_status, trial_ends_at, max_users, max_storage_gb,
            created_at
        ) VALUES (
            '11111111-1111-1111-1111-111111111111',
            'Test Hospital',
            'TEST_HOSPITAL',
            'admin@testhospital.com',
            '+62-21-1234567',
            'Indonesia',
            true, true,
            'free_trial',
            'trial',
            (NOW() + INTERVAL '30 days'),
            10, 50,
            NOW()
        )
        ON CONFLICT (code) DO UPDATE SET
            name = EXCLUDED.name,
            updated_at = NOW()
        RETURNING id
    """))
    tenant_id = str(result.fetchone()[0])
    print(f"  ✓ Test tenant created: TEST_HOSPITAL (id: {tenant_id})")

    # Create default superadmin user for this tenant
    result = await conn.execute(text("""
        INSERT INTO users (
            id, email, email_verified, password_hash, full_name, is_active, is_superadmin, created_at
        ) VALUES (
            '22222222-2222-2222-2222-222222222222',
            'superadmin@testhospital.com',
            true,
            -- Placeholder hash - in real app, use bcrypt/argon2
            '$2b$12$placeholderhashfordevelopmentonly123456789',
            'System Superadmin',
            true,
            true,
            NOW()
        )
        ON CONFLICT (email) DO UPDATE SET
            full_name = EXCLUDED.full_name,
            is_active = EXCLUDED.is_active,
            updated_at = NOW()
        RETURNING id
    """))
    user_id = str(result.fetchone()[0])
    print(f"  ✓ Superadmin user: superadmin@testhospital.com (id: {user_id})")

    # Assign superadmin role to user in test tenant
    result = await conn.execute(text("""
        SELECT id FROM roles WHERE code = 'SUPER_ADMIN'
    """))
    role_id = str(result.fetchone()[0])

    await conn.execute(text("""
        INSERT INTO user_roles (user_id, tenant_id, role_id, is_active, created_at)
        VALUES (:user_id, :tenant_id, :role_id, true, NOW())
        ON CONFLICT (user_id, tenant_id, role_id) DO NOTHING
    """), {
        'user_id': user_id,
        'tenant_id': tenant_id,
        'role_id': role_id
    })
    print(f"  ✓ Assigned SUPER_ADMIN role to user")

    return tenant_id

async def main():
    print("=" * 60)
    print("Core Database Seed Script")
    print("=" * 60)

    try:
        async with engine.begin() as conn:
            # Execute all seeding functions
            role_ids = await seed_roles(conn)
            permission_ids = await seed_permissions(conn)
            await seed_role_permissions(conn, role_ids, permission_ids)
            product_ids = await seed_products(conn)
            await seed_plans(conn, product_ids)
            module_ids = await seed_modules(conn, product_ids)
            sub_module_ids = await seed_sub_modules(conn, module_ids)
            await seed_features(conn, product_ids, module_ids, sub_module_ids)
            tenant_id = await seed_test_tenant(conn)

            print("\n" + "=" * 60)
            print("✅ Seed completed successfully!")
            print("=" * 60)
            print("\nTest credentials:")
            print("  Email: superadmin@testhospital.com")
            print("  Password: [set in actual implementation]")
            print(f"  Tenant ID: {tenant_id}")
            print("\nNext steps:")
            print("  1. Set password for superadmin user")
            print("  2. Create additional tenants")
            print("  3. Create users and assign roles")
            print("=" * 60)

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        await engine.dispose()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠ Seed interrupted by user")
        sys.exit(0)
