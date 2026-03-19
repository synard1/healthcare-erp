"""
User fixtures and helper functions for testing.

Provides:
- USER_FIXTURES: Pre-configured user definitions
- create_test_users(): Helper to seed users into database with role assignments
"""
import uuid
from typing import Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.users.models import User as UserModel
from app.domain.users.services import get_password_hash


# Predefined user configurations for tests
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


async def create_test_users(
    db: AsyncSession,
    hospital_id: uuid.UUID,
    role_map: Dict[str, "Role"
] = None, user_data: Optional[Dict] = None) -> Dict[str, UserModel]:
    """
    Create test users and assign roles.

    Args:
        db: AsyncSession database connection
        hospital_id: UUID of the hospital to associate users with
        role_map: Optional dict mapping role names to Role objects.
                 If None, roles will be fetched from database.
        user_data: Optional custom user fixtures dict. If None, uses USER_FIXTURES.

    Returns:
        Dict mapping user keys to UserModel objects
    """
    if user_data is None:
        user_data = USER_FIXTURES

    created_users = {}

    for user_key, user_def in user_data.items():
        user = UserModel(
            id=uuid.uuid4(),
            email=user_def["email"],
            full_name=user_def["full_name"],
            password_hash=get_password_hash(user_def["password"]),
            hospital_id=hospital_id,
            is_active=user_def["is_active"]
        )
        db.add(user)
        await db.flush()

        # Assign roles
        if role_map:
            for role_name in user_def["role_names"]:
                if role_name in role_map:
                    role = role_map[role_name]
                    user.roles.append(role)

        created_users[user_key] = user

    await db.commit()
    return created_users


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[UserModel]:
    """Helper to fetch user by email."""
    from sqlalchemy import select
    stmt = select(UserModel).where(UserModel.email == email)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def assign_role_to_user(db: AsyncSession, user_id: uuid.UUID, role_name: str) -> None:
    """
    Assign a role to a user.

    Args:
        db: AsyncSession database connection
        user_id: UUID of the user
        role_name: Name of the role to assign
    """
    from sqlalchemy import select
    from app.domain.rbac.models import Role

    # Fetch user and role
    user_stmt = select(UserModel).where(UserModel.id == user_id)
    role_stmt = select(Role).where(Role.name == role_name)

    user = (await db.execute(user_stmt)).scalar_one()
    role = (await db.execute(role_stmt)).scalar_one_or_none()

    if role and role not in user.roles:
        user.roles.append(role)
        await db.commit()
