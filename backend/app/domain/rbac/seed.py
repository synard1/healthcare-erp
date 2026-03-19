import uuid
from typing import List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.domain.rbac.models import Role, Permission, Module, SubModule, Feature, Product


DEFAULT_ROLE_TEMPLATES = [
    {
        "name": "superadmin",
        "description": "Full system access across all hospitals and modules",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "Shield",
            "color": "red",
            "subTitle": "System role",
            "teamSize": "2 people"
        },
        "permission_names": [
            # All permissions
            "dashboard:view:read", "dashboard:view:create", "dashboard:view:update", "dashboard:view:delete", "dashboard:view:export",
            "dashboard:export:read", "dashboard:export:create", "dashboard:export:update", "dashboard:export:delete", "dashboard:export:export",
            "users:users:read", "users:users:create", "users:users:update", "users:users:delete", "users:users:export",
            "users:profile:read", "users:profile:create", "users:profile:update", "users:profile:delete", "users:profile:export",
            "roles:roles:read", "roles:roles:create", "roles:roles:update", "roles:roles:delete", "roles:roles:export",
            "permissions:permissions:read", "permissions:permissions:create", "permissions:permissions:update", "permissions:permissions:delete", "permissions:permissions:export",
            "hospitals:hospitals:read", "hospitals:hospitals:create", "hospitals:hospitals:update", "hospitals:hospitals:delete", "hospitals:hospitals:export",
            "hospitals:departments:read", "hospitals:departments:create", "hospitals:departments:update", "hospitals:departments:delete", "hospitals:departments:export",
            "hospitals:rooms:read", "hospitals:rooms:create", "hospitals:rooms:update", "hospitals:rooms:delete", "hospitals:rooms:export",
            "patients:patients:read", "patients:patients:create", "patients:patients:update", "patients:patients:delete", "patients:patients:export",
            "patients:medical_records:read", "patients:medical_records:create", "patients:medical_records:update", "patients:medical_records:delete", "patients:medical_records:export",
            "patients:prescriptions:read", "patients:prescriptions:create", "patients:prescriptions:update", "patients:prescriptions:delete", "patients:prescriptions:export", "patients:prescriptions:approve",
            "radiology:imaging:read", "radiology:imaging:create", "radiology:imaging:update", "radiology:imaging:delete", "radiology:imaging:export", "radiology:imaging:upload",
            "radiology:reports:read", "radiology:reports:create", "radiology:reports:update", "radiology:reports:delete", "radiology:reports:export",
            "pharmacy:medications:read", "pharmacy:medications:create", "pharmacy:medications:update", "pharmacy:medications:delete", "pharmacy:medications:export",
            "pharmacy:stock:read", "pharmacy:stock:create", "pharmacy:stock:update", "pharmacy:stock:delete", "pharmacy:stock:export",
            "pharmacy:prescriptions:read", "pharmacy:prescriptions:create", "pharmacy:prescriptions:update", "pharmacy:prescriptions:delete", "pharmacy:prescriptions:export", "pharmacy:prescriptions:process", "pharmacy:prescriptions:dispense",
            "lab:tests:read", "lab:tests:create", "lab:tests:update", "lab:tests:delete", "lab:tests:export",
            "lab:results:read", "lab:results:create", "lab:results:update", "lab:results:delete", "lab:results:export",
            "billing:invoices:read", "billing:invoices:create", "billing:invoices:update", "billing:invoices:delete", "billing:invoices:export", "billing:invoices:print", "billing:invoices:send",
            "billing:payments:read", "billing:payments:create", "billing:payments:update", "billing:payments:delete", "billing:payments:export", "billing:payments:refund", "billing:payments:cancel",
            "billing:claims:read", "billing:claims:create", "billing:claims:update", "billing:claims:delete", "billing:claims:export", "billing:claims:approve", "billing:claims:reject", "billing:claims:process",
            "billing:reports:revenue:read", "billing:reports:revenue:create", "billing:reports:revenue:update", "billing:reports:revenue:delete", "billing:reports:revenue:export",
            "billing:reports:outstanding:read", "billing:reports:outstanding:create", "billing:reports:outstanding:update", "billing:reports:outstanding:delete", "billing:reports:outstanding:export",
            "billing:reports:insurance:read", "billing:reports:insurance:create", "billing:reports:insurance:update", "billing:reports:insurance:delete", "billing:reports:insurance:export",
            "billing:settings:tariffs:read", "billing:settings:tariffs:create", "billing:settings:tariffs:update", "billing:settings:tariffs:delete", "billing:settings:tariffs:export",
            "billing:settings:payment_methods:read", "billing:settings:payment_methods:create", "billing:settings:payment_methods:update", "billing:settings:payment_methods:delete", "billing:settings:payment_methods:export",
            "billing:settings:discounts:read", "billing:settings:discounts:create", "billing:settings:discounts:update", "billing:settings:discounts:delete", "billing:settings:discounts:export",
            # Orders
            "orders:read", "orders:create", "orders:approve", "orders:cancel",
            "appointments:appointments:read", "appointments:appointments:create", "appointments:appointments:update", "appointments:appointments:delete", "appointments:appointments:export",
            "appointments:schedule:read", "appointments:schedule:create", "appointments:schedule:update", "appointments:schedule:delete", "appointments:schedule:export",
            "finance:transactions:read", "finance:transactions:create", "finance:transactions:update", "finance:transactions:delete", "finance:transactions:export",
            "finance:reports:read", "finance:reports:create", "finance:reports:update", "finance:reports:delete", "finance:reports:export",
            "hr:employees:read", "hr:employees:create", "hr:employees:update", "hr:employees:delete", "hr:employees:export",
            "hr:attendance:read", "hr:attendance:create", "hr:attendance:update", "hr:attendance:delete", "hr:attendance:export",
            "hr:shifts:read", "hr:shifts:create", "hr:shifts:update", "hr:shifts:delete", "hr:shifts:export",
            "hr:payroll:read", "hr:payroll:create", "hr:payroll:update", "hr:payroll:delete", "hr:payroll:export",
            "inventory:items:read", "inventory:items:create", "inventory:items:update", "inventory:items:delete", "inventory:items:export",
            "inventory:stock:read", "inventory:stock:create", "inventory:stock:update", "inventory:stock:delete", "inventory:stock:export",
            "inventory:suppliers:read", "inventory:suppliers:create", "inventory:suppliers:update", "inventory:suppliers:delete", "inventory:suppliers:export",
            "inventory:purchasing:read", "inventory:purchasing:create", "inventory:purchasing:update", "inventory:purchasing:delete", "inventory:purchasing:export", "inventory:purchasing:approve",
            "reports:reports:read", "reports:reports:create", "reports:reports:update", "reports:reports:delete", "reports:reports:export",
            "reports:templates:read", "reports:templates:create", "reports:templates:update", "reports:templates:delete", "reports:templates:export",
            "settings:general:read", "settings:general:create", "settings:general:update", "settings:general:delete", "settings:general:export",
            "settings:system:read", "settings:system:create", "settings:system:update", "settings:system:delete", "settings:system:export",
            "settings:notifications:read", "settings:notifications:create", "settings:notifications:update", "settings:notifications:delete", "settings:notifications:export",
            "audit:logs:read", "audit:logs:create", "audit:logs:update", "audit:logs:delete", "audit:logs:export"
        ]
    },
    {
        "name": "hospital_admin",
        "description": "Manages hospital operations, staff, departments, and settings",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "Settings",
            "color": "blue",
            "subTitle": "System role",
            "teamSize": "4 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read", "dashboard:view:export",
            # Users - full access
            "users:users:read", "users:users:create", "users:users:update", "users:users:delete", "users:users:export",
            "users:profile:read", "users:profile:update",
            # Roles - can manage custom roles
            "roles:roles:read", "roles:roles:create", "roles:roles:update",
            # Permissions - read only
            "permissions:permissions:read",
            # Hospital - full access
            "hospitals:hospitals:read", "hospitals:hospitals:update",
            "hospitals:departments:read", "hospitals:departments:create", "hospitals:departments:update", "hospitals:departments:delete",
            "hospitals:rooms:read", "hospitals:rooms:create", "hospitals:rooms:update", "hospitals:rooms:delete",
            # Patients - read only
            "patients:patients:read", "patients:medical_records:read", "patients:prescriptions:read",
            # Appointments - full
            "appointments:appointments:read", "appointments:appointments:create", "appointments:appointments:update", "appointments:appointments:delete", "appointments:appointments:export",
            "appointments:schedule:read", "appointments:schedule:create", "appointments:schedule:update", "appointments:schedule:delete",
            # Billing - read & reports
            "billing:invoices:read", "billing:invoices:export",
            "billing:payments:read", "billing:payments:export",
            "billing:claims:read", "billing:claims:export",
            "billing:reports:revenue:read", "billing:reports:revenue:export",
            "billing:reports:outstanding:read", "billing:reports:outstanding:export",
            "billing:reports:insurance:read", "billing:reports:insurance:export",
            # Orders - full access for hospital admin
            "orders:read", "orders:create", "orders:approve", "orders:cancel",
            # Finance - reports
            "finance:transactions:read", "finance:transactions:export",
            "finance:reports:read", "finance:reports:export",
            # HR
            "hr:employees:read", "hr:employees:create", "hr:employees:update", "hr:employees:export",
            "hr:attendance:read", "hr:attendance:create", "hr:attendance:update", "hr:attendance:export",
            "hr:shifts:read", "hr:shifts:create", "hr:shifts:update", "hr:shifts:delete", "hr:shifts:export",
            "hr:payroll:read", "hr:payroll:export",
            # Inventory
            "inventory:items:read", "inventory:items:export",
            "inventory:stock:read", "inventory:stock:export",
            "inventory:suppliers:read", "inventory:suppliers:export",
            "inventory:purchasing:read", "inventory:purchasing:export",
            # Orders
            "orders:read", "orders:create", "orders:cancel",
            # Settings
            "settings:general:read", "settings:general:update",
            "settings:notifications:read", "settings:notifications:update",
            # Audit logs
            "audit:logs:read", "audit:logs:export"
        ]
    },
    {
        "name": "doctor",
        "description": "Clinical access to patient records, prescriptions, and EMR",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "Stethoscope",
            "color": "emerald",
            "subTitle": "Clinical role",
            "teamSize": "28 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read",
            # Patients - full
            "patients:patients:read", "patients:patients:create", "patients:patients:update",
            "patients:medical_records:read", "patients:medical_records:create", "patients:medical_records:update",
            "patients:prescriptions:read", "patients:prescriptions:create", "patients:prescriptions:update", "patients:prescriptions:approve",
            # Radiology
            "radiology:imaging:read", "radiology:imaging:create", "radiology:imaging:update",
            "radiology:reports:read", "radiology:reports:create",
            # Lab
            "lab:tests:read", "lab:tests:create",
            "lab:results:read",
            # Pharmacy - read prescriptions
            "pharmacy:prescriptions:read",
            # Appointments
            "appointments:appointments:read", "appointments:appointments:create", "appointments:appointments:update",
            "appointments:schedule:read", "appointments:schedule:create", "appointments:schedule:update",
            # Billing - read only
            "billing:invoices:read",
            "billing:payments:read",
        ]
    },
    {
        "name": "nurse",
        "description": "Nursing services, patient observation, and medication administration",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "HeartPulse",
            "color": "violet",
            "subTitle": "Clinical role",
            "teamSize": "45 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read",
            # Patients - limited
            "patients:patients:read",
            "patients:medical_records:read", "patients:medical_records:create",
            "patients:prescriptions:read", "patients:prescriptions:update",
            # Pharmacy
            "pharmacy:prescriptions:read", "pharmacy:prescriptions:process",
            # Lab - can view
            "lab:tests:read",
            "lab:results:read",
            # Appointments
            "appointments:appointments:read", "appointments:appointments:create", "appointments:appointments:update",
            "appointments:schedule:read",
        ]
    },
    {
        "name": "pharmacist",
        "description": "Pharmacy inventory management and prescription fulfillment",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "Pill",
            "color": "amber",
            "subTitle": "Clinical role",
            "teamSize": "8 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read",
            # Pharmacy - full
            "pharmacy:medications:read", "pharmacy:medications:create", "pharmacy:medications:update", "pharmacy:medications:export",
            "pharmacy:stock:read", "pharmacy:stock:create", "pharmacy:stock:update", "pharmacy:stock:export",
            "pharmacy:prescriptions:read", "pharmacy:prescriptions:update", "pharmacy:prescriptions:process", "pharmacy:prescriptions:dispense",
            # Patients - prescriptions only
            "patients:prescriptions:read",
            # Lab - results
            "lab:results:read",
        ]
    },
    {
        "name": "lab_technician",
        "description": "Laboratory orders, test results, and equipment management",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "FlaskConical",
            "color": "cyan",
            "subTitle": "Clinical role",
            "teamSize": "12 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read",
            # Lab - full
            "lab:tests:read", "lab:tests:create", "lab:tests:update", "lab:tests:export",
            "lab:results:read", "lab:results:create", "lab:results:update", "lab:results:export",
            # Patients
            "patients:patients:read",
            "patients:medical_records:read",
        ]
    },
    {
        "name": "radiologist",
        "description": "Medical image analysis and reporting for RIS/PACS",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "Activity",
            "color": "indigo",
            "subTitle": "Clinical role",
            "teamSize": "6 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read",
            # Radiology - full
            "radiology:imaging:read", "radiology:imaging:create", "radiology:imaging:update", "radiology:imaging:delete", "radiology:imaging:export", "radiology:imaging:upload",
            "radiology:reports:read", "radiology:reports:create", "radiology:reports:update", "radiology:reports:export",
            # Patients
            "patients:patients:read",
            "patients:medical_records:read",
        ]
    },
    {
        "name": "cashier",
        "description": "Billing, payments, and financial transactions",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "Wallet",
            "color": "orange",
            "subTitle": "Operational role",
            "teamSize": "6 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read",
            # Billing - full
            "billing:invoices:read", "billing:invoices:create", "billing:invoices:update", "billing:invoices:export",
            "billing:payments:read", "billing:payments:create", "billing:payments:update", "billing:payments:export", "billing:payments:refund", "billing:payments:cancel",
            # Patients
            "patients:patients:read",
            # Appointments
            "appointments:appointments:read", "appointments:appointments:update",
        ]
    },
    {
        "name": "receptionist",
        "description": "Patient registration, scheduling, and front desk operations",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "ClipboardCheck",
            "color": "pink",
            "subTitle": "Operational role",
            "teamSize": "10 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read",
            # Patients - registration only
            "patients:patients:read", "patients:patients:create", "patients:patients:update",
            # Appointments - full
            "appointments:appointments:read", "appointments:appointments:create", "appointments:appointments:update", "appointments:appointments:delete", "appointments:appointments:export",
            "appointments:schedule:read", "appointments:schedule:create", "appointments:schedule:update", "appointments:schedule:delete",
            # Billing - limited
            "billing:invoices:read", "billing:payments:read", "billing:payments:create",
        ]
    },
    {
        "name": "hr_manager",
        "description": "Staff management, payroll, and shift scheduling",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "Users",
            "color": "green",
            "subTitle": "Operational role",
            "teamSize": "3 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read",
            # Users
            "users:users:read", "users:profile:read",
            # HR - full
            "hr:employees:read", "hr:employees:create", "hr:employees:update", "hr:employees:delete", "hr:employees:export",
            "hr:attendance:read", "hr:attendance:create", "hr:attendance:update", "hr:attendance:export",
            "hr:shifts:read", "hr:shifts:create", "hr:shifts:update", "hr:shifts:delete", "hr:shifts:export",
            "hr:payroll:read", "hr:payroll:create", "hr:payroll:update", "hr:payroll:export",
        ]
    },
    {
        "name": "accountant",
        "description": "Financial management, reports, and transactions",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "Calculator",
            "color": "teal",
            "subTitle": "Finance role",
            "teamSize": "4 people"
        },
        "permission_names": [
            # Dashboard
            "dashboard:view:read", "dashboard:view:export",
            # Billing - full reports
            "billing:invoices:read", "billing:invoices:export",
            "billing:payments:read", "billing:payments:export",
            "billing:claims:read", "billing:claims:export", "billing:claims:approve", "billing:claims:reject", "billing:claims:process",
            "billing:reports:revenue:read", "billing:reports:revenue:export",
            "billing:reports:outstanding:read", "billing:reports:outstanding:export",
            "billing:reports:insurance:read", "billing:reports:insurance:export",
            # Finance - full
            "finance:transactions:read", "finance:transactions:create", "finance:transactions:update", "finance:transactions:export",
            "finance:reports:read", "finance:reports:create", "finance:reports:export",
            # Settings
            "settings:general:read",
        ]
    },
    {
        "name": "viewer",
        "description": "Read-only access to dashboards and hospital stats",
        "is_system": True,
        "hospital_id": None,
        "metadata_json": {
            "icon": "Fingerprint",
            "color": "muted",
            "subTitle": "Restricted role",
            "teamSize": "15 people"
        },
        "permission_names": [
            # Dashboard - read only
            "dashboard:view:read",
        ]
    }
]


async def seed_default_roles(db: AsyncSession) -> Dict[str, int]:
    """
    Seed default system roles with their permissions.
    Returns a dict with role names and their permission counts.
    """
    results = {"roles_created": 0, "roles_updated": 0, "permissions_mapped": 0}
    
    # First, ensure all permissions exist in the database
    all_permission_names = set()
    for template in DEFAULT_ROLE_TEMPLATES:
        all_permission_names.update(template["permission_names"])
    
    # Check existing permissions
    result = await db.execute(select(Permission))
    existing_perms = {p.name: p for p in result.scalars().all()}
    
    # Create any missing permissions (in case they were added to the system)
    for perm_name in all_permission_names:
        if perm_name not in existing_perms:
            # Parse permission name to get module/category/group
            # Format: module:group:action e.g., "billing:invoices:read"
            parts = perm_name.split(":")
            if len(parts) >= 3:
                module = parts[0].title()
                permission_group = parts[1]
                category_name = "System" if module in ["Settings", "Audit", "Dashboard"] else "Operational"
                
                new_perm = Permission(
                    id=uuid.uuid5(uuid.NAMESPACE_DNS, perm_name),
                    name=perm_name,
                    module_name=module,
                    category_name=category_name,
                    permission_group_name=permission_group
                )
                db.add(new_perm)
                existing_perms[perm_name] = new_perm
    
    await db.commit()
    
    # Now create/update roles
    for template in DEFAULT_ROLE_TEMPLATES:
        # Check if role exists
        result = await db.execute(
            select(Role).filter(Role.name == template["name"])
        )
        existing_role = result.scalar_one_or_none()
        
        # Get permissions for this role
        role_perms = []
        for perm_name in template["permission_names"]:
            if perm_name in existing_perms:
                role_perms.append(existing_perms[perm_name])
                results["permissions_mapped"] += 1
        
        if existing_role:
            # Update existing role
            existing_role.description = template["description"]
            existing_role.metadata_json = template["metadata_json"]
            existing_role.permissions = role_perms
            results["roles_updated"] += 1
        else:
            # Create new role
            new_role = Role(
                id=uuid.uuid5(uuid.NAMESPACE_DNS, template["name"]),
                name=template["name"],
                description=template["description"],
                is_system=template["is_system"],
                hospital_id=template["hospital_id"],
                metadata_json=template["metadata_json"],
                permissions=role_perms
            )
            db.add(new_role)
            results["roles_created"] += 1
    
    await db.commit()
    return results


async def get_role_permissions_map(db: AsyncSession) -> Dict[str, List[str]]:
    """
    Get a mapping of role names to their permission names.
    Useful for debugging or displaying role permissions.
    """
    from sqlalchemy.orm import selectinload
    
    result = await db.execute(
        select(Role).options(selectinload(Role.permissions))
    )
    roles = result.scalars().all()
    
    return {
        role.name: [p.name for p in role.permissions]
        for role in roles
    }


async def sync_permission_foreign_keys(db: AsyncSession) -> Dict[str, int]:
    """
    Synchronize permission FK columns (module_id, permission_group_id) 
    with legacy string columns (module_name, permission_group_name).
    
    This ensures backward compatibility and proper data linkage.
    Returns a dict with counts of updated permissions.
    """
    results = {"permissions_updated": 0, "modules_linked": 0, "groups_linked": 0}
    
    # Get all modules and create a lookup by name
    module_result = await db.execute(select(Module))
    modules = list(module_result.scalars().all())
    module_by_name = {m.name: m for m in modules}
    
    # Get all permission groups and create a lookup by module_id + name
    group_result = await db.execute(select(SubModule))
    groups = list(group_result.scalars().all())
    group_by_key = {(str(g.module_id), g.name): g for g in groups}
    
    # Get all permissions
    perm_result = await db.execute(select(Permission))
    permissions = list(perm_result.scalars().all())
    
    for perm in permissions:
        updated = False
        
        # Resolve module_id from module_name if not set
        if not perm.module_id and perm.module_name:
            module_key = perm.module_name.lower().replace(' ', '_')
            if module_key in module_by_name:
                perm.module_id = module_by_name[module_key].id
                updated = True
                results["modules_linked"] += 1
        
        # Resolve permission_group_id from permission_group_name if not set
        if not perm.permission_group_id and perm.permission_group_name and perm.module_id:
            group_key = (str(perm.module_id), perm.permission_group_name.lower().replace(' ', '_'))
            if group_key in group_by_key:
                perm.permission_group_id = group_by_key[group_key].id
                updated = True
                results["groups_linked"] += 1
        
        if updated:
            results["permissions_updated"] += 1
    
    await db.commit()
    return results
