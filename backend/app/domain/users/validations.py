from typing import List
from app.core.exceptions import ForbiddenException

def validate_role_assignment(
    requesting_user_roles: List[str],
    requested_role_names: List[str]
) -> None:
    """
    Validate that a user is allowed to assign the requested roles.

    Rules:
    - Superadmin requesters can assign any roles, including superadmin.
    - Non-superadmin requesters cannot assign the superadmin role.

    Raises:
        ForbiddenException: If a non-superadmin attempts to assign superadmin role.
    """
    if "superadmin" in requesting_user_roles:
        # Superadmin can assign any role
        return

    if "superadmin" in requested_role_names:
        raise ForbiddenException(detail="Cannot assign superadmin role")
