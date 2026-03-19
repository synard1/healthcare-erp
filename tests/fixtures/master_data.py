"""
Master data fixtures for testing patients, staff, locations, and items.

Provides:
- create_test_patients(): Create sample patient records
- create_test_staff(): Create sample staff records
- create_test_locations_hierarchy(): Create hospital → building → floor → room hierarchy
- create_test_items(): Create catalog items with unique SKUs
- create_test_departments(): Create departments for staff assignments
"""
import uuid
from typing import Dict, List, Optional, Any
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.patients.models import Patient
from app.domain.staff.models import Staff
from app.domain.rooms.models import Room, Department
from app.domain.products.models import Item, Category
from app.domain.departments.models import Department as OldDepartment


# ==================== PATIENTS ====================

async def create_test_patients(
    db: AsyncSession,
    hospital_id: uuid.UUID,
    count: int = 3,
    patient_data: Optional[List[Dict[str, Any]]] = None
) -> List[Patient]:
    """
    Create sample patients for testing.

    Args:
        db: AsyncSession database connection
        hospital_id: Hospital to associate patients with
        count: Number of patients to create
        patient_data: Optional list of dicts with patient attributes.
                     If None, generates default test patients.

    Returns:
        List of created Patient objects
    """
    patients = []

    if patient_data:
        for i, data in enumerate(patient_data[:count]):
            patient = Patient(
                id=uuid.uuid4(),
                full_name=data.get("full_name", f"Test Patient {i+1}"),
                nik=data.get("nik", f"1234567890{i:04d}"),
                birth_date=data.get("birth_date"),
                gender=data.get("gender", "male"),
                phone=data.get("phone", f"+628123456{i:04d}"),
                email=data.get("email", f"patient{i+1}@test.com"),
                address=data.get("address", f"Test Address {i+1}"),
                insurance_type=data.get("insurance_type", "self-pay"),
                insurance_number=data.get("insurance_number", f"INS-{i+1:04d}"),
                blood_type=data.get("blood_type", "A+"),
                allergies=data.get("allergies", []),
                emergency_contact=data.get("emergency_contact"),
                hospital_id=hospital_id,
                is_active=data.get("is_active", True)
            )
            db.add(patient)
            patients.append(patient)
    else:
        # Default test patients
        for i in range(count):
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
                hospital_id=hospital_id,
                is_active=True
            )
            db.add(patient)
            patients.append(patient)

    await db.flush()
    return patients


# ==================== STAFF ====================

async def create_test_department(
    db: AsyncSession,
    hospital_id: uuid.UUID,
    name: str = "General Medicine",
    code: str = "GMED"
) -> Department:
    """Create a test department."""
    dept = Department(
        id=uuid.uuid4(),
        name=name,
        code=code,
        description=f"{name} Department",
        hospital_id=hospital_id,
        is_active=True
    )
    db.add(dept)
    await db.flush()
    return dept


async def create_test_staff(
    db: AsyncSession,
    hospital_id: uuid.UUID,
    department: Optional[Department] = None,
    count: int = 3,
    staff_data: Optional[List[Dict[str, Any]]] = None
) -> List[Staff]:
    """
    Create sample staff members for testing.

    Args:
        db: AsyncSession database connection
        hospital_id: Hospital to associate staff with
        department: Optional department to assign. If None, creates one.
        count: Number of staff to create
        staff_data: Optional custom staff data

    Returns:
        List of created Staff objects
    """
    if department is None:
        department = await create_test_department(db, hospital_id)

    staff_members = []

    if staff_data:
        for i, data in enumerate(staff_data[:count]):
            staff = Staff(
                id=uuid.uuid4(),
                full_name=data.get("full_name", f"Staff Member {i+1}"),
                email=data.get("email", f"staff{i+1}@test.com"),
                phone=data.get("phone", f"+628987654{i:04d}"),
                position=data.get("position", "General Staff"),
                department_id=department.id,
                hospital_id=hospital_id,
                is_active=data.get("is_active", True)
            )
            db.add(staff)
            staff_members.append(staff)
    else:
        for i in range(count):
            staff = Staff(
                id=uuid.uuid4(),
                full_name=f"Staff Member {i+1}",
                email=f"staff{i+1}@test.com",
                phone=f"+628987654{i:04d}",
                position="Nurse" if i == 0 else "Technician",
                department_id=department.id,
                hospital_id=hospital_id,
                is_active=True
            )
            db.add(staff)
            staff_members.append(staff)

    await db.flush()
    return staff_members


# ==================== LOCATIONS HIERARCHY ====================

async def create_test_locations_hierarchy(
    db: AsyncSession,
    hospital_id: uuid.UUID,
    building_data: Optional[Dict[str, Any]] = None,
    floor_count: int = 2,
    rooms_per_floor: int = 2
) -> Dict[str, List[Room]]:
    """
    Create hierarchical location structure:
    Hospital → Building → Floor → Room

    Args:
        db: AsyncSession database connection
        hospital_id: Hospital to associate locations with
        building_data: Optional custom building attributes
        floor_count: Number of floors to create
        rooms_per_floor: Number of rooms per floor

    Returns:
        Dict with keys: 'building', 'floors', 'rooms' containing created objects
    """
    locations = {"building": [], "floors": [], "rooms": []}

    # Create building
    building = Room(
        id=uuid.uuid4(),
        name=building_data.get("name", "Main Building") if building_data else "Main Building",
        code=building_data.get("code", "BLDG-MAIN") if building_data else "BLDG-MAIN",
        room_type="building",
        location="Grounds",
        department_id=None,
        hospital_id=hospital_id,
        is_active=True
    )
    db.add(building)
    await db.flush()
    locations["building"].append(building)

    # Create floors
    for floor_num in range(1, floor_count + 1):
        floor = Room(
            id=uuid.uuid4(),
            name=f"Floor {floor_num}",
            code=f"F{floor_num}",
            room_type="floor",
            location=f"Main Building, Floor {floor_num}",
            department_id=None,
            hospital_id=hospital_id,
            is_active=True
        )
        db.add(floor)
        await db.flush()
        locations["floors"].append(floor)

        # Create rooms on each floor
        for room_num in range(1, rooms_per_floor + 1):
            room = Room(
                id=uuid.uuid4(),
                name=f"Room {floor_num}{room_num}",
                code=f"R{floor_num}{room_num}",
                room_type="consultation",
                location=f"Main Building, Floor {floor_num}",
                department_id=None,
                hospital_id=hospital_id,
                is_active=True
            )
            db.add(room)
            locations["rooms"].append(room)

    await db.flush()
    return locations


# ==================== ITEMS / PRODUCTS ====================

async def create_test_category(
    db: AsyncSession,
    name: str = "Medical Supplies",
    code: str = "MED-SUP"
) -> Category:
    """Create a test product category."""
    category = Category(
        id=uuid.uuid4(),
        name=name,
        code=code,
        description=f"{name} Category",
        is_active=True
    )
    db.add(category)
    await db.flush()
    return category


async def create_test_items(
    db: AsyncSession,
    hospital_id: uuid.UUID,
    category: Optional[Category] = None,
    count: int = 5,
    items_data: Optional[List[Dict[str, Any]]] = None
) -> List[Item]:
    """
    Create sample catalog items with unique SKUs.

    Args:
        db: AsyncSession database connection
        hospital_id: Hospital to associate items with
        category: Optional category. If None, creates one.
        count: Number of items to create
        items_data: Optional custom item data

    Returns:
        List of created Item objects
    """
    if category is None:
        category = await create_test_category(db)

    items = []

    if items_data:
        for i, data in enumerate(items_data[:count]):
            item = Item(
                id=uuid.uuid4(),
                name=data.get("name", f"Medical Item {i+1}"),
                sku=data.get("sku", f"SKU-{i+1:04d}"),
                description=data.get("description", f"Description for item {i+1}"),
                category_id=category.id,
                unit_price=data.get("unit_price", Decimal(f"{(i+1)*10}.00")),
                cost_price=data.get("cost_price", Decimal(f"{(i+1)*5}.00")),
                stock_quantity=data.get("stock_quantity", 100 + (i * 10)),
                reorder_level=data.get("reorder_level", 20),
                is_active=data.get("is_active", True)
            )
            db.add(item)
            items.append(item)
    else:
        for i in range(count):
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


# ==================== DEPARTMENTS ====================

async def create_test_departments(
    db: AsyncSession,
    hospital_id: uuid.UUID,
    count: int = 3
) -> List[Department]:
    """
    Create test departments.

    Args:
        db: AsyncSession database connection
        hospital_id: Hospital to associate departments with
        count: Number of departments to create

    Returns:
        List of created Department objects
    """
    departments = []

    dept_names = [
        ("General Medicine", "GMED"),
        ("Emergency", "EMER"),
        ("Radiology", "RAD")
    ]

    for i in range(min(count, len(dept_names))):
        name, code = dept_names[i]
        dept = Department(
            id=uuid.uuid4(),
            name=name,
            code=code,
            description=f"{name} Department",
            hospital_id=hospital_id,
            is_active=True
        )
        db.add(dept)
        departments.append(dept)

    if count > len(dept_names):
        for i in range(len(dept_names), count):
            dept = Department(
                id=uuid.uuid4(),
                name=f"Department {i+1}",
                code=f"DEP{i+1:03d}",
                description=f"Department {i+1}",
                hospital_id=hospital_id,
                is_active=True
            )
            db.add(dept)
            departments.append(dept)

    await db.flush()
    return departments
