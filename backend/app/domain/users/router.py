import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import ForbiddenException, EntityNotFoundException
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.rbac.models import Role as RoleModel
from app.domain.users import schemas
from app.domain.users.models import User as UserModel
from app.domain.users.services import users_service
from app.domain.users.validations import validate_role_assignment

router = APIRouter()


async def verify_hospital_access(
    target_user_id: str,
    current_user: UserModel,
    db: AsyncSession,
) -> None:
    """
    Verify that the current user has access to the target user.
    Superadmins have full access. Non-superadmins can only access users from
    their own hospital and cannot modify superadmin accounts.
    """
    current_role_names = [r.name for r in current_user.roles]
    if "superadmin" in current_role_names:
        return

    stmt = (
        select(UserModel.hospital_id, UserModel.roles)
        .where(UserModel.id == target_user_id)
        .options(joinedload(UserModel.roles))
    )
    result = await db.execute(stmt)
    target = result.scalar_one_or_none()

    if target is None:
        raise EntityNotFoundException(entity_name="User", entity_id=target_user_id)

    target_hospital_id, target_roles = target.hospital_id, target.roles

    if target_hospital_id != current_user.hospital_id:
        raise ForbiddenException(detail="Cannot access users from another hospital")

    target_role_names = [r.name for r in target_roles]
    if "superadmin" in target_role_names:
        raise ForbiddenException(detail="Cannot modify superadmin accounts")

@router.post("/", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["users:users:create"]))])
async def create_user(
    user_in: schemas.UserCreate,
    current_user: UserModel = Depends(get_current_user)
):
    """Create a new user."""
    # Non-superadmins can only create users for their own hospital
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    # Validate role assignment if role_names are explicitly provided
    if user_in.role_names is not None:
        current_role_names = [r.name for r in current_user.roles]
        validate_role_assignment(current_role_names, user_in.role_names)

    effective_hospital_id = None
    if is_superadmin:
        effective_hospital_id = str(user_in.hospital_id) if user_in.hospital_id else None
    else:
        if user_in.hospital_id and str(user_in.hospital_id) != str(current_user.hospital_id):
            raise ForbiddenException(detail="Cannot create user for another hospital")
        effective_hospital_id = str(current_user.hospital_id) if current_user.hospital_id else None

    return await users_service.create_user(
        email=user_in.email,
        name=user_in.full_name,
        hospital_id=effective_hospital_id,
        is_active=user_in.is_active
    )

@router.get("/me", response_model=schemas.UserResponse)
async def read_user_me(
    current_user: UserModel = Depends(get_current_user)
):
    """Get current user details."""
    return await users_service.get_user(user_id=str(current_user.id))

@router.get("/", response_model=List[schemas.UserResponse], dependencies=[Depends(RequirePermissions(["users:users:read"]))])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    hospital_id: Optional[uuid.UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """List all users."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    exclude_superadmin = False

    if is_superadmin:
        effective_hospital_id = str(hospital_id) if hospital_id else None
        exclude_superadmin = False
    else:
        # Non-superadmin cannot query other hospitals
        if hospital_id and hospital_id != current_user.hospital_id:
            raise ForbiddenException(detail="Cannot access data for another hospital")
        effective_hospital_id = str(current_user.hospital_id) if current_user.hospital_id else None
        exclude_superadmin = True

    return await users_service.list_users(
        skip=skip,
        limit=limit,
        hospital_id=effective_hospital_id,
        exclude_superadmin=exclude_superadmin
    )

@router.get("/export", dependencies=[Depends(RequirePermissions(["users:users:read"]))])
async def export_users(
    hospital_id: Optional[uuid.UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Export all users as CSV."""
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    effective_hospital_id = None
    exclude_superadmin = False

    if is_superadmin:
        effective_hospital_id = str(hospital_id) if hospital_id else None
        exclude_superadmin = False
    else:
        # Non-superadmin cannot query other hospitals
        if hospital_id and hospital_id != current_user.hospital_id:
            raise ForbiddenException(detail="Cannot access data for another hospital")
        effective_hospital_id = str(current_user.hospital_id) if current_user.hospital_id else None
        exclude_superadmin = True

    csv_content = await users_service.export_users_csv(
        hospital_id=effective_hospital_id,
        exclude_superadmin=exclude_superadmin
    )

    from fastapi.responses import StreamingResponse
    import io

    return StreamingResponse(
        io.StringIO(csv_content),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=users.csv"}
    )

@router.get("/{user_id}", response_model=schemas.UserResponse, dependencies=[Depends(RequirePermissions(["users:users:read"]))])
async def get_user_by_id(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Get a specific user by ID."""
    await verify_hospital_access(str(user_id), current_user, db)
    return await users_service.get_user(user_id=str(user_id))

@router.get("/{user_id}/activity-logs", response_model=List[schemas.ActivityLogResponse], dependencies=[Depends(RequirePermissions(["users:users:read"]))])
async def get_user_activity_logs(
    user_id: uuid.UUID,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Get activity logs for a specific user."""
    await verify_hospital_access(str(user_id), current_user, db)
    return await users_service.get_user_activity_logs(user_id=str(user_id), skip=skip, limit=limit)

@router.get("/{user_id}/permissions", response_model=schemas.UserPermissionsResponse, dependencies=[Depends(RequirePermissions(["users:users:read"]))])
async def get_user_permissions(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Get permissions for a specific user."""
    await verify_hospital_access(str(user_id), current_user, db)
    return await users_service.get_user_permissions(user_id=str(user_id))

@router.post("/{user_id}/reset-password", response_model=schemas.PasswordResetResponse, dependencies=[Depends(RequirePermissions(["users:users:update"]))])
async def reset_user_password(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Reset user password by admin."""
    await verify_hospital_access(str(user_id), current_user, db)
    return await users_service.reset_user_password(user_id=str(user_id))

@router.patch("/{user_id}", response_model=schemas.UserResponse, dependencies=[Depends(RequirePermissions(["users:users:update"]))])
async def update_user(
    user_id: uuid.UUID,
    user_in: schemas.UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Update a specific user."""
    await verify_hospital_access(str(user_id), current_user, db)

    update_data = user_in.model_dump(exclude_unset=True)

    # Validate role assignment if role_names are being updated
    role_names = update_data.pop("role_names", None)
    if role_names is not None:
        current_role_names = [r.name for r in current_user.roles]
        validate_role_assignment(current_role_names, role_names)

    if "password" in update_data:
        from app.core.security import get_password_hash
        update_data["hashed_password"] = get_password_hash(update_data.pop("password"))

    await users_service.update_user(user_id=str(user_id), update_data=update_data)

    if role_names is not None:
        await users_service.replace_user_roles_by_names(user_id=str(user_id), role_names=role_names)

    return await users_service.get_user(user_id=str(user_id))

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["users:users:delete"]))])
async def delete_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Delete a specific user."""
    await verify_hospital_access(str(user_id), current_user, db)
    await users_service.delete_user(user_id=str(user_id))


# ==================== USER ROLES ====================

@router.get("/{user_id}/roles", dependencies=[Depends(RequirePermissions(["users:users:read", "roles:roles:read"]))])
async def get_user_roles(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Get all roles assigned to a specific user."""
    await verify_hospital_access(str(user_id), current_user, db)
    return await users_service.get_user_roles(user_id=str(user_id))


@router.post("/{user_id}/roles", response_model=schemas.UserRolesResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RequirePermissions(["users:users:update"]))])
async def assign_roles_to_user(
    user_id: uuid.UUID,
    role_assignment: schemas.UserRoleAssignment,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Assign roles to a user."""
    await verify_hospital_access(str(user_id), current_user, db)

    # Validate role assignment: non-superadmins cannot assign superadmin role
    current_role_names = [r.name for r in current_user.roles]

    # Need to fetch the role names to validate
    role_ids_str = [str(r) for r in role_assignment.role_ids]
    stmt = select(RoleModel.name).where(RoleModel.id.in_(role_ids_str))
    result = await db.execute(stmt)
    role_names = [row[0] for row in result.fetchall()]

    validate_role_assignment(current_role_names, role_names)

    return await users_service.assign_roles_to_user(
        user_id=str(user_id),
        role_ids=[str(r) for r in role_assignment.role_ids]
    )


@router.delete("/{user_id}/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["users:users:update"]))])
async def remove_role_from_user(
    user_id: uuid.UUID,
    role_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Remove a specific role from a user."""
    await verify_hospital_access(str(user_id), current_user, db)

    # Non-superadmins cannot remove superadmin role
    current_role_names = [r.name for r in current_user.roles]
    is_superadmin = "superadmin" in current_role_names

    if not is_superadmin:
        # Check if the role being removed is superadmin
        stmt = select(RoleModel.name).where(RoleModel.id == str(role_id))
        result = await db.execute(stmt)
        role_name = result.scalar_one_or_none()
        if role_name == "superadmin":
            raise ForbiddenException(detail="Cannot remove superadmin role")

    await users_service.remove_role_from_user(user_id=str(user_id), role_id=str(role_id))


# ==================== PRODUCT LICENSES ====================

@router.post("/{user_id}/licenses", status_code=status.HTTP_200_OK, dependencies=[Depends(RequirePermissions(["users:users:update"]))])
async def assign_product_license(
    user_id: uuid.UUID,
    license_data: dict,  # Expected: {"product_id": uuid.UUID}
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Assign a product license to a user.
    Checks seat availability based on the hospital's subscription plan.
    Returns HTTP 429 if seat limit exceeded.
    """
    await verify_hospital_access(str(user_id), current_user, db)

    product_id = license_data.get("product_id")
    if not product_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="product_id is required"
        )

    # Current user's hospital_id determines which subscription to check
    hospital_id = str(current_user.hospital_id)

    result = await users_service.assign_product_license(
        user_id=str(user_id),
        product_id=str(product_id),
        hospital_id=hospital_id,
        assigned_by=str(current_user.id)
    )

    if result["success"]:
        return result
    else:
        status_code = status.HTTP_400_BAD_REQUEST
        if "limit_exceeded" in result["message"]:
            status_code = status.HTTP_429_TOO_MANY_REQUESTS
        elif "no_subscription" in result["message"]:
            status_code = status.HTTP_402_PAYMENT_REQUIRED

        raise HTTPException(status_code=status_code, detail=result["message"])


@router.delete("/{user_id}/licenses/{product_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(RequirePermissions(["users:users:update"]))])
async def remove_product_license(
    user_id: uuid.UUID,
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Remove a product license from a user.
    """
    await verify_hospital_access(str(user_id), current_user, db)

    success = await users_service.remove_product_license(
        user_id=str(user_id),
        product_id=str(product_id)
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="License assignment not found or could not be removed"
        )

    return None


@router.get("/{user_id}/licenses", response_model=List[dict], dependencies=[Depends(RequirePermissions(["users:users:read"]))])
async def get_user_licenses(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get all product licenses assigned to a user.
    """
    await verify_hospital_access(str(user_id), current_user, db)

    licenses = await users_service.get_user_licenses(user_id=str(user_id))
    return licenses


@router.get("/licenses/hospital/{hospital_id}", response_model=List[dict], dependencies=[Depends(RequirePermissions(["users:users:read"]))])
async def get_hospital_licenses(
    hospital_id: uuid.UUID,
    product_id: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get all user licenses for a hospital (admin view).
    Optionally filter by product_id.
    """
    current_role_names = [r.name for r in current_user.roles]
    if "superadmin" not in current_role_names and str(current_user.hospital_id) != str(hospital_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Can only view licenses for your own hospital"
        )

    licenses = await users_service.get_hospital_product_licenses(
        hospital_id=str(hospital_id),
        product_id=product_id
    )

    # Apply pagination (simple slice)
    paginated = licenses[skip:skip+limit]
    return paginated
