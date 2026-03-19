from typing import Any, Dict, Optional
from fastapi import HTTPException, status

class InvalidStateTransitionException(HTTPException):
    def __init__(self, detail: str = "Invalid state transition"):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail
        )

class EntityNotFoundException(HTTPException):
    def __init__(self, entity_name: str, entity_id: Any):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{entity_name} with id {entity_id} not found."
        )

class InvalidCredentialsException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

class EntityAlreadyExistsException(HTTPException):
    def __init__(self, entity_name: str, conflict_field: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{entity_name} with that {conflict_field} already exists."
        )

class ForbiddenException(HTTPException):
    def __init__(self, detail: str = "Not enough permissions"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )

class ConflictException(HTTPException):
    def __init__(self, detail: str = "Conflict"):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail
        )
