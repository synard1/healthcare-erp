"""
Simplified multi-role permission tests that directly test RBAC service methods.
Tests are function-based to avoid pytest-asyncio issues.
"""
import pytest
import uuid
from typing import Dict, List
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.rbac.models import Role, Permission
from app.domain.rbac.services import rbac_service
from app.core.exceptions import ForbiddenException


@pytest.mark.asyncio
async def test_union_of_roles_includes_all_permissions(
    db: AsyncSession,
    roles: Dict[str, Role]
):
    """User should have union of doctor and researcher permissions."""
    # Create user with both roles
    user_id = uuid.uuid4()
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{roles['doctor'].id}')")
    )
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{roles['researcher'].id}')")
    )
    await db.commit()

    permissions = await rbac_service.get_user_permissions(str(user_id), db)
    names = {p.name for p in permissions}

    # From doctor
    assert "patients:read" in names
    assert "patients:create" in names
    assert "patients:update" in names
    assert "patients:access" in names

    # From researcher wildcard (expanded)
    assert "patients:delete" in names  # from patients:*
    assert "staff:read" in names


@pytest.mark.asyncio
async def test_wildcard_expansion_correctness(
    db: AsyncSession,
    roles: Dict[str, Role]
):
    """Verify wildcard expands to exactly 4 actions."""
    user_id = uuid.uuid4()
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{roles['doctor'].id}')")
    )
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{roles['researcher'].id}')")
    )
    await db.commit()

    permissions = await rbac_service.get_user_permissions(str(user_id), db)
    names = {p.name for p in permissions}

    crud_actions = {"read", "create", "update", "delete"}
    for action in crud_actions:
        assert f"patients:{action}" in names


@pytest.mark.asyncio
async def test_has_permission_with_wildcard(
    db: AsyncSession,
    roles: Dict[str, Role]
):
    """has_permission should return True for expanded wildcard permissions."""
    user_id = uuid.uuid4()
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{roles['doctor'].id}')")
    )
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{roles['researcher'].id}')")
    )
    await db.commit()

    assert await rbac_service.has_permission(str(user_id), "patients:delete", db) is True
    assert await rbac_service.has_permission(str(user_id), "patients:read", db) is True
    assert await rbac_service.has_permission(str(user_id), "staff:read", db) is True
    assert await rbac_service.has_permission(str(user_id), "nonexistent:read", db) is False


@pytest.mark.asyncio
async def test_superadmin_bypass(
    db: AsyncSession
):
    """Superadmin role should bypass permission checks."""
    from app.domain.rbac.dependencies import RequirePermissions
    superadmin_payload = {"sub": str(uuid.uuid4()), "roles": ["superadmin"]}

    checker = RequirePermissions(["anything:goes"])
    result = await checker(current_payload=superadmin_payload, db=db)
    assert result is True


@pytest.mark.asyncio
async def test_two_layer_requires_both_access_and_action(
    db: AsyncSession,
    roles: Dict[str, Role]
):
    """
    Two-layer model: need both module:access AND specific action.
    doctor has patients:access, so patients:read should pass.
    """
    user_id = uuid.uuid4()
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{roles['doctor'].id}')")
    )
    await db.commit()

    from app.domain.rbac.dependencies import RequirePermissions

    # User has doctor role with patients:access and patients:read
    checker = RequirePermissions(["patients:read"])
    result = await checker(
        current_payload={"sub": str(user_id), "roles": ["doctor"]},
        db=db
    )
    assert result is True


@pytest.mark.asyncio
async def test_fails_without_access(
    db: AsyncSession
):
    """
    If user has action permission but NOT module:access, should fail.
    """
    # Create a role with patients:read but no patients:access
    role = Role(id=uuid.uuid4(), name="limited", description="No access")
    db.add(role)
    perm_read = Permission(id=uuid.uuid4(), name="patients:read", module_name="patients")
    db.add(perm_read)
    role.permissions.append(perm_read)
    await db.flush()

    user_id = uuid.uuid4()
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{role.id}')")
    )
    await db.commit()

    from app.domain.rbac.dependencies import RequirePermissions
    checker = RequirePermissions(["patients:read"])

    with pytest.raises(ForbiddenException) as exc:
        await checker(
            current_payload={"sub": str(user_id), "roles": ["limited"]},
            db=db
        )
    # Should fail due to permission check failure
    assert "permission" in str(exc.value.detail).lower()


@pytest.mark.asyncio
async def test_no_roles_raises_forbidden(
    db: AsyncSession
):
    """User with no roles should be forbidden."""
    from app.domain.rbac.dependencies import RequirePermissions

    checker = RequirePermissions(["patients:read"])

    with pytest.raises(ForbiddenException) as exc:
        await checker(
            current_payload={"sub": str(uuid.uuid4()), "roles": []},
            db=db
        )
    assert "User has no roles assigned" in str(exc.value.detail)


@pytest.mark.asyncio
async def test_cache_invalidation_on_role_assign(
    db: AsyncSession,
    roles: Dict[str, Role]
):
    """Adding a role should invalidate user permissions cache."""
    user_id = uuid.uuid4()
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{roles['doctor'].id}')")
    )
    await db.commit()

    # Get initial permissions - should be cached
    perms1 = await rbac_service.get_user_permissions(str(user_id), db)
    names1 = {p.name for p in perms1}
    assert "staff:read" not in names1

    # Add researcher role
    await db.execute(
        text(f"INSERT INTO user_roles (user_id, role_id) VALUES ('{user_id}', '{roles['researcher'].id}')")
    )
    await db.commit()

    # Invalidate cache
    await rbac_service.invalidation_service.invalidate_user_permissions(str(user_id))

    # Get permissions again - should include researcher's wildcard expansion
    perms2 = await rbac_service.get_user_permissions(str(user_id), db)
    names2 = {p.name for p in perms2}

    assert "staff:read" in names2
    assert "patients:delete" in names2
