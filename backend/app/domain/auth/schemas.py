from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from datetime import datetime

class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    hospital_id: Optional[str] = None
    roles: List[str] = []
    permissions: List[str] = []
    hospital_features: Optional[Dict[str, Any]] = None
    exp: Optional[datetime] = None
    iat: Optional[datetime] = None
    type: Optional[str] = None  # "access" or "refresh"

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    hospital_id: Optional[str] = None
    role_names: List[str] = []
    permissions: List[str] = []
    is_admin: bool = False
    is_hospital_admin: bool = False
    hospital_code: Optional[str] = None
    department: Optional[str] = None
    is_active: bool = True

class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: bool = False

class RefreshRequest(BaseModel):
    refresh_token: Optional[str] = None
