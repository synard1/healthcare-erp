import uuid
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.domain.rbac.models import Product, Module, SubModule, Feature, HospitalSubscription, Permission
from app.domain.tenants.models import Hospital
from app.core.database import async_session_maker

async def seed_elite_suite():
    async with async_session_maker() as db:
        # 1. Get the target Hospital (tenant)
        result = await db.execute(select(Hospital).filter(Hospital.name == "Brawijaya Hospital Antasari").limit(1))
        hospital = result.scalar_one_or_none()
        if not hospital:
            # Fallback to the first hospital
            result = await db.execute(select(Hospital).limit(1))
            hospital = result.scalar_one_or_none()
            
        if not hospital:
            print("No hospital found. Please seed hospitals first.")
            return
        
        hospital_id = hospital.id
        print(f"Seeding Elite Suite for hospital: {hospital.name} ({hospital_id})")

        # 2. Check if "Elite Health Suite" already exists
        result = await db.execute(select(Product).filter(Product.name == "Elite Health Suite").limit(1))
        elite_suite = result.scalar_one_or_none()
        
        if elite_suite:
            print(f"Product 'Elite Health Suite' already exists (ID: {elite_suite.id}). Updating...")
        else:
            elite_suite = Product(
                id=uuid.uuid4(),
                name="Elite Health Suite",
                sku="HOSP-ELITE-001",
                description="Comprehensive Hospital ERP Suite with all advanced modules and AI features.",
                icon="ShieldCheck",
                is_active=True,
                is_core=False,
                sort_order=10,
                price_monthly=15000000.00, # 15jt IDR
                price_yearly=150000000.00   # 150jt IDR
            )
            db.add(elite_suite)
            print("Created new Product: Elite Health Suite")
        
        await db.flush()

        # 3. Define Modules to be assigned to the Elite Suite
        # We will map existing modules to this product if they exist, or create them.
        module_data = [
            {
                "name": "dashboard",
                "label": "Executive Dashboard",
                "icon": "LayoutDashboard",
                "path": "/dashboard",
                "feature_key": "dashboard:view",
                "sub_modules": [
                    {"name": "realtime_stats", "label": "Real-time Statistics", "path": "/dashboard/realtime"},
                    {"name": "revenue_chart", "label": "Revenue Analytics", "path": "/dashboard/revenue"}
                ]
            },
            {
                "name": "patients",
                "label": "Patient Care (EMR)",
                "icon": "UserRound",
                "path": "/patients",
                "feature_key": "patients:patients",
                "sub_modules": [
                    {"name": "registration", "label": "Patient Registration", "path": "/patients/registration"},
                    {"name": "emr_records", "label": "Medical Records (EMR)", "path": "/patients/medical-records"},
                    {"name": "prescriptions", "label": "E-Prescriptions", "path": "/patients/prescriptions"}
                ]
            },
            {
                "name": "appointments",
                "label": "Appointments",
                "icon": "Calendar",
                "path": "/appointments",
                "feature_key": "appointments:appointments",
                "sub_modules": [
                    {"name": "scheduling", "label": "Doctor Scheduling", "path": "/appointments/schedule"},
                    {"name": "booking", "label": "Online Booking", "path": "/appointments/booking"}
                ]
            },
            {
                "name": "billing",
                "label": "Billing & Finance",
                "icon": "Wallet",
                "path": "/billing",
                "feature_key": "billing:billing",
                "sub_modules": [
                    {"name": "invoices", "label": "Patient Invoices", "path": "/billing/invoices"},
                    {"name": "insurance", "label": "Insurance Claims", "path": "/billing/claims"},
                    {"name": "payments", "label": "Payment Processing", "path": "/billing/payments"}
                ]
            },
            {
                "name": "inventory",
                "label": "Supply Chain",
                "icon": "Package",
                "path": "/inventory",
                "feature_key": "inventory:items",
                "sub_modules": [
                    {"name": "stock", "label": "Stock Management", "path": "/inventory/stock"},
                    {"name": "procurement", "label": "Procurement / PO", "path": "/inventory/purchasing"},
                    {"name": "suppliers", "label": "Suppliers Management", "path": "/inventory/suppliers"}
                ]
            },
            {
                "name": "pharmacy",
                "label": "Pharmacy",
                "icon": "Pill",
                "path": "/pharmacy",
                "feature_key": "pharmacy:medications",
                "sub_modules": [
                    {"name": "dispensing", "label": "Medication Dispensing", "path": "/pharmacy/dispensing"},
                    {"name": "labelling", "label": "Auto Labelling", "path": "/pharmacy/labelling"}
                ]
            },
            {
                "name": "radiology",
                "label": "Radiology (RIS/PACS)",
                "icon": "Activity",
                "path": "/radiology",
                "feature_key": "radiology:imaging",
                "sub_modules": [
                    {"name": "imaging", "label": "Dicom Viewer", "path": "/radiology/imaging"},
                    {"name": "reporting", "label": "Radiology Reporting", "path": "/radiology/reports"}
                ]
            },
            {
                "name": "hr",
                "label": "Human Resources",
                "icon": "Users",
                "path": "/hr",
                "feature_key": "hr:employees",
                "sub_modules": [
                    {"name": "employees", "label": "Employee Directory", "path": "/hr/employees"},
                    {"name": "payroll", "label": "Payroll System", "path": "/hr/payroll"},
                    {"name": "attendance", "label": "Attendance Tracking", "path": "/hr/attendance"}
                ]
            }
        ]

        for mod_item in module_data:
            # Check if module exists by name
            result = await db.execute(select(Module).filter(Module.name == mod_item["name"]).limit(1))
            module = result.scalar_one_or_none()
            
            if module:
                # Update module to belong to Elite Suite
                module.product_id = elite_suite.id
                module.label = mod_item["label"]
                module.icon = mod_item["icon"]
                module.path = mod_item["path"]
                print(f"Updated Module: {module.name}")
            else:
                # Create new module
                module = Module(
                    id=uuid.uuid4(),
                    product_id=elite_suite.id,
                    name=mod_item["name"],
                    label=mod_item["label"],
                    icon=mod_item["icon"],
                    path=mod_item["path"],
                    feature_key=mod_item["feature_key"],
                    is_active=True,
                    sort_order=module_data.index(mod_item) + 1
                )
                db.add(module)
                print(f"Created Module: {module.name}")
            
            await db.flush()

            # Handle Sub-Modules
            for sm_item in mod_item["sub_modules"]:
                # Check if sub-module exists
                result = await db.execute(
                    select(SubModule)
                    .filter(SubModule.module_id == module.id, SubModule.name == sm_item["name"])
                    .limit(1)
                )
                sub_module = result.scalar_one_or_none()
                
                if sub_module:
                    sub_module.label = sm_item["label"]
                    sub_module.path = sm_item["path"]
                    print(f"  Updated Sub-Module: {sub_module.name}")
                else:
                    sub_module = SubModule(
                        id=uuid.uuid4(),
                        module_id=module.id,
                        name=sm_item["name"],
                        label=sm_item["label"],
                        icon=module.icon, # Use parent icon for simplicity
                        path=sm_item["path"],
                        is_active=True,
                        sort_order=mod_item["sub_modules"].index(sm_item) + 1
                    )
                    db.add(sub_module)
                    print(f"  Created Sub-Module: {sub_module.name}")
                
                await db.flush()
                
                # Create a core feature for each sub-module if they don't have any
                result = await db.execute(select(Feature).filter(Feature.sub_module_id == sub_module.id))
                if not result.scalars().first():
                    feature = Feature(
                        id=uuid.uuid4(),
                        sub_module_id=sub_module.id,
                        name=f"manage_{sub_module.name}",
                        label=f"Manage {sub_module.label}",
                        description=f"Full access to {sub_module.label}",
                        is_active=True,
                        is_premium=True if "AI" in sub_module.label or "Premium" in sub_module.label else False
                    )
                    db.add(feature)
                    print(f"    Created Feature: {feature.name}")
                
        # 4. Subscribe the Hospital to Elite Suite
        result = await db.execute(
            select(HospitalSubscription)
            .filter(HospitalSubscription.hospital_id == hospital_id, HospitalSubscription.product_id == elite_suite.id)
            .limit(1)
        )
        subscription = result.scalar_one_or_none()
        
        if subscription:
            subscription.status = "active"
            print(f"Subscription for {hospital.name} to Elite Suite already exists.")
        else:
            subscription = HospitalSubscription(
                id=uuid.uuid4(),
                hospital_id=hospital_id,
                product_id=elite_suite.id,
                status="active"
            )
            db.add(subscription)
            print(f"Created Subscription for {hospital.name} to 'Elite Health Suite'")

        await db.commit()
        print("\n=== Elite Health Suite seeded successfully! ===\n")

if __name__ == "__main__":
    asyncio.run(seed_elite_suite())
