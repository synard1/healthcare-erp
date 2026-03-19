"""
Input Validation Utilities

Provides reusable validation functions for common input types.
"""
import uuid
from typing import Optional, List
from fastapi import HTTPException, status
from pydantic import BaseModel, field_validator


class UUIDValidator:
    """Utility class for UUID validation"""

    @staticmethod
    def validate_uuid4(uuid_str: str, field_name: str = "ID") -> str:
        """
        Validate that a string is a valid UUID4.

        Args:
            uuid_str: The string to validate
            field_name: Name of the field (used in error messages)

        Returns:
            The validated UUID string

        Raises:
            ValueError: If the UUID is invalid or not UUID4
        """
        try:
            parsed = uuid.UUID(uuid_str, version=4)
            if parsed.version != 4:
                raise ValueError(f"{field_name} must be a UUID4 (version 4)")
            return str(parsed)
        except (ValueError, AttributeError) as e:
            raise ValueError(
                f"Invalid {field_name}: '{uuid_str}' is not a valid UUID4"
            ) from e

    @staticmethod
    def validate_optional_uuid4(
        uuid_str: Optional[str], field_name: str = "ID"
    ) -> Optional[str]:
        """Validate optional UUID4 (returns None if empty)"""
        if uuid_str is None or uuid_str == "":
            return None
        return UUIDValidator.validate_uuid4(uuid_str, field_name)


def validate_uuid4(uuid_str: str) -> str:
    """Convenience function for UUID4 validation"""
    return UUIDValidator.validate_uuid4(uuid_str)


# Pydantic validators for use in schemas
def uuid4_validator(field_name: str = "ID"):
    """Create a field validator for UUID4 fields"""
    from pydantic import field_validator

    def validator(cls, v):
        if v is None:
            return v
        return UUIDValidator.validate_uuid4(str(v), field_name)

    return field_validator('*')(validator)


class UUID4Str(str):
    """Custom string type that validates as UUID4 on instantiation"""

    def __new__(cls, value):
        UUIDValidator.validate_uuid4(str(value))
        return super().__new__(cls, str(value))


def require_valid_hospital_id(hospital_id: str) -> str:
    """
    FastAPI dependency to ensure hospital_id is a valid UUID4.
    Raises HTTPException 400 if invalid.
    """
    try:
        return UUIDValidator.validate_uuid4(hospital_id, "hospital_id")
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


def require_valid_user_id(user_id: str) -> str:
    """
    FastAPI dependency to ensure user_id is a valid UUID4.
    Raises HTTPException 400 if invalid.
    """
    try:
        return UUIDValidator.validate_uuid4(user_id, "user_id")
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


def validate_uuids_list(uuid_list: List[str], field_name: str = "ID") -> List[str]:
    """
    Validate a list of UUID4 strings.

    Args:
        uuid_list: List of UUID strings to validate
        field_name: Name of the field (used in error messages)

    Returns:
        List of validated UUID strings

    Raises:
        ValueError: If any UUID is invalid
    """
    validated = []
    for idx, uuid_str in enumerate(uuid_list):
        try:
            validated.append(UUIDValidator.validate_uuid4(uuid_str, field_name))
        except ValueError as e:
            raise ValueError(
                f"Invalid {field_name} at index {idx}: {str(e)}"
            ) from e
    return validated
