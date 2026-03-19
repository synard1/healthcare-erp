from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.dependencies import (
    authenticate_user, 
    create_jwt_token, 
    get_current_user,
    User
)

router = APIRouter(prefix="/sso", tags=["SSO Authentication"])
security = HTTPBearer()

# Request/Response Models
class LoginRequest(BaseModel):
    email: str
    password: str
    client_code: Optional[str] = None  # Untuk routing ke client specific

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict

class ValidateResponse(BaseModel):
    valid: bool
    user: Optional[dict] = None
    message: Optional[str] = None

class TokenRefreshRequest(BaseModel):
    refresh_token: Optional[str] = None

# SSO Endpoints
@router.post("/login", response_model=LoginResponse)
async def sso_login(login_data: LoginRequest):
    """
    Authenticate user dan generate JWT token dengan client context
    """
    try:
        # Authenticate user
        user_data = await authenticate_user(
            email=login_data.email,
            password=login_data.password,
            client_code=login_data.client_code
        )
        
        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Create JWT token
        access_token = create_jwt_token(user_data)
        
        # Prepare response
        response_data = {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": 3600,  # 1 hour
            "user": {
                "id": user_data["id"],
                "email": user_data["email"],
                "full_name": user_data.get("full_name", ""),
                "hospital_id": user_data.get("hospital_id"),
                "client_config": user_data.get("client_config", {})
            }
        }
        
        return LoginResponse(**response_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )

@router.post("/validate", response_model=ValidateResponse)
async def sso_validate(current_user: User = Depends(get_current_user)):
    """
    Validate JWT token dan return user information
    """
    try:
        user_info = {
            "id": current_user.id,
            "email": current_user.email,
            "hospital_id": current_user.hospital_id,
            "client_config": current_user.client_config
        }
        
        return ValidateResponse(
            valid=True,
            user=user_info,
            message="Token is valid"
        )
        
    except Exception as e:
        return ValidateResponse(
            valid=False,
            message=f"Token validation failed: {str(e)}"
        )

@router.post("/refresh")
async def sso_refresh(refresh_data: TokenRefreshRequest):
    """
    Refresh JWT token (placeholder - implement later)
    """
    # TODO: Implement token refresh logic
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Token refresh not implemented yet"
    )

@router.get("/clients")
async def get_user_clients(current_user: User = Depends(get_current_user)):
    """
    Get list of clients accessible by the current user
    """
    # TODO: Query database untuk mendapatkan list clients user
    # Untuk sekarang return mock data
    
    mock_clients = [
        {
            "client_id": "client-demo-123",
            "client_code": "demo-medical",
            "name": "Demo Medical Website",
            "description": "Client demo untuk website medis",
            "database_url": None,
            "permissions": ["news:create", "news:edit", "news:delete", "news:publish"]
        }
    ]
    
    return {
        "user_id": current_user.id,
        "clients": mock_clients
    }

@router.get("/health")
async def auth_health():
    """
    Health check untuk SSO service
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "SSO Authentication"
    }