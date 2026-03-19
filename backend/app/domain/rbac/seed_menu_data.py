import uuid
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.domain.rbac.models import Product, Module, SubModule, Feature, HospitalSubscription
from app.domain.tenants.models import Hospital
from app.core.database import async_session_maker

async def seed_menu_data():
    async with async_session_maker() as db:
        # 1. Get/Create a Hospital
        result = await db.execute(select(Hospital).limit(1))
        hospital = result.scalar_one_or_none()
        if not hospital:
            print("No hospital found. Please seed hospitals first.")
            return
        
        hospital_id = hospital.id
        print(f"Seeding menu for hospital: {hospital.name} ({hospital_id})")

        # 2. Cleanup existing menu data to avoid duplicates
        # await db.execute(delete(HospitalSubscription).where(HospitalSubscription.hospital_id == hospital_id))
        # await db.execute(delete(Product))
        
        # 3. Create Products
        clinical_suite = Product(
            id=uuid.uuid4(),
            name="Clinical Suite",
            description="Complete clinical management solution",
            icon="Activity",
            is_active=True,
            sort_order=1
        )
        db.add(clinical_suite)
        await db.flush()

        # 4. Create Modules
        dashboard_mod = Module(
            id=uuid.uuid4(),
            product_id=clinical_suite.id,
            name="dashboard",
            label="Dashboard",
            icon="LayoutDashboard",
            path="/dashboard",
            feature_key="dashboard:view",
            is_active=True,
            sort_order=1
        )
        
        users_mod = Module(
            id=uuid.uuid4(),
            product_id=clinical_suite.id,
            name="users",
            label="User Management",
            icon="Users",
            path="/account",
            feature_key="users:users",
            is_active=True,
            sort_order=2
        )
        
        patients_mod = Module(
            id=uuid.uuid4(),
            product_id=clinical_suite.id,
            name="patients",
            label="Patients",
            icon="UserRound",
            path="/patients",
            feature_key="patients:patients",
            is_active=True,
            sort_order=3
        )

        db.add_all([dashboard_mod, users_mod, patients_mod])
        await db.flush()

        # 5. Create Sub-Modules for Users
        user_list_sub = SubModule(
            id=uuid.uuid4(),
            module_id=users_mod.id,
            name="user_list",
            label="Users",
            icon="Users",
            path="/account/members/users",
            is_active=True,
            sort_order=1
        )
        
        role_list_sub = SubModule(
            id=uuid.uuid4(),
            module_id=users_mod.id,
            name="role_list",
            label="Roles",
            icon="Shield",
            path="/account/members/roles",
            is_active=True,
            sort_order=2
        )
        
        perm_list_sub = SubModule(
            id=uuid.uuid4(),
            module_id=users_mod.id,
            name="permission_list",
            label="Permissions",
            icon="Key",
            path="/account/members/permissions",
            is_active=True,
            sort_order=3
        )

        db.add_all([user_list_sub, role_list_sub, perm_list_sub])
        await db.flush()

        # 6. Subscribe Hospital to Product
        subscription = HospitalSubscription(
            id=uuid.uuid4(),
            hospital_id=hospital_id,
            product_id=clinical_suite.id,
            status="active"
        )
        db.add(subscription)
        
        await db.commit()
        print("Menu data seeded successfully!")

if __name__ == "__main__":
    asyncio.run(seed_menu_data())
