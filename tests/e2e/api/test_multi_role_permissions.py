"""
Multi-role permission tests using conftest fixtures.

Tests cover:
- Permission union from multiple roles
- Wildcard expansion (patients:* -> all CRUD)
- Two-layer enforcement (module:access + specific action)
- Superadmin bypass
- No roles raises Forbidden
- Cache invalidation on role changes
"""
import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.domain.rbac.dependencies import RequirePermissions
from app.domain.rbac.services import rbac_service
from app.domain.users.models import User as UserModel
from app.core.exceptions import ForbiddenException


@pytest.mark.asyncio
async def test_union_of_roles(
    db: AsyncSession,
    roles: dict,
    permissions: dict,
    test_hospital: object
):
    """Test that user with doctor+nurse gets union of all permissions."""
    from app.domain.users.services import get_password_hash

    user_id = uuid.uuid4()
    user = UserModel(
        id=user_id,
        email="multi@test.com",
        full_name="Multi User",
        password_hash=get_password_hash("Pass123!"),
        hospital_id=test_hospital.id,
        is_active=True
    )
    user.roles.append(roles["doctor"])
    user.roles.append(roles["nurse"])
    db.add(user)
    await db.commit()

    user_perms = await rbac_service.get_user_permissions(str(user_id), db)
    names = {p.name for p in user_perms}

    # Union of doctor (with access) and nurse (without access)
    assert "patients:access" in names  # from doctor
    assert "patients:read" in names
    assert "patients:create" in names
    assert "patients:update" in names
    assert "staff:read" in names


@pytest.mark.asyncio
async def test_wildcard_expansion(
    db: AsyncSession,
    roles: dict,
    permissions: dict,
    test_hospital: object
):
    """Test that researcher's patients:* expands to all 4 CRUD actions."""
    from app.domain.users.services import get_password_hash

    user_id = uuid.uuid4()
    user = UserModel(
        id=user_id,
        email="researcher@test.com",
        full_name="Researcher",
        password_hash=get_password_hash("Pass123!"),
        hospital_id=test_hospital.id,
        is_active=True
    )
    user.roles.append(roles["researcher"])
    db.add(user)
    await db.commit()

    perms = await rbac_service.get_user_permissions(str(user_id), db)
    names = {p.name for p in perms}

    assert "patients:read" in names
    assert "patients:create" in names
    assert "patients:update" in names
    assert "patients:delete" in names  # from wildcard
    assert "staff:read" in names


@pytest.mark.asyncio
async def test_two_layer_enforcement_with_access(
    db: AsyncSession,
    doctor_user: UserModel,
    roles: dict
):
    """
    Two-layer model: need both module:access AND specific action.
    doctor has patients:access and patients:read.
    """
    checker = RequirePermissions(["patients:read"])
    result = await checker(
        current_payload={"sub": str(doctor_user.id), "roles": ["doctor"]},
        db=db
    )
    assert result is True


@pytest.mark.asyncio
async def test_two_layer_enforcement_fails_without_access(
    db: AsyncSession,
    test_hospital: object
):
    """
    User with patients:read but NOT patients:access should fail.
    """
    from app.domain.users.services import get_password_hash

    # Create a role with only read, no access
    role = Role(id=uuid.uuid4(), name="reader_only", description="Read only")
    db.add(role)
    perm_read = Permission(id=uuid.uuid4(), name="patients:read", module="patients", action="read")
    db.add(perm_read)
    role.permissions.append(perm_read)
    await db.flush()

    user_id = uuid.uuid4()
    user = UserModel(
        id=user_id,
        email="reader@test.com",
        full_name="Reader",
        password_hash=get_password_hash("Pass123!"),
        hospital_id=test_hospital.id,
        is_active=True
    )
    user.roles.append(role)
    db.add(user)
    await db.commit()

    checker = RequirePermissions(["patients:read"])
    with pytest.raises(ForbiddenException) as exc:
        await checker(
            current_payload={"sub": str(user_id), "roles": ["reader_only"]},
            db=db
        )
    assert "Missing required permissions" in str(exc.value.detail)


@pytest.mark.asyncio
async def test_superadmin_bypass(
    db: AsyncSession,
    superadmin_user: UserModel
):
    """Superadmin bypasses all permission checks."""
    checker = RequirePermissions(["impossible:permission"])
    result = await checker(
        current_payload={"sub": str(superadmin_user.id), "roles": ["superadmin"]},
        db=db
    )
    assert result is True


@pytest.mark.asyncio
async def test_no_roles_raises_forbidden(
    db: AsyncSession
):
    """User with no roles gets ForbiddenException."""
    checker = RequirePermissions(["any:permission"])
    with pytest.raises(ForbiddenException) as exc:
        await checker(
            current_payload={"sub": str(uuid.uuid4()), "roles": []},
            db=db
        )
    assert "User has no roles assigned" in str(exc.value.detail)


@pytest.mark.asyncio
async def test_cache_invalidation_on_role_change(
    db: AsyncSession,
    doctor_user: UserModel,
    roles: dict
):
    """Adding a role should invalidate cache and reflect new permissions."""
    # First, get permissions (should be cached)
    perms1 = await rbac_service.get_user_permissions(str(doctor_user.id), db)
    names1 = {p.name for p in perms1}

    # Ensure researcher role exists
    result = await db.execute(select(Role).where(Role.name == "researcher"))
    researcher = result.scalar_one_or_none()
    if not researcher:
        pytest.skip("Researcher role not available")

    # Add researcher role to doctor_user
    doctor_user.roles.append(researcher)
    await db.commit()

    # Invalidate cache
    await rbac_service.invalidation_service.invalidate_user_permissions(str(doctor_user.id))

    # Get permissions again
    perms2 = await rbac_service.get_user_permissions(str(doctor_user.id), db)
    names2 = {p.name for p in perms2}

    # Should now have wildcard expansions
    assert "staff:read" in names2  # from researcher
    assert "patients:delete" in names2  # from patients:*
    assert "patients:access" in names2  # from doctor (still there)
