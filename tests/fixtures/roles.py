"""
Role fixtures and helper functions for RBAC testing.

Provides:
- ROLE_FIXTURES: Pre-configured role definitions
- create_test_roles(): Helper to seed roles into database
"""
import uuid
from typing import Dict, List

from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.rbac.models import Role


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
        ],
        "is_system": True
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
        ],
        "is_system": False
    },
    "doctor": {
        "name": "doctor",
        "description": "Medical doctor with patient and limited staff access",
        "permissions": [
            "patients:read", "patients:create", "patients:update",
            "staff:read"
        ],
        "is_system": False
    },
    "nurse": {
        "name": "nurse",
        "description": "Nurse with patient read and limited staff access",
        "permissions": [
            "patients:read",
            "staff:read"
        ],
        "is_system": False
    },
    "receptionist": {
        "name": "receptionist",
        "description": "Front desk with patient registration access",
        "permissions": [
            "patients:read",
            "patients:create"
        ],
        "is_system": False
    }
}


async def create_test_roles(db: AsyncSession) -> Dict[str, Role]:
    """
    Create all standard test roles if they don't exist.

    Args:
        db: AsyncSession database connection

    Returns:
        Dict mapping role keys to Role objects
    """
    created_roles = {}

    for role_key, role_data in ROLE_FIXTURES.items():
        # Check if role exists (case-insensitive)
        from sqlalchemy import select, func
        stmt = select(Role).where(func.lower(Role.name) == role_data["name"].lower())
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if not existing:
            role = Role(
                id=uuid.uuid4(),
                name=role_data["name"],
                description=role_data["description"],
                is_system=role_data.get("is_system", False)
            )
            db.add(role)
            await db.flush()
            created_roles[role_key] = role
        else:
            created_roles[role_key] = existing

    await db.commit()
    return created_roles


def get_role_permissions(role_key: str) -> List[str]:
    """
    Get list of permission names for a given role.

    Args:
        role_key: Key from ROLE_FIXTURES

    Returns:
        List of permission name strings
    """
    if role_key not in ROLE_FIXTURES:
        raise ValueError(f"Unknown role key: {role_key}")
    return ROLE_FIXTURES[role_key]["permissions"]


def expand_wildcard_permission(perm_name: str) -> List[str]:
    """
    Expand a wildcard permission into specific actions.

    Example:
        "patients:*" -> ["patients:read", "patients:create", "patients:update", "patients:delete"]

    Args:
        perm_name: Permission string with format "module:action" or "module:*"

    Returns:
        List of expanded permission names
    """
    parts = perm_name.split(":")
    if len(parts) != 2 or parts[1] != "*":
        return [perm_name]  # Not a wildcard, return as-is

    module = parts[0]
    actions = ["read", "create", "update", "delete"]
    return [f"{module}:{action}" for action in actions]
