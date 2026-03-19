"""
Pytest configuration and fixtures for Phase 2 RBAC and Master Data tests.

Provides:
- Database session management
- FastAPI test client
- Test hospital fixture
- Role-based token fixtures
- Master data fixtures
- Cache clearing between tests
"""
import os
import asyncio
import uuid
import sys
from pathlib import Path
from typing import AsyncGenerator, Dict, List
from decimal import Decimal

# Add backend to PYTHONPATH for imports
backend_path = Path(__file__).parent.parent / 'backend'
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

# Set dummy environment variables BEFORE any app imports
# This prevents Supabase client from failing during module import
os.environ.setdefault('SUPABASE_URL', 'https://test.supabase.co')
os.environ.setdefault('SUPABASE_ANON_KEY', 'test_anon_key')
os.environ.setdefault('SUPABASE_JWT_SECRET', 'test_jwt_secret')
os.environ.setdefault('SECRET_KEY', 'test_secret_key_for_tests_12345')
os.environ.setdefault('HOSPITAL_ERP_API_KEY', 'test_api_key_for_tests_12345')

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.database import Base
from app.domain.users.models import User as UserModel
from app.domain.rbac.models import Role, Permission, Module, SubModule, Feature, Product, ProductPlan
from app.domain.tenants.models import Hospital
from app.domain.patients.models import Patient
from app.domain.staff.models import Staff, StaffShift
from app.domain.rooms.models import Room
from app.domain.departments.models import Department
from app.domain.tariffs.models import Tariff
# Import all models with cross-references to ensure they're registered
from app.domain.auth.models import PasswordResetToken, UserSession
from app.domain.licenses.models import License, SeatAssignment
from app.core.webhooks.models import WebhookEvent
from app.domain.rbac.models import user_roles

# Attendance domain (Phase 2 may need it)
try:
    from app.domain.attendance.models import Attendance
except ImportError:
    Attendance = None  # type: ignore

# Integration domain (APIKey, WebhookConfig)
try:
    from app.domain.integration.models import APIKey, WebhookConfig
except ImportError:
    APIKey = None  # type: ignore
    WebhookConfig = None  # type: ignore

# Products items catalog
try:
    from app.domain.products.models import Item, Category
except ImportError:
    Item = None  # type: ignore
    Category = None  # type: ignore

# Shifts domain (needed for staff_shifts FK)
try:
    from app.domain.shifts.models import Shift
except ImportError:
    Shift = None  # type: ignore

# Shopping cart and order domains
try:
    from app.domain.carts.models import Cart, CartItem
except ImportError:
    Cart = None  # type: ignore
    CartItem = None  # type: ignore

# Vendors domain (needed for item_vendors FK)
try:
    from app.domain.vendors.models import Vendor
except ImportError:
    Vendor = None  # type: ignore

try:
    from app.domain.orders.models import Order, OrderItem, OrderCounter
except ImportError:
    Order = None  # type: ignore
    OrderItem = None  # type: ignore
    OrderCounter = None  # type: ignore

try:
    from app.domain.invoices.models import Invoice
except ImportError:
    Invoice = None  # type: ignore

try:
    from app.domain.payments.models import Payment
except ImportError:
    Payment = None  # type: ignore

from app.core.security import create_access_token, create_refresh_token
from app.core.cache.hybrid_cache import hybrid_cache_service


# ==================== TEST DATABASE SETUP ====================

@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the entire test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def test_settings():
    """Create test settings with in-memory SQLite for fast tests."""
    settings = Settings()
    settings.DEBUG = True
    settings.SECRET_KEY = "test_secret_key_for_phase_2_12345"
    settings.REFRESH_SECRET_KEY = "test_refresh_secret_67890"
    settings.ALGORITHM = "HS256"
    settings.ACCESS_TOKEN_EXPIRE_MINUTES = 15
    settings.REFRESH_TOKEN_EXPIRE_DAYS = 7
    settings.CACHE_ENABLED = False  # Disable Redis for tests
    settings.USE_MOCK_DATA = True

    # Use in-memory SQLite for tests
    settings.DATABASE_URL = "sqlite+aiosqlite:///:memory:"
    return settings


@pytest.fixture(scope="session")
async def db_engine(test_settings):
    """Create database engine for tests."""
    # Use in-memory SQLite
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        poolclass=StaticPool
    )

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest.fixture
async def db(db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create a database session for each test with transaction rollback."""
    AsyncSessionLocal = sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with AsyncSessionLocal() as session:
        yield session
        # Rollback any uncommitted changes after test
        await session.rollback()


@pytest.fixture
async def app(test_settings) -> FastAPI:
    """Create FastAPI app instance for testing."""
    from app.main import app as fastapi_app

    # Override settings if needed
    fastapi_app.state.settings = test_settings

    return fastapi_app


@pytest.fixture
def client(app) -> TestClient:
    """Create test client."""
    return TestClient(app)


@pytest.fixture
async def async_client(app: FastAPI, db: AsyncSession) -> AsyncClient:
    """Create async test client with DB dependency override."""
    from app.core.database import get_db as original_get_db

    async def override_get_db():
        try:
            yield db
        finally:
            pass  # DB lifecycle managed by fixture

    app.dependency_overrides[original_get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


# ==================== HOSPITAL/TENANT FIXTURES ====================

@pytest.fixture
async def test_hospital(db: AsyncSession) -> Hospital:
    """Create a test hospital."""
    import random
    import string
    random_suffix = ''.join(random.choices(string.digits, k=4))
    hospital = Hospital(
        id=uuid.uuid4(),
        name=f"Test Hospital {random_suffix}",
        code=f"TEST{random_suffix}",
        is_active=True,
        timezone='UTC',
        features={}
    )
    db.add(hospital)
    await db.flush()
    return hospital


@pytest.fixture
async def second_hospital(db: AsyncSession) -> Hospital:
    """Create a second test hospital for isolation tests."""
    import random
    import string
    random_suffix = ''.join(random.choices(string.digits, k=4))
    hospital = Hospital(
        id=uuid.uuid4(),
        name="Second Hospital",
        code=f"TEST2{random_suffix}",
        is_active=True
    )
    db.add(hospital)
    await db.flush()
    return hospital


# ==================== ROLE FIXTURES ====================

# Predefined role configurations for tests
ROLE_FIXTURES = {
    "superadmin": {
        "name": "superadmin",
        "description": "System superuser with full access",
        "permissions": [
            # Wildcard permissions that expand to all modules
            "patients:*",
            "staff:*",
            "users:*",
            "tenants:*",
            "hospitals:*",
            "roles:*",
            "permissions:*",
            "locations:*",
            "items:*",
            "departments:*",
            "tariffs:*",
            "attendance:*",
            "shifts:*",
            "products:*"
        ]
    },
    "hospital_admin": {
        "name": "hospital_admin",
        "description": "Hospital administrator with management access",
        "permissions": [
            "patients:read", "patients:create", "patients:update",  # No delete
            "staff:read", "staff:create", "staff:update",  # No delete
            "users:read", "users:create", "users:update",  # No delete
            "locations:read", "locations:create", "locations:update",
            "items:read", "items:create", "items:update",
            "departments:read", "departments:create", "departments:update",
            "tariffs:read", "tariffs:create", "tariffs:update",
            "attendance:read", "attendance:create", "attendance:update",
            "shifts:read", "shifts:create", "shifts:update"
        ]
    },
    "doctor": {
        "name": "doctor",
        "description": "Medical doctor with patient and limited staff access",
        "permissions": [
            "patients:access",  # Required by two-layer model
            "patients:read", "patients:create", "patients:update",
            "staff:read"
        ]
    },
    "nurse": {
        "name": "nurse",
        "description": "Nurse with patient read and limited staff access",
        "permissions": [
            "patients:read",
            "staff:read"
        ]
    },
    "receptionist": {
        "name": "receptionist",
        "description": "Front desk with patient registration access",
        "permissions": [
            "patients:read",
            "patients:create"
        ]
    },
    "researcher": {
        "name": "researcher",
        "description": "Medical researcher with full patient data access",
        "permissions": [
            "patients:*",  # Wildcard grants all CRUD actions
            "staff:read"
        ]
    }
}


@pytest.fixture
async def roles(db: AsyncSession) -> Dict[str, Role]:
    """Create all standard test roles and return them as dict."""
    from sqlalchemy import select
    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import selectinload

    created_roles = {}

    # Preload all existing roles in one query to avoid N+1 and TOCTOU
    result = await db.execute(select(Role.name, Role.id))
    existing_roles = {name: id for name, id in result.all()}

    for role_key, role_data in ROLE_FIXTURES.items():
        if role_data["name"] in existing_roles:
            # Fetch by ID with permissions eagerly loaded
            role = await db.get(
                Role,
                existing_roles[role_data["name"]],
                options=[selectinload(Role.permissions)]
            )
            created_roles[role_key] = role
        else:
            # Create new role
            role = Role(
                id=uuid.uuid4(),
                name=role_data["name"],
                description=role_data["description"],
                is_system=role_key == "superadmin"  # superadmin is system role
            )
            db.add(role)
            try:
                await db.flush()
            except IntegrityError:
                # Race condition: another transaction inserted same role
                await db.rollback()
                result = await db.execute(
                    select(Role).where(Role.name == role_data["name"]).options(selectinload(Role.permissions))
                )
                role = result.scalar_one()
            created_roles[role_key] = role

    await db.flush()
    return created_roles


@pytest.fixture
async def permissions(db: AsyncSession, roles: Dict[str, Role]) -> Dict[str, List[Permission]]:
    """Create permissions and assign to roles based on ROLE_FIXTURES."""
    from sqlalchemy import select
    from sqlalchemy.exc import IntegrityError

    permission_map = {}

    # Preload all existing permissions to avoid N+1 and duplicate queries
    result = await db.execute(select(Permission.name, Permission.id, Permission.module, Permission.action))
    existing_perms = {name: (id, module, action) for name, id, module, action in result.all()}

    for role_key, role_data in ROLE_FIXTURES.items():
        role = roles[role_key]
        role_permissions = []

        for perm_name in role_data["permissions"]:
            if perm_name in existing_perms:
                perm_id, module, action = existing_perms[perm_name]
                # Fetch the actual Permission object
                perm = await db.get(Permission, perm_id)
            else:
                # Extract module and action from permission name
                parts = perm_name.split(":")
                module = parts[0]
                action = parts[1] if len(parts) > 1 else "*"

                perm = Permission(
                    id=uuid.uuid4(),
                    name=perm_name,
                    module=module,
                    action=action,
                    description=f"Permission for {perm_name}"
                )
                db.add(perm)
                try:
                    await db.flush()
                except IntegrityError:
                    # Race condition: another transaction inserted same permission
                    await db.rollback()
                    result = await db.execute(select(Permission).where(Permission.name == perm_name))
                    perm = result.scalar_one()
                existing_perms[perm_name] = (perm.id, module, action)

            # Associate permission with role
            if perm not in role.permissions:
                role.permissions.append(perm)
            role_permissions.append(perm)

        permission_map[role_key] = role_permissions

    await db.flush()
    return permission_map


# ==================== USER FIXTURES ====================

USER_FIXTURES = {
    "superadmin_user": {
        "email": "superadmin@test.com",
        "full_name": "Super Admin",
        "password": "SuperPass123!",
        "role_names": ["superadmin"],
        "is_active": True
    },
    "hospital_admin_user": {
        "email": "admin@test.com",
        "full_name": "Hospital Admin",
        "password": "AdminPass123!",
        "role_names": ["hospital_admin"],
        "is_active": True
    },
    "doctor_user": {
        "email": "doctor@test.com",
        "full_name": "Dr. Test",
        "password": "DoctorPass123!",
        "role_names": ["doctor"],
        "is_active": True
    },
    "nurse_user": {
        "email": "nurse@test.com",
        "full_name": "Nurse Test",
        "password": "NursePass123!",
        "role_names": ["nurse"],
        "is_active": True
    },
    "receptionist_user": {
        "email": "receptionist@test.com",
        "full_name": "Receptionist Test",
        "password": "ReceptPass123!",
        "role_names": ["receptionist"],
        "is_active": True
    }
}


@pytest.fixture
async def users(
    db: AsyncSession,
    test_hospital: Hospital,
    roles: Dict[str, Role]
) -> Dict[str, UserModel]:
    """Create test users and assign roles."""
    from app.core.security import get_password_hash

    created_users = {}

    # First create all users without roles
    for user_key, user_data in USER_FIXTURES.items():
        user = UserModel(
            id=uuid.uuid4(),
            email=user_data["email"],
            full_name=user_data["full_name"],
            hashed_password=get_password_hash(user_data["password"]),
            hospital_id=test_hospital.id,
            is_active=user_data["is_active"]
        )
        db.add(user)
        created_users[user_key] = user

    await db.flush()

    # Then assign roles using direct association table inserts to avoid lazy loading
    for user_key, user_data in USER_FIXTURES.items():
        user = created_users[user_key]
        for role_name in user_data["role_names"]:
            role = roles[role_name]
            stmt = user_roles.insert().values(user_id=user.id, role_id=role.id)
            await db.execute(stmt)

    await db.flush()
    return created_users


@pytest.fixture
async def user_with_multiple_roles(
    db: AsyncSession,
    test_hospital: Hospital,
    roles: Dict[str, Role]
) -> UserModel:
    """Create user with multiple roles to test permission union."""
    from app.core.security import get_password_hash

    user = UserModel(
        id=uuid.uuid4(),
        email="multi.role@test.com",
        full_name="Multi Role User",
        hashed_password=get_password_hash("MultiPass123!"),
        hospital_id=test_hospital.id,
        is_active=True
    )
    db.add(user)
    await db.flush()

    # Assign both doctor and nurse roles
    user.roles.append(roles["doctor"])
    user.roles.append(roles["nurse"])

    return user


# ==================== TOKEN FIXTURES ====================

@pytest.fixture
def superadmin_token(
    test_settings,
    users: Dict[str, UserModel],
    permissions: Dict[str, List[Permission]]
) -> str:
    """Generate valid JWT for superadmin user."""
    user = users["superadmin_user"]
    perm_list = [p.name for p in permissions["superadmin"]]

    with test_settings:
        token = create_access_token(
            subject=str(user.id),
            hospital_id=str(user.hospital_id),
            roles=["superadmin"],
            permissions=perm_list
        )
    return token


@pytest.fixture
def hospital_admin_token(
    test_settings,
    users: Dict[str, UserModel],
    permissions: Dict[str, List[Permission]]
) -> str:
    """Generate valid JWT for hospital admin user."""
    user = users["hospital_admin_user"]
    perm_list = [p.name for p in permissions["hospital_admin"]]

    with test_settings:
        token = create_access_token(
            subject=str(user.id),
            hospital_id=str(user.hospital_id),
            roles=["hospital_admin"],
            permissions=perm_list
        )
    return token


@pytest.fixture
def doctor_token(
    test_settings,
    users: Dict[str, UserModel],
    permissions: Dict[str, List[Permission]]
) -> str:
    """Generate valid JWT for doctor user."""
    user = users["doctor_user"]
    perm_list = [p.name for p in permissions["doctor"]]

    with test_settings:
        token = create_access_token(
            subject=str(user.id),
            hospital_id=str(user.hospital_id),
            roles=["doctor"],
            permissions=perm_list
        )
    return token


@pytest.fixture
def nurse_token(
    test_settings,
    users: Dict[str, UserModel],
    permissions: Dict[str, List[Permission]]
) -> str:
    """Generate valid JWT for nurse user."""
    user = users["nurse_user"]
    perm_list = [p.name for p in permissions["nurse"]]

    with test_settings:
        token = create_access_token(
            subject=str(user.id),
            hospital_id=str(user.hospital_id),
            roles=["nurse"],
            permissions=perm_list
        )
    return token


@pytest.fixture
def receptionist_token(
    test_settings,
    users: Dict[str, UserModel],
    permissions: Dict[str, List[Permission]]
) -> str:
    """Generate valid JWT for receptionist user."""
    user = users["receptionist_user"]
    perm_list = [p.name for p in permissions["receptionist"]]

    with test_settings:
        token = create_access_token(
            subject=str(user.id),
            hospital_id=str(user.hospital_id),
            roles=["receptionist"],
            permissions=perm_list
        )
    return token


# ==================== MASTER DATA FIXTURES ====================

@pytest.fixture
async def test_patients(
    db: AsyncSession,
    test_hospital: Hospital
) -> List[Patient]:
    """Create sample patients."""
    patients = []

    for i in range(3):
        patient = Patient(
            id=uuid.uuid4(),
            full_name=f"Test Patient {i+1}",
            nik=f"1234567890{i:04d}",
            birth_date=f"199{i}-01-01",
            gender="male" if i % 2 == 0 else "female",
            phone=f"+628123456{i:04d}",
            email=f"patient{i+1}@test.com",
            address=f"Test Address {i+1}",
            insurance_type="bpjs" if i < 2 else "self-pay",
            insurance_number=f"INS-{i+1:04d}",
            blood_type="A+" if i % 2 == 0 else "B+",
            allergies=["penicillin"] if i == 0 else [],
            emergency_contact='{"name": "Emergency Contact", "phone": "+628999999999"}',
            hospital_id=test_hospital.id,
            is_active=True
        )
        db.add(patient)
        patients.append(patient)

    await db.flush()
    return patients


@pytest.fixture
async def test_staff(
    db: AsyncSession,
    test_hospital: Hospital
) -> List[Staff]:
    """Create sample staff members."""
    staff_members = []

    # Need to ensure department exists first
    from app.domain.departments.models import Department
    dept = Department(
        id=uuid.uuid4(),
        name="General Medicine",
        code="GMED",
        description="General Medicine Department",
        hospital_id=test_hospital.id,
        is_active=True
    )
    db.add(dept)
    await db.flush()

    for i in range(3):
        staff = Staff(
            id=uuid.uuid4(),
            full_name=f"Staff Member {i+1}",
            email=f"staff{i+1}@test.com",
            phone=f"+628987654{i:04d}",
            department_id=dept.id,
            hospital_id=test_hospital.id,
            is_active=True
        )
        db.add(staff)
        staff_members.append(staff)

    await db.flush()
    return staff_members


@pytest.fixture
async def test_locations_hierarchy(
    db: AsyncSession,
    test_hospital: Hospital
) -> Dict[str, List]:
    """
    Create hierarchical location structure:
    Hospital -> Building -> Floor -> Room
    """
    locations = {"buildings": [], "floors": [], "rooms": []}

    # Create building
    building = Room(
        id=uuid.uuid4(),
        name="Main Building",
        code="BLDG-MAIN",
        room_type="building",
        location="Grounds",
        department_id=None,
        hospital_id=test_hospital.id,
        is_active=True
    )
    db.add(building)
    await db.flush()
    locations["buildings"].append(building)

    # Create floors
    for floor_num in [1, 2]:
        floor = Room(
            id=uuid.uuid4(),
            name=f"Floor {floor_num}",
            code=f"F{floor_num}",
            room_type="floor",
            location=f"Main Building, Floor {floor_num}",
            department_id=None,
            hospital_id=test_hospital.id,
            is_active=True
        )
        # Set parent relationship via location hierarchy
        floor.location = f"building:{building.id}"
        db.add(floor)
        await db.flush()
        locations["floors"].append(floor)

        # Create rooms on each floor
        for room_num in [1, 2]:
            room = Room(
                id=uuid.uuid4(),
                name=f"Room {floor_num}{room_num}",
                code=f"R{floor_num}{room_num}",
                room_type="consultation",
                location=f"Main Building, Floor {floor_num}",
                department_id=None,
                hospital_id=test_hospital.id,
                is_active=True
            )
            db.add(room)
            await db.flush()
            locations["rooms"].append(room)

    await db.flush()
    return locations


@pytest.fixture
async def test_items(
    db: AsyncSession,
    test_hospital: Hospital
) -> List[Item]:
    """Create sample catalog items with unique SKUs."""
    items = []

    # Need category
    from app.domain.products.models import Category
    category = Category(
        id=uuid.uuid4(),
        name="Medical Supplies",
        code="MED-SUP",
        description="Medical Supplies Category",
        is_active=True
    )
    db.add(category)
    await db.flush()

    for i in range(5):
        item = Item(
            id=uuid.uuid4(),
            name=f"Medical Item {i+1}",
            sku=f"SKU-{i+1:04d}",
            description=f"Description for item {i+1}",
            category_id=category.id,
            unit_price=Decimal(f"{(i+1)*10}.00"),
            cost_price=Decimal(f"{(i+1)*5}.00"),
            stock_quantity=100 + (i * 10),
            reorder_level=20,
            is_active=True
        )
        db.add(item)
        items.append(item)

    await db.flush()
    return items


# ==================== CACHE FIXTURES ====================

@pytest.fixture
async def clear_cache():
    """Clear Redis cache between tests."""
    if hybrid_cache_service.redis_client and hybrid_cache_service.redis_client.is_connected:
        await hybrid_cache_service.redis_client.flushdb()
    else:
        # Clear in-memory cache
        hybrid_cache_service._local_cache.clear()
    yield
    # Cleanup after test
    if hybrid_cache_service.redis_client and hybrid_cache_service.redis_client.is_connected:
        await hybrid_cache_service.redis_client.flushdb()
    hybrid_cache_service._local_cache.clear()


# ==================== HELPER FIXTURES ====================

@pytest.fixture
async def setup_test_data(
    db: AsyncSession,
    test_hospital: Hospital,
    roles: Dict[str, Role],
    permissions: Dict[str, List[Permission]],
    users: Dict[str, UserModel],
    test_patients: List[Patient],
    test_staff: List[Staff],
    test_locations_hierarchy: Dict[str, List],
    test_items: List[Item]
):
    """
    Comprehensive fixture that sets up all test data at once.
    Available if tests need full dataset.
    """
    return {
        "hospital": test_hospital,
        "roles": roles,
        "permissions": permissions,
        "users": users,
        "patients": test_patients,
        "staff": test_staff,
        "locations": test_locations_hierarchy,
        "items": test_items
    }
