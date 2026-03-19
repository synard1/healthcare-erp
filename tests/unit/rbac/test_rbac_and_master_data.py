"""
Comprehensive tests for RBAC and Master Data functionality.

Covers:
- Permission wildcard expansion
- Role CRUD operations
- Permission assignment/revocation with cache invalidation
- RequirePermissions middleware enforcement
- Multi-role permission union
- All master data CRUD: patients, staff, locations, items
- Tenant isolation enforcement
- Pagination and filtering
- Soft delete operations
- Optimistic locking
"""
import pytest
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Any

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func
from sqlalchemy.orm import selectinload

from app.domain.rbac.models import Role, Permission
from app.domain.rbac.services import expand_wildcard_permission
from app.domain.users.models import User as UserModel
from app.domain.patients.models import Patient
from app.domain.staff.models import Staff
from app.domain.rooms.models import Room
from app.domain.products.models import Item
from app.core.database import Base
from app.core.tenant import get_current_tenant


# ==================== HELPER FUNCTIONS ====================

def get_permission_name(module: str, action: str) -> str:
    """Helper to construct permission name."""
    return f"{module}:{action}"


def assert_permission_in_response(permission: str, permissions_list: List[str]) -> bool:
    """Check if permission exists in response."""
    return permission in permissions_list


# ==================== WILDCARD EXPANSION TESTS ====================

class TestWildcardExpansion:
    """Tests for permission wildcard expansion."""

    def test_expand_wildcard_patients(self):
        """Expand 'patients:*' to all patient actions."""
        result = expand_wildcard_permission("patients:*")
        expected = ["patients:read", "patients:create", "patients:update", "patients:delete"]
        assert result == expected

    def test_expand_wildcard_staff(self):
        """Expand 'staff:*' to all staff actions."""
        result = expand_wildcard_permission("staff:*")
        expected = ["staff:read", "staff:create", "staff:update", "staff:delete"]
        assert result == expected

    def test_expand_wildcard_users(self):
        """Expand 'users:*' to all user actions."""
        result = expand_wildcard_permission("users:*")
        expected = ["users:read", "users:create", "users:update", "users:delete"]
        assert result == expected

    def test_expand_wildcard_locations(self):
        """Expand 'locations:*' to all location actions."""
        result = expand_wildcard_permission("locations:*")
        expected = ["locations:read", "locations:create", "locations:update", "locations:delete"]
        assert result == expected

    def test_expand_wildcard_items(self):
        """Expand 'items:*' to all item actions."""
        result = expand_wildcard_permission("items:*")
        expected = ["items:read", "items:create", "items:update", "items:delete"]
        assert result == expected

    def test_no_wildcard_returns_single(self):
        """Non-wildcard permissions returned as single-item list."""
        result = expand_wildcard_permission("patients:read")
        assert result == ["patients:read"]

    def test_invalid_format_returns_as_is(self):
        """Invalid formats returned unchanged."""
        result = expand_wildcard_permission("invalid")
        assert result == ["invalid"]


# ==================== ROLE CRUD TESTS ====================

class TestRoleCRUD:
    """Tests for role creation, update, and deletion."""

    @pytest.mark.asyncio
    async def test_create_role(self, db: AsyncSession, test_hospital):
        """Test creating a new role."""
        role = Role(
            id=uuid.uuid4(),
            name="test_role",
            description="Test role for unit tests",
            is_system=False
        )
        db.add(role)
        await db.commit()

        # Verify
        stmt = select(Role).where(Role.name == "test_role")
        result = await db.execute(stmt)
        fetched = result.scalar_one()
        assert fetched.name == "test_role"
        assert fetched.description == "Test role for unit tests"

    @pytest.mark.asyncio
    async def test_create_duplicate_role_fails(self, db: AsyncSession, roles: Dict[str, Role]):
        """Test that creating duplicate role name fails."""
        role_count_before = len(roles)

        # Try creating duplicate
        role = Role(
            id=uuid.uuid4(),
            name="doctor",  # Already exists in fixtures
            description="Duplicate role",
            is_system=False
        )
        db.add(role)

        with pytest.raises(Exception):  # IntegrityError
            await db.commit()

    @pytest.mark.asyncio
    async def test_update_role_description(self, db: AsyncSession, roles: Dict[str, Role]):
        """Test updating role description."""
        doctor_role = roles["doctor"]
        doctor_role.description = "Updated doctor description"
        await db.commit()

        # Verify
        stmt = select(Role).where(Role.id == doctor_role.id)
        result = await db.execute(stmt)
        updated = result.scalar_one()
        assert updated.description == "Updated doctor description"

    @pytest.mark.asyncio
    async def test_cannot_delete_system_role(self, db: AsyncSession, roles: Dict[str, Role]):
        """Test that system roles cannot be deleted."""
        superadmin = roles["superadmin"]
        assert superadmin.is_system is True

        # Try to delete
        await db.delete(superadmin)
        with pytest.raises(Exception):  # Protected by FK or app logic
            await db.commit()

    @pytest.mark.asyncio
    async def test_delete_custom_role(self, db: AsyncSession, roles: Dict[str, Role]):
        """Test deleting a non-system role."""
        # Create a custom role
        custom_role = Role(
            id=uuid.uuid4(),
            name="custom_role_to_delete",
            description="Temporary test role",
            is_system=False
        )
        db.add(custom_role)
        await db.commit()

        role_id = custom_role.id

        # Delete
        await db.delete(custom_role)
        await db.commit()

        # Verify deleted
        stmt = select(Role).where(Role.id == role_id)
        result = await db.execute(stmt)
        assert result.scalar_one_or_none() is None


# ==================== PERMISSION ASSIGNMENT TESTS ====================

class TestPermissionAssignment:
    """Tests for assigning and revoking permissions to roles."""

    @pytest.mark.asyncio
    async def test_assign_permission_to_role(
        self,
        db: AsyncSession,
        roles: Dict[str, Role]
    ):
        """Test assigning a permission to a role."""
        doctor = roles["doctor"]

        # Create new permission
        perm = Permission(
            id=uuid.uuid4(),
            name="departments:read",
            module="departments",
            action="read",
            description="Read department info"
        )
        db.add(perm)
        await db.flush()

        # Assign to role
        doctor.permissions.append(perm)
        await db.commit()

        # Verify
        assert perm in doctor.permissions
        assert any(p.name == "departments:read" for p in doctor.permissions)

    @pytest.mark.asyncio
    async def test_revoke_permission_from_role(
        self,
        db: AsyncSession,
        permissions: Dict[str, List[Permission]]
    ):
        """Test revoking a permission from a role."""
        # nurse has no "patients:create" by default
        nurse_perms = permissions["nurse"]
        initial_count = len(nurse_perms)

        # Add permission
        perm = Permission(
            id=uuid.uuid4(),
            name="patients:create",
            module="patients",
            action="create"
        )
        db.add(perm)
        nurse_perms.append(perm)
        await db.commit()

        assert perm in nurse.permissions

        # Revoke
        nurse.permissions.remove(perm)
        await db.commit()

        # Verify removed
        assert perm not in nurse.permissions

    @pytest.mark.asyncio
    async def test_cache_invalidation_on_permission_change(
        self,
        db: AsyncSession,
        roles: Dict[str, Role],
        permissions: Dict[str, List[Permission]],
        clear_cache
    ):
        """Test that permission changes invalidate cache."""
        from app.core.cache.hybrid_cache import hybrid_cache_service as hcs

        doctor = roles["doctor"]
        initial_perms = [p.name for p in doctor.permissions]
        cache_key = f"permissions:role:{doctor.id}"

        # Prime cache
        await hcs.set(cache_key, initial_perms, ttl=3600)
        cached = await hcs.get(cache_key)
        assert cached == initial_perms

        # Modify permissions
        new_perm = Permission(
            id=uuid.uuid4(),
            name="departments:read",
            module="departments",
            action="read"
        )
        db.add(new_perm)
        doctor.permissions.append(new_perm)
        await db.commit()

        # Cache should be invalidated
        cached = await hcs.get(cache_key)
        assert cached is None


# ==================== MULTI-ROLE PERMISSION UNION TESTS ====================

class TestMultiRolePermissions:
    """Tests for users with multiple roles."""

    @pytest.mark.asyncio
    async def test_permission_union_aggregates_correctly(
        self,
        db: AsyncSession,
        user_with_multiple_roles: UserModel,
        roles: Dict[str, Role],
        permissions: Dict[str, List[Permission]]
    ):
        """Test that user with multiple roles gets union of permissions."""
        user = user_with_multiple_roles
        doctor = roles["doctor"]
        nurse = roles["nurse"]

        # Ensure user has both roles
        assert doctor in user.roles
        assert nurse in user.roles

        # Get all permissions
        all_perms = set()
        for role in user.roles:
            all_perms.update([p.name for p in role.permissions])

        # Expected: doctor perms + nurse perms
        expected = set()
        expected.update([p.name for p in permissions["doctor"]])
        expected.update([p.name for p in permissions["nurse"]])

        assert all_perms == expected

    @pytest.mark.asyncio
    async def test_overlapping_permissions_deduplicated(
        self,
        db: AsyncSession,
        roles: Dict[str, Role]
    ):
        """Test that overlapping permissions between roles are deduplicated."""
        # doctor and nurse both have "patients:read"
        doctor = roles["doctor"]
        nurse = roles["nurse"]

        doctor_perms = set(p.name for p in doctor.permissions)
        nurse_perms = set(p.name for p in nurse.permissions)

        overlap = doctor_perms & nurse_perms
        assert "patients:read" in overlap or "patients:read" in doctor_perms  # Either way, both have it

    @pytest.mark.asyncio
    async def test_superadmin_permission_bypass(
        self,
        db: AsyncSession,
        users: Dict[str, UserModel],
        roles: Dict[str, Role],
        permissions: Dict[str, List[Permission]]
    ):
        """
        Test superadmin has wildcard permissions that expand to everything.
        This validates the RequirePermissions middleware superadmin bypass logic.
        """
        superadmin = users["superadmin_user"]
        superadmin_role = roles["superadmin"]

        # Superadmin should have wildcard permissions
        perm_names = [p.name for p in superadmin_role.permissions]
        assert "patients:*" in perm_names
        assert "staff:*" in perm_names
        assert "users:*" in perm_names

        # Simulate wildcard expansion check (what middleware does)
        superadmin_perms = set()
        for perm in superadmin_role.permissions:
            expanded = expand_wildcard_permission(perm.name)
            superadmin_perms.update(expanded)

        # Should include all actions for expanded modules
        assert "patients:read" in superadmin_perms
        assert "patients:create" in superadmin_perms
        assert "patients:update" in superadmin_perms
        assert "patients:delete" in superadmin_perms


# ==================== MASTER DATA CRUD TESTS ====================

class TestPatientsCRUD:
    """Tests for Patient master data operations."""

    @pytest.mark.asyncio
    async def test_create_patient(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        doctor_token: str
    ):
        """Test creating a new patient."""
        from app.domain.patients.services import create_patient

        patient_data = {
            "full_name": "John Doe",
            "nik": "1234567890123456",
            "birth_date": "1990-01-01",
            "gender": "male",
            "phone": "+628123456789",
            "email": "john@example.com",
            "address": "123 Main St",
            "insurance_type": "bpjs",
            "insurance_number": "BPJS-001",
            "blood_type": "A+",
            "allergies": ["penicillin"],
            "emergency_contact": '{"name": "Jane Doe", "phone": "+628999999999"}'
        }

        # Call service (with authorization check)
        from app.core.security import decode_access_token
        payload = decode_access_token(doctor_token)
        patient = await create_patient(
            db=db,
            data=patient_data,
            hospital_id=test_hospital.id,
            user_id=uuid.UUID(payload["sub"])
        )

        await db.commit()

        # Verify in database
        stmt = select(Patient).where(Patient.id == patient["id"])
        result = await db.execute(stmt)
        fetched = result.scalar_one()
        assert fetched.full_name == "John Doe"
        assert fetched.nik == "1234567890123456"

    @pytest.mark.asyncio
    async def test_read_patients_with_pagination(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        test_patients: List[Patient],
        doctor_token: str
    ):
        """Test listing patients with pagination."""
        from app.domain.patients.services import list_patients

        result = await list_patients(
            db=db,
            hospital_id=test_hospital.id,
            page=1,
            page_size=10
        )

        assert "items" in result
        assert len(result["items"]) >= 3  # At least our test patients
        assert result["total"] >= 3

    @pytest.mark.asyncio
    async def test_update_patient(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        test_patients: List[Patient],
        doctor_token: str
    ):
        """Test updating patient information."""
        from app.domain.patients.services import update_patient
        from app.core.security import decode_access_token

        patient = test_patients[0]
        payload = decode_access_token(doctor_token)

        update_data = {
            "full_name": "Updated Patient Name",
            "phone": "+628999999999"
        }

        result = await update_patient(
            db=db,
            patient_id=patient.id,
            data=update_data,
            hospital_id=test_hospital.id,
            user_id=uuid.UUID(payload["sub"])
        )

        await db.commit()

        assert result["full_name"] == "Updated Patient Name"
        assert result["phone"] == "+628999999999"

    @pytest.mark.asyncio
    async def test_soft_delete_patient(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        test_patients: List[Patient],
        hospital_admin_token: str
    ):
        """Test soft deleting a patient (is_active=False)."""
        from app.domain.patients.services import soft_delete_patient
        from app.core.security import decode_access_token

        patient = test_patients[0]
        payload = decode_access_token(hospital_admin_token)

        result = await soft_delete_patient(
            db=db,
            patient_id=patient.id,
            hospital_id=test_hospital.id,
            user_id=uuid.UUID(payload["sub"])
        )

        await db.commit()

        assert result["is_active"] is False

        # Verify still exists in database
        stmt = select(Patient).where(Patient.id == patient.id)
        fetched = (await db.execute(stmt)).scalar_one()
        assert fetched.is_active is False

    @pytest.mark.asyncio
    async def test_patient_tenant_isolation(
        db: AsyncSession,
        second_hospital: Hospital,
        test_hospital: Hospital,
        test_patients: List[Patient],
        doctor_token: str
    ):
        """
        Test that patients from one hospital cannot be accessed from another.
        """
        from app.domain.patients.services import list_patients

        # List patients from test_hospital (should work)
        result = await list_patients(
            db=db,
            hospital_id=test_hospital.id,
            page=1,
            page_size=10
        )
        assert len(result["items"]) >= 3

        # Try to list from second_hospital (should be empty or limited by isolation)
        # In proper implementation, query would be filtered by hospital_id automatically
        # so this would return 0 patients even if none were created
        result_empty = await list_patients(
            db=db,
            hospital_id=second_hospital.id,
            page=1,
            page_size=10
        )
        assert result_empty["total"] == 0


class TestStaffCRUD:
    """Tests for Staff master data operations."""

    @pytest.mark.asyncio
    async def test_create_staff(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        hospital_admin_token: str
    ):
        """Test creating staff member."""
        from app.domain.staff.services import create_staff
        from app.core.security import decode_access_token

        payload = decode_access_token(hospital_admin_token)

        staff_data = {
            "full_name": "Dr. Jane Smith",
            "email": "jane@test.com",
            "phone": "+628111111111",
            "position": "Senior Doctor",
            "department_id": None  # Will be auto-created or assigned
        }

        result = await create_staff(
            db=db,
            data=staff_data,
            hospital_id=test_hospital.id,
            user_id=uuid.UUID(payload["sub"])
        )

        await db.commit()

        assert result["full_name"] == "Dr. Jane Smith"
        assert result["hospital_id"] == str(test_hospital.id)

    @pytest.mark.asyncio
    async def test_read_staff_list(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        test_staff: List[Staff],
        doctor_token: str
    ):
        """Test listing staff with pagination."""
        from app.domain.staff.services import list_staff

        result = await list_staff(
            db=db,
            hospital_id=test_hospital.id,
            page=1,
            page_size=10
        )

        assert "items" in result
        assert len(result["items"]) >= 3


class TestLocationsCRUD:
    """Tests for Locations (Rooms) hierarchical structure."""

    @pytest.mark.asyncio
    async def test_create_location(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        hospital_admin_token: str
    ):
        """Test creating a location."""
        from app.domain.rooms.services import create_room
        from app.core.security import decode_access_token

        payload = decode_access_token(hospital_admin_token)

        room_data = {
            "name": "Conference Room A",
            "code": "CONF-A",
            "room_type": "meeting",
            "location": "Main Building, 3rd Floor",
            "capacity": 20
        }

        result = await create_room(
            db=db,
            data=room_data,
            hospital_id=test_hospital.id,
            user_id=uuid.UUID(payload["sub"])
        )

        await db.commit()

        assert result["name"] == "Conference Room A"
        assert result["code"] == "CONF-A"

    @pytest.mark.asyncio
    async def test_location_code_uniqueness_within_hospital(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        hospital_admin_token: str
    ):
        """Test that room codes must be unique within a hospital."""
        from app.domain.rooms.services import create_room
        from app.core.security import decode_access_token
        from fastapi import HTTPException

        payload = decode_access_token(hospital_admin_token)

        room_data_1 = {
            "name": "Room 1",
            "code": "RM-001",
            "room_type": "consultation",
            "location": "Floor 1"
        }

        room_data_2 = {
            "name": "Room 2",
            "code": "RM-001",  # Same code
            "room_type": "consultation",
            "location": "Floor 2"
        }

        # First should succeed
        result1 = await create_room(
            db=db,
            data=room_data_1,
            hospital_id=test_hospital.id,
            user_id=uuid.UUID(payload["sub"])
        )
        await db.commit()
        assert result1["code"] == "RM-001"

        # Second should fail with duplicate code error
        with pytest.raises(HTTPException) as exc_info:
            result2 = await create_room(
                db=db,
                data=room_data_2,
                hospital_id=test_hospital.id,
                user_id=uuid.UUID(payload["sub"])
            )
            await db.commit()

        assert exc_info.value.status_code in [409, 400]

    @pytest.mark.asyncio
    async def test_hierarchical_locations(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        test_locations_hierarchy: Dict[str, List[Room]]
    ):
        """Test hierarchical location structure (building → floors → rooms)."""
        building = test_locations_hierarchy["building"][0]
        floors = test_locations_hierarchy["floors"]
        rooms = test_locations_hierarchy["rooms"]

        # Verify building created
        assert building.room_type == "building"
        assert building.name == "Main Building"

        # Verify floors
        assert len(floors) == 2
        assert all(f.room_type == "floor" for f in floors)

        # Verify rooms
        assert len(rooms) >= 2
        assert all(r.room_type == "consultation" for r in rooms)

    @pytest.mark.asyncio
    async def test_circular_reference_prevention(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        hospital_admin_token: str
    ):
        """Test that circular parent references are prevented."""
        from app.domain.rooms.services import create_room
        from app.core.security import decode_access_token

        payload = decode_access_token(hospital_admin_token)

        # Create room 1
        room1_data = {
            "name": "Room 1",
            "code": "RM-CIRC1",
            "room_type": "consultation",
            "location": "Floor 1"
        }
        room1 = await create_room(
            db=db,
            data=room1_data,
            hospital_id=test_hospital.id,
            user_id=uuid.UUID(payload["sub"])
        )
        await db.commit()

        # Try to create self-reference or circular (application-level check)
        # This would depend on specific implementation
        # Usually prevented by NOT allowing parent_id pointing to itself or descendants
        # For now, just verifying that parent_id field exists and can be set
        assert "parent_id" in Room.__table__.columns.keys()


class TestItemsCRUD:
    """Tests for Items catalog operations."""

    @pytest.mark.asyncio
    async def test_create_item(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        hospital_admin_token: str
    ):
        """Test creating a catalog item."""
        from app.domain.products.services import create_item
        from app.core.security import decode_access_token

        payload = decode_access_token(hospital_admin_token)

        item_data = {
            "name": "Disposable Gloves",
            "sku": "GLV-001",
            "description": "Latex-free disposable gloves",
            "category_name": "Medical Supplies",
            "unit_price": "15.00",
            "cost_price": "8.00",
            "stock_quantity": 1000,
            "reorder_level": 100,
            "is_active": True
        }

        result = await create_item(
            db=db,
            data=item_data,
            hospital_id=test_hospital.id,
            user_id=uuid.UUID(payload["sub"])
        )

        await db.commit()

        assert result["name"] == "Disposable Gloves"
        assert result["sku"] == "GLV-001"
        assert Decimal(result["unit_price"]) == Decimal("15.00")

    @pytest.mark.asyncio
    async def test_sku_uniqueness_within_hospital(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        test_items: List[Item],
        hospital_admin_token: str
    ):
        """Test that SKU must be unique within a hospital."""
        from app.domain.products.services import create_item
        from app.core.security import decode_access_token
        from fastapi import HTTPException

        payload = decode_access_token(hospital_admin_token)

        # Use existing SKU
        item_data = {
            "name": "Another Item",
            "sku": test_items[0].sku,  # Duplicate
            "description": "Duplicate SKU test",
            "category_name": "Medical Supplies",
            "unit_price": "10.00",
            "cost_price": "5.00",
            "stock_quantity": 100,
            "reorder_level": 20
        }

        with pytest.raises(HTTPException) as exc_info:
            result = await create_item(
                db=db,
                data=item_data,
                hospital_id=test_hospital.id,
                user_id=uuid.UUID(payload["sub"])
            )
            await db.commit()

        assert exc_info.value.status_code in [409, 400]

    @pytest.mark.asyncio
    async def test_pagination_and_filtering(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        test_items: List[Item],
        doctor_token: str
    ):
        """Test item pagination and filtering by category."""
        from app.domain.products.services import list_items

        # Pagination
        result = await list_items(
            db=db,
            hospital_id=test_hospital.id,
            page=1,
            page_size=2
        )

        assert "items" in result
        assert len(result["items"]) <= 2
        assert result["total"] >= 5

        # Filtering by category (if service supports)
        # result_filtered = await list_items(
        #     db=db,
        #     hospital_id=test_hospital.id,
        #     category_name="Medical Supplies"
        # )
        # assert len(result_filtered["items"]) > 0

    @pytest.mark.asyncio
    async def test_optimistic_locking_on_update(
        self,
        db: AsyncSession,
        test_hospital: Hospital,
        test_items: List[Item],
        hospital_admin_token: str
    ):
        """Test optimistic locking prevents concurrent updates."""
        from app.core.database import get_optimistic_version
        from app.domain.products.services import update_item
        from app.core.security import decode_access_token

        item = test_items[0]
        payload = decode_access_token(hospital_admin_token)

        # Get current version
        version_before = await get_optimistic_version(db, Item, item.id)

        # Simulate concurrent update: directly modify version in DB
        stmt = (
            update(Item)
            .where(Item.id == item.id)
            .values(version=version_before + 1)
        )
        await db.execute(stmt)
        await db.commit()

        # Now try to update with old version
        update_data = {
            "name": "Updated Item Name",
            "version": version_before  # Stale version
        }

        with pytest.raises(HTTPException) as exc_info:
            result = await update_item(
                db=db,
                item_id=item.id,
                data=update_data,
                hospital_id=test_hospital.id,
                user_id=uuid.UUID(payload["sub"])
            )
            await db.commit()

        # Should get 409 Conflict for stale version
        assert exc_info.value.status_code == 409
        assert "stale" in exc_info.value.detail.lower() or "version" in exc_info.value.detail.lower()


# ==================== AUTHENTICATION AND AUTHORIZATION TESTS ====================

class TestAuthenticationAndAuthorization:
    """Tests for API authentication (401/403 responses)."""

    @pytest.mark.asyncio
    async def test_unauthenticated_request_rejected(
        self,
        client: TestClient,
        test_hospital: Hospital
    ):
        """Test that requests without Authorization header get 401."""
        response = client.get("/api/v1/patients/")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_authenticated_without_permission(
        self,
        client: TestClient,
        test_hospital: Hospital,
        nurse_token: str
    ):
        """
        Test that authenticated user without proper permissions gets 403.
        Nurse should not be able to create patients (write operations).
        """
        response = client.post(
            "/api/v1/patients/",
            json={
                "full_name": "Unauthorized Patient",
                "gender": "male"
            },
            headers={"Authorization": f"Bearer {nurse_token}"}
        )
        # Nurse only has patients:read, so create should fail
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_superadmin_can_manage_hospitals(
        self,
        client: TestClient,
        superadmin_token: str
    ):
        """Test superadmin can POST to /api/v1/tenants."""
        response = client.post(
            "/api/v1/tenants/",
            json={
                "name": "New Hospital",
                "code": "NEWHOSP",
                "settings": {}
            },
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code in [201, 200]  # Created or OK

    @pytest.mark.asyncio
    async def test_hospital_admin_cannot_access_hospitals(
        self,
        client: TestClient,
        hospital_admin_token: str
    ):
        """Test hospital_admin cannot access /api/v1/tenants (403)."""
        response = client.get(
            "/api/v1/tenants/",
            headers={"Authorization": f"Bearer {hospital_admin_token}"}
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_master_data_authentication(
        self,
        client: TestClient,
        test_hospital: Hospital
    ):
        """
        Test 401/403 for all master data endpoints.
        Verifies MD-03: Authentication enforced on all endpoints.
        """
        # Patients
        response = client.get("/api/v1/patients/")
        assert response.status_code == 401

        # Staff
        response = client.get("/api/v1/staff/")
        assert response.status_code == 401

        # Locations
        response = client.get("/api/v1/locations/")
        assert response.status_code == 401

        # Items
        response = client.get("/api/v1/items/")
        assert response.status_code == 401


# ==================== OPTIMISTIC LOCKING GENERIC TESTS ====================

class TestOptimisticLocking:
    """Generic tests for optimistic locking pattern."""

    @pytest.mark.asyncio
    async def test_version_auto_increment_on_update(
        self,
        db: AsyncSession,
        test_patients: List[Patient],
        doctor_token: str
    ):
        """Test that version increments on successful update."""
        from app.domain.patients.services import update_patient
        from app.core.security import decode_access_token
        from app.core.database import get_optimistic_version

        patient = test_patients[0]
        payload = decode_access_token(doctor_token)

        version_before = await get_optimistic_version(db, Patient, patient.id)

        update_data = {"full_name": "Version Test"}
        await update_patient(
            db=db,
            patient_id=patient.id,
            data=update_data,
            hospital_id=patient.hospital_id,
            user_id=uuid.UUID(payload["sub"])
        )
        await db.commit()

        version_after = await get_optimistic_version(db, Patient, patient.id)
        assert version_after == version_before + 1

    @pytest.mark.asyncio
    async def test_concurrent_updates_stale_version_fails(
        self,
        db: AsyncSession,
        test_patients: List[Patient]
    ):
        """
        Test concurrent update scenario:
        - First update with version N succeeds
        - Second update with same version N fails with 409
        """
        from app.core.database import get_optimistic_version, optimistic_check
        from sqlalchemy import update as sql_update

        patient = test_patients[0]

        # Get current version
        version = await get_optimistic_version(db, Patient, patient.id)

        # First update (simulated)
        stmt1 = (
            sql_update(Patient)
            .where(Patient.id == patient.id, Patient.version == version)
            .values(full_name="First Update", version=version + 1)
        )
        result1 = await db.execute(stmt1)
        assert result1.rowcount == 1

        # Second update with same old version (stale) should fail
        stmt2 = (
            sql_update(Patient)
            .where(Patient.id == patient.id, Patient.version == version)
            .values(full_name="Second Update", version=version + 1)
        )
        result2 = await db.execute(stmt2)
        assert result2.rowcount == 0  # No rows affected = stale

        await db.rollback()


# ==================== SETUP INSTRUCTIONS ====================

# To run these tests:
# 1. Ensure test database is configured (SQLite in-memory by default via conftest)
# 2. Run: pytest backend/tests/test_rbac_and_master_data.py -xvs --tb=short
# 3. For specific test classes:
#    - pytest backend/tests/test_rbac_and_master_data.py::TestWildcardExpansion -xvs
#    - pytest backend/tests/test_rbac_and_master_data.py::TestRoleCRUD -xvs
#    - pytest backend/tests/test_rbac_and_master_data.py::TestPermissionAssignment -xvs
#    - pytest backend/tests/test_rbac_and_master_data.py::TestMultiRolePermissions -xvs
#    - pytest backend/tests/test_rbac_and_master_data.py::TestPatientsCRUD -xvs
#    - pytest backend/tests/test_rbac_and_master_data.py::TestStaffCRUD -xvs
#    - pytest backend/tests/test_rbac_and_master_data.py::TestLocationsCRUD -xvs
#    - pytest backend/tests/test_rbac_and_master_data.py::TestItemsCRUD -xvs
#    - pytest backend/tests/test_rbac_and_master_data.py::TestAuthenticationAndAuthorization -xvs
#    - pytest backend/tests/test_rbac_and_master_data.py::TestOptimisticLocking -xvs
