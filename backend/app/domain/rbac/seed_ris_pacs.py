import uuid
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.domain.rbac.models import Product, Module, SubModule, Feature, HospitalSubscription
from app.domain.tenants.models import Hospital
from app.core.database import async_session_maker

async def seed_ris_pacs_suite():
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
        print(f"Seeding RIS/PACS Suite for hospital: {hospital.name} ({hospital_id})")

        # 2. Check if "RIS & PACS Enterprise" already exists
        result = await db.execute(select(Product).filter(Product.name == "RIS & PACS Enterprise").limit(1))
        ris_pacs_suite = result.scalar_one_or_none()
        
        if ris_pacs_suite:
            print(f"Product 'RIS & PACS Enterprise' already exists (ID: {ris_pacs_suite.id}). Updating...")
        else:
            ris_pacs_suite = Product(
                id=uuid.uuid4(),
                name="RIS & PACS Enterprise",
                sku="HOSP-RISPACS-001",
                description="Comprehensive Radiology Information System and PACS for advanced imaging workflows.",
                icon="Activity",
                is_active=True,
                is_core=False,
                sort_order=20,
                price_monthly=8000000.00, # 8jt IDR
                price_yearly=80000000.00   # 80jt IDR
            )
            db.add(ris_pacs_suite)
            print("Created new Product: RIS & PACS Enterprise")
        
        await db.flush()

        # 3. Define Modules to be assigned
        module_data = [
            {
                "name": "dashboard",
                "label": "Radiology Dashboard",
                "icon": "LayoutDashboard",
                "path": "/dashboard",
                "feature_key": "dashboard:view",
                "sub_modules": [
                    {"name": "main_dashboard", "label": "Main Dashboard", "path": "/dashboard"},
                ]
            },
            {
                "name": "worklist",
                "label": "Modality Worklist",
                "icon": "ClipboardList",
                "path": "/worklist",
                "feature_key": "radiology:worklist",
                "sub_modules": [
                    {"name": "today_worklist", "label": "Today's Worklist", "path": "/worklist"},
                ]
            },
            {
                "name": "orders",
                "label": "Radiology Orders",
                "icon": "FileText",
                "path": "/orders",
                "feature_key": "radiology:orders",
                "sub_modules": [
                    {"name": "order_list", "label": "All Orders", "path": "/orders"},
                    {"name": "order_workflow", "label": "Order Workflow", "path": "/orders/workflow"},
                    {"name": "new_order", "label": "Create Order", "path": "/orders/new"}
                ]
            },
            {
                "name": "studies",
                "label": "Imaging Studies",
                "icon": "Activity",
                "path": "/studies",
                "feature_key": "radiology:imaging",
                "sub_modules": [
                    {"name": "study_list", "label": "All Studies", "path": "/studies"},
                    {"name": "dicom_viewer", "label": "DICOM Viewer", "path": "/dicom-viewer"},
                    {"name": "dicom_upload", "label": "Upload DICOM", "path": "/dicom-upload"},
                    {"name": "pacs_intake", "label": "Intake Dashboard", "path": "/pacs/intake"}
                ]
            },
            {
                "name": "reports",
                "label": "Radiology Reports",
                "icon": "FileText",
                "path": "/reports",
                "feature_key": "radiology:reports",
                "sub_modules": [
                    {"name": "report_dashboard", "label": "Report Dashboard", "path": "/reports/dashboard"},
                    {"name": "modality_report", "label": "Modality Report", "path": "/reports/modality"},
                    {"name": "productivity_report", "label": "Productivity Report", "path": "/reports/productivity"},
                    {"name": "storage_report", "label": "Storage Report", "path": "/reports/storage"}
                ]
            },
            {
                "name": "patients_doctors",
                "label": "Patients & Doctors",
                "icon": "Users",
                "path": "/patients",
                "feature_key": "patients:patients",
                "sub_modules": [
                    {"name": "patients_list", "label": "Patients Directory", "path": "/patients"},
                    {"name": "doctors_list", "label": "Doctors Directory", "path": "/doctors"},
                ]
            },
            {
                "name": "pacs_admin",
                "label": "PACS Administration",
                "icon": "Settings",
                "path": "/modalities",
                "feature_key": "settings:settings",
                "sub_modules": [
                    {"name": "modalities", "label": "Modalities", "path": "/modalities"},
                    {"name": "dicom_nodes", "label": "DICOM Nodes", "path": "/dicom-nodes"},
                    {"name": "procedures", "label": "Procedures", "path": "/procedures"},
                    {"name": "mappings", "label": "Protocol Mappings", "path": "/mappings"},
                    {"name": "external_systems", "label": "External Systems", "path": "/external-systems"}
                ]
            },
            {
                "name": "system_monitor",
                "label": "System & Monitors",
                "icon": "Activity",
                "path": "/storage-monitor",
                "feature_key": "settings:settings",
                "sub_modules": [
                    {"name": "storage_monitor", "label": "Storage Monitor", "path": "/storage-monitor"},
                    {"name": "storage_lifecycle", "label": "Storage Lifecycle", "path": "/storage-management"},
                    {"name": "integration_monitor", "label": "Integration Monitor", "path": "/integration-monitor"},
                    {"name": "satusehat_monitor", "label": "SatuSehat Monitor", "path": "/satusehat-monitor"},
                    {"name": "audit_logs", "label": "Audit Logs", "path": "/audit-logs"}
                ]
            }
        ]

        for mod_item in module_data:
            # Check if module exists by name AND product id
            result = await db.execute(
                select(Module)
                .filter(Module.name == mod_item["name"], Module.product_id == ris_pacs_suite.id)
                .limit(1)
            )
            module = result.scalar_one_or_none()
            
            if module:
                module.label = mod_item["label"]
                module.icon = mod_item["icon"]
                module.path = mod_item["path"]
                print(f"Updated Module: {module.name}")
            else:
                module = Module(
                    id=uuid.uuid4(),
                    product_id=ris_pacs_suite.id,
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

            for sm_item in mod_item["sub_modules"]:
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
                        icon=module.icon,
                        path=sm_item["path"],
                        is_active=True,
                        sort_order=mod_item["sub_modules"].index(sm_item) + 1
                    )
                    db.add(sub_module)
                    print(f"  Created Sub-Module: {sub_module.name}")
                
                await db.flush()
                
                result = await db.execute(select(Feature).filter(Feature.sub_module_id == sub_module.id))
                if not result.scalars().first():
                    feature = Feature(
                        id=uuid.uuid4(),
                        sub_module_id=sub_module.id,
                        name=f"manage_{sub_module.name}",
                        label=f"Manage {sub_module.label}",
                        description=f"Full access to {sub_module.label}",
                        is_active=True,
                        is_premium=True if "Monitor" in sub_module.label or "Report" in sub_module.label else False
                    )
                    db.add(feature)
                    print(f"    Created Feature: {feature.name}")
                
        # 4. Subscribe the Hospital
        result = await db.execute(
            select(HospitalSubscription)
            .filter(HospitalSubscription.hospital_id == hospital_id, HospitalSubscription.product_id == ris_pacs_suite.id)
            .limit(1)
        )
        subscription = result.scalar_one_or_none()
        
        if subscription:
            subscription.status = "active"
            print(f"Subscription already exists.")
        else:
            subscription = HospitalSubscription(
                id=uuid.uuid4(),
                hospital_id=hospital_id,
                product_id=ris_pacs_suite.id,
                status="active"
            )
            db.add(subscription)
            print(f"Created Subscription")

        await db.commit()
        print("\n=== RIS/PACS Suite seeded successfully! ===\n")

if __name__ == "__main__":
    asyncio.run(seed_ris_pacs_suite())
