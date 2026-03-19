from pydantic import BaseModel
from typing import Optional

class User(BaseModel):
    """User model for authentication"""
    id: str
    email: str
    hospital_id: str
    full_name: Optional[str] = None
    department: Optional[str] = None
    is_active: bool = True
    
    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    """Model for creating new user"""
    email: str
    password: str
    full_name: str
    hospital_id: str
    department: Optional[str] = None

class UserLogin(BaseModel):
    """Model for user login"""
    email: str
    password: str