import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, ConfigDict, field_validator
from app.core.password_policy import password_validator

class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    is_active: bool = True
    hospital_id: Optional[uuid.UUID] = None
    department: Optional[str] = None

class UserCreate(UserBase):
    password: str
    role_names: Optional[List[str]] = ["user"]
    
    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        is_valid, error_message = password_validator.validate(v)
        if not is_valid:
            raise ValueError(error_message)
        return v

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None
    role_names: Optional[List[str]] = None
    hospital_id: Optional[uuid.UUID] = None
    department: Optional[str] = None
    
    @field_validator("password")
    @classmethod
    def validate_password(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        is_valid, error_message = password_validator.validate(v)
        if not is_valid:
            raise ValueError(error_message)
        return v

class RoleResponse(BaseModel):
    id: uuid.UUID
    name: str
    
    model_config = ConfigDict(from_attributes=True)

class PermissionResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class UserResponse(UserBase):
    id: uuid.UUID
    created_at: datetime
    hospital_name: Optional[str] = None
    roles: List[RoleResponse] = []
    
    model_config = ConfigDict(from_attributes=True)

class ActivityLogResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    action: str
    details: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class UserPermissionsResponse(BaseModel):
    user_id: uuid.UUID
    roles: List[RoleResponse]
    permissions: List[PermissionResponse]
    
    model_config = ConfigDict(from_attributes=True)

class PasswordResetResponse(BaseModel):
    success: bool
    message: str
    temporary_password: Optional[str] = None


class UserRoleAssignment(BaseModel):
    role_ids: List[uuid.UUID]


class UserRolesResponse(BaseModel):
    user_id: uuid.UUID
    roles: List[RoleResponse]
