import logging
import asyncio
from datetime import timedelta
from fastapi import APIRouter, Depends, Request, HTTPException, status, Response, Header
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
    verify_refresh_token,
    decode_access_token,
    hash_token,
)
from app.core.config import settings
from app.core.rate_limiter import limiter
from app.core.supabase_client import supabase_client
from app.core.dependencies import get_current_user_payload, get_db
from app.domain.rbac.cache.redis_client import redis_manager
from app.domain.auth import schemas
from app.domain.auth.services import auth_service
from app.core.email import send_email_async, EmailTemplateRenderer

logger = logging.getLogger(__name__)

router = APIRouter()


async def log_login_attempt(
    email: str,
    success: bool,
    request: Request,
    user_id: Optional[str] = None,
    failure_reason: Optional[str] = None,
    tenant_id: Optional[str] = None,
):
    """
    Log authentication attempt to activity_logs table via Supabase REST API.
    This is fire-and-forget - errors in logging should not affect the login response.

    Action types:
    - auth.login.success
    - auth.login.failure

    Details stored as JSON:
    {
        "email": "...",
        "user_agent": "...",
        "failure_reason": "..." (only for failures),
        "ip_address": "..."
    }
    """
    try:
        # Build details dict
        details = {
            "email": email,
            "user_agent": request.headers.get("user-agent", "")[:500],  # Truncate
            "ip_address": request.client.host if request.client else "unknown",
        }

        if not success and failure_reason:
            details["failure_reason"] = failure_reason

        # Prepare activity log entry
        activity_data = {
            "user_id": user_id,  # Can be None for failed logins with unknown user
            "action": "auth.login.success" if success else "auth.login.failure",
            "details": details,
            "ip_address": request.client.host if request.client else None,
            "tenant_id": tenant_id,  # Use tenant_id not hospital_id
        }

        # Insert via Supabase REST API
        response = await supabase_client.client.post(
            f"{supabase_client.supabase_url}/rest/v1/activity_logs",
            json=activity_data,
            headers=supabase_client.headers,
        )

        if response.status_code not in (200, 201):
            logger.warning(f"Failed to log login attempt: {response.status_code} - {response.text}")

    except Exception as e:
        # Logging failure should NOT break the login flow
        logger.debug(f"Activity logging error (non-critical): {e}")


async def get_roles_permissions_for_user(user_id: str) -> tuple[list[str], list[str]]:
    role_names: list[str] = []
    user_permissions: list[str] = []

    try:
        # Get role assignments for this user
        roles_response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/user_roles",
            params={"user_id": f"eq.{user_id}", "select": "role_id,roles(id,name)"},
            headers=supabase_client.headers,
        )
        roles_response.raise_for_status()
        role_data = roles_response.json()

        role_ids: list[str] = []
        for item in role_data:
            role_info = item.get("roles")
            if role_info:
                role_name = role_info.get("name")
                role_id = role_info.get("id")
                if role_name and role_name not in role_names:
                    role_names.append(role_name)
                if role_id:
                    role_ids.append(role_id)

        # Get permissions for these roles via role_permissions join
        if role_ids:
            for role_id in role_ids:
                perms_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/role_permissions",
                    params={
                        "role_id": f"eq.{role_id}",
                        "select": "permission_id,permissions(id,name)",
                    },
                    headers=supabase_client.headers,
                )
                perms_response.raise_for_status()
                perm_data = perms_response.json()
                for p in perm_data:
                    perm_info = p.get("permissions")
                    if not perm_info:
                        continue
                    perm_name = perm_info.get("name")
                    if perm_name and perm_name not in user_permissions:
                        user_permissions.append(perm_name)

    except Exception as e:
        logger.warning(f"REST API error fetching roles/permissions: {e}")
        # Continue without roles - they'll get basic access

    return role_names, user_permissions


async def authenticate_user_via_rest(email: str, password: str) -> dict:
    """
    Authenticate user by email using Supabase REST API.
    Returns user dict with roles & permissions.
    Raises HTTPException 401 on failure.
    """
    email = email.strip().lower()
    password = password.strip()
    # Step 1: Get user by email from Supabase REST API
    try:
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/users",
            params={
                "email": f"eq.{email}",
                "is_active": "eq.true",
                "select": "id,email,full_name,hashed_password,is_active,tenant_id",
            },
            headers=supabase_client.headers,
        )
        response.raise_for_status()
        users = response.json()
    except Exception as e:
        logger.error(f"Supabase REST API error fetching user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service unavailable",
        )

    if not users:
        logger.warning(f"Login failed: user not found for email {email}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = users[0]

    # Step 2: Verify password
    if not verify_password(password, user.get("hashed_password", "")):
        logger.warning(f"Login failed: incorrect password for email {email}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Step 3: Get user's roles via REST API (user_roles join roles)
    user_id = user["id"]
    role_names, user_permissions = await get_roles_permissions_for_user(user_id)

    logger.info(f"User {email} authenticated with roles: {role_names}")

    return {
        "id": user_id,
        "email": user["email"],
        "full_name": user.get("full_name", ""),
        "hospital_id": user.get("tenant_id"),  # tenant_id is the new column
        "role_names": role_names,
        "permissions": user_permissions,
    }


@router.post("/login", response_model=schemas.Token)
@limiter.limit("5/minute")
async def login_for_access_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    response: Response = None,
    remember_me: bool = True,  # Default to longest refresh lifetime
):
    """
    OAuth2 compatible token login, getting an access token for future requests.
    Expects application/x-www-form-urlencoded credentials.
    Username is mapped to the email.

    Uses Supabase REST API for user lookup and role/permission fetching.
    Rate limited to 5 attempts per minute per IP.

    Returns access token and sets refresh token as HTTP-only cookie.
    """
    username = form_data.username.strip().lower()
    password = form_data.password.strip()
    logger.info(f"Login attempt for username: {username}")

    try:
        user_data = await authenticate_user_via_rest(username, password)
        logger.info(f"User authenticated successfully: {user_data['email']}")

        # Log successful login (fire-and-forget, don't await)
        asyncio.create_task(
            log_login_attempt(
                email=username,
                success=True,
                request=request,
                user_id=user_data.get("id"),
                tenant_id=user_data.get("tenant_id"),
            )
        )

    except HTTPException as e:
        # Only log failure if it's an authentication error (401)
        if e.status_code == status.HTTP_401_UNAUTHORIZED:
            # Try to get user to see if they exist (for logging purposes)
            user_id = None
            hospital_id = None
            try:
                # Quick lookup to get user_id if user exists but password wrong
                user_resp = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/users",
                    params={
                        "email": f"eq.{username}",
                        "is_active": "eq.true",
                        "select": "id,tenant_id",
                    },
                    headers=supabase_client.headers,
                )
                if user_resp.status_code == 200 and user_resp.json():
                    user_data = user_resp.json()[0]
                    user_id = user_data.get("id")
                    hospital_id = user_data.get("tenant_id")
            except Exception:
                pass  # If lookup fails, still log with user_id=None

            # Log failed login attempt (fire-and-forget)
            asyncio.create_task(
                log_login_attempt(
                    email=username,
                    success=False,
                    request=request,
                    user_id=user_id,
                    failure_reason=e.detail if hasattr(e, 'detail') else "Invalid credentials",
                    tenant_id=hospital_id,
                )
            )
        raise  # Re-raise the exception to return error to client

    # Create access token (short-lived)
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user_data["id"],
        hospital_id=user_data["hospital_id"],
        roles=user_data["role_names"],
        permissions=user_data["permissions"],
        expires_delta=access_token_expires,
    )

    # Determine refresh token TTL based on remember_me
    if remember_me:
        refresh_ttl = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
        # Create refresh token (long-lived)
        refresh_token = create_refresh_token(
            subject=user_data["id"], hospital_id=user_data["hospital_id"]
        )
    else:
        # No refresh token when remember_me is False - client will need to re-login after access token expires
        refresh_token = None
        refresh_ttl = 0

    # Set refresh token as HTTP-only cookie (if provided)
    if response and refresh_token:
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=settings.DEBUG is False,  # Secure in production
            samesite="strict",
            max_age=refresh_ttl,
        )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


@router.get("/me", response_model=schemas.UserResponse)
async def get_current_user(current_user: dict = Depends(get_current_user_payload)):
    """
    Get current authenticated user profile.
    Requires valid JWT token in Authorization header.
    """
    user_id = current_user.get("sub")
    email = current_user.get("email", "")
    roles = current_user.get("roles", [])
    permissions = current_user.get("permissions", [])
    hospital_id = current_user.get("hospital_id")

    try:
        response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/users",
            params={
                "id": f"eq.{user_id}",
                "select": "id,email,full_name,tenant_id,department,is_active,tenants(code)",
            },
            headers=supabase_client.headers,
        )

        if response.status_code == 200 and response.json():
            user_data = response.json()[0]
            hospital_code = None
            if user_data.get("tenants"):
                hospital_code = user_data["tenants"].get("code")
            return {
                "id": user_data.get("id", user_id),
                "email": user_data.get("email", email),
                "full_name": user_data.get("full_name"),
                "hospital_id": user_data.get("tenant_id"),
                "role_names": roles,
                "permissions": permissions,
                "is_admin": "superadmin" in roles,
                "is_hospital_admin": "hospital_admin" in roles,
                "hospital_code": hospital_code or "",
                "department": user_data.get("department"),
                "is_active": user_data.get("is_active", True),
            }
    except Exception as e:
        logger.warning(f"Error fetching user profile: {e}")

    # Fallback: try to get hospital code from tenants table directly
    hospital_code = ""
    if hospital_id:
        try:
            hosp_resp = await supabase_client.client.get(
                f"{supabase_client.supabase_url}/rest/v1/tenants",
                params={"id": f"eq.{hospital_id}", "select": "code"},
                headers=supabase_client.headers,
            )
            if hosp_resp.status_code == 200 and hosp_resp.json():
                hospital_code = hosp_resp.json()[0].get("code", "")
        except Exception as e:
            logger.warning(f"Failed to fetch hospital code in fallback: {e}")

    return {
        "id": user_id,
        "email": email,
        "full_name": current_user.get("full_name", ""),
        "hospital_id": hospital_id,
        "role_names": roles,
        "permissions": permissions,
        "is_admin": "superadmin" in roles,
        "is_hospital_admin": "hospital_admin" in roles,
        "hospital_code": hospital_code,
        "department": "",
        "is_active": True,
    }


@router.post("/refresh")
async def refresh_token(request: Request, response: Response = None):
    """
    Refresh access token using refresh token from HTTP-only cookie.
    Implements refresh token rotation: old refresh token is blacklisted,
    new access + refresh tokens are issued.
    """
    # Get refresh token from cookie
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh token provided"
        )

    # Get Redis client for token blacklisting
    redis_client = await redis_manager.get_client()

    # Verify refresh token (this also marks it as used)
    payload = await verify_refresh_token(refresh_token, redis_client)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user_id = payload.get("sub")
    hospital_id = payload.get("hospital_id")

    # Fetch user data to get roles and permissions
    try:
        user_resp = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/users",
            params={"id": f"eq.{user_id}", "select": "id,email,full_name,hospital_id"},
            headers=supabase_client.headers,
        )
        if user_resp.status_code == 200 and user_resp.json():
            user_data = user_resp.json()[0]
            # Get roles and permissions
            role_names, user_permissions = await get_roles_permissions_for_user(user_id)
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )
    except Exception as e:
        logger.error(f"Error fetching user during refresh: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to refresh token",
        )

    # Create new access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user_id,
        hospital_id=hospital_id,
        roles=role_names,
        permissions=user_permissions,
        expires_delta=access_token_expires,
    )

    # Create new refresh token
    new_refresh_token = create_refresh_token(subject=user_id, hospital_id=hospital_id)

    # Set new refresh token cookie
    if response:
        response.set_cookie(
            key="refresh_token",
            value=new_refresh_token,
            httponly=True,
            secure=settings.DEBUG is False,
            samesite="strict",
            max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


@router.post("/logout")
async def logout(request: Request, response: Response):
    """
    Logout: blacklist the current refresh token and clear cookie.
    """
    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        # Blacklist the refresh token
        redis_client = await redis_manager.get_client()
        if redis_client:
            token_hash = hash_token(refresh_token)
            redis_key = f"refresh_token_blacklist:{token_hash}"
            # Store with TTL = refresh token expiry to prevent reuse
            ttl = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
            await redis_client.setex(redis_key, ttl, "1")
            logger.info(f"Refresh token blacklisted for user")

    # Clear the refresh token cookie
    response.delete_cookie(
        key="refresh_token",
        httponly=True,
        secure=settings.DEBUG is False,
        samesite="strict",
    )

    return {"message": "Logged out successfully"}


# ==================== PASSWORD RESET ====================


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str


@router.post("/request-reset", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("5/minute")
async def request_password_reset(
    request: Request,
    reset_request: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Request a password reset for the given email.

    Generates a one-time-use token, stores its hash in the database,
    and sends an email with the reset link (if email is configured).

    Returns 202 even if email is not configured (for development/testing).
    """
    email = reset_request.email.strip().lower()

    # Find user by email
    user = await auth_service.get_user_by_email(email, db)
    if not user:
        # For security, don't reveal that user doesn't exist
        logger.info(f"Password reset requested for non-existent email: {email}")
        # Still return 202 to prevent email enumeration
        return {"message": "If the email exists, a reset link has been sent."}

    # Generate reset token
    raw_token = await auth_service.generate_password_reset_token(str(user.id), db)

    # Build reset URL (you'll configure frontend URL in settings)
    reset_link = (
        f"{settings.FRONTEND_URL}/reset-password?token={raw_token}&email={email}"
    )

    # Render email templates
    context = {
        "name": user.full_name or user.email.split("@")[0],
        "reset_url": reset_link,
        "app_name": settings.PROJECT_NAME,
    }

    try:
        html_body = EmailTemplateRenderer.render_template("password_reset", context)
        text_body = EmailTemplateRenderer.render_template(
            "password_reset_text", context
        )
    except Exception as e:
        logger.error(f"Failed to render password reset email template: {e}")
        raise HTTPException(status_code=500, detail="Failed to prepare email")

    # Send email asynchronously
    from_email = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
    from_name = settings.SMTP_FROM_NAME or settings.PROJECT_NAME

    email_sent = await send_email_async(
        to_email=email,
        subject=f"Password Reset - {settings.PROJECT_NAME}",
        html_body=html_body,
        text_body=text_body,
        from_email=from_email,
        from_name=from_name,
    )

    if not email_sent:
        logger.warning(
            f"Password reset email failed to send to {email}. SMTP may not be configured."
        )

    return {"message": "If the email exists, a reset link has been sent."}


@router.post("/confirm-reset", status_code=status.HTTP_200_OK)
async def confirm_password_reset(
    confirm: PasswordResetConfirm, db: AsyncSession = Depends(get_db)
):
    """
    Confirm password reset with token and new password.

    Validates the token, checks expiry, updates the user's password,
    and invalidates all existing sessions (logs out all devices).
    """
    token = confirm.token.strip()
    new_password = confirm.new_password

    # Validate new password strength
    if len(new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters long",
        )
    if not any(c.isupper() for c in new_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one uppercase letter",
        )
    if not any(c.islower() for c in new_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one lowercase letter",
        )
    if not any(c.isdigit() for c in new_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one number",
        )
    if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in new_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one special character (!@#$%^&*()_+-=[]{}|;:,.<>?)",
        )

    # Verify token and get user
    user = await auth_service.verify_password_reset_token(token, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token",
        )

    # Reset the password
    success = await auth_service.reset_password(str(user.id), new_password, db)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reset password",
        )

    logger.info(f"Password reset confirmed for user {user.email}")

    return {"message": "Password has been reset successfully"}


# ==================== SSO CREDENTIALS ====================


class SSOCredentialsResponse(BaseModel):
    user_id: str
    email: str
    full_name: str
    roles: List[str]
    permissions: List[str]
    is_active: bool


@router.get("/sso/credentials", response_model=List[SSOCredentialsResponse])
async def get_sso_credentials(
    hospital_id: str,
    x_api_key: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve SSO credentials for all active users in a hospital.

    Used by RIS/PACS and other integrated systems to fetch user information.

    Requires API key authentication (superadmin or system-level access).
    Pass API key via `X-API-Key` header.

    Returns array of user objects with roles and permissions.
    """
    from app.domain.integration.services import api_key_service

    # Validate API key using proper key management
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    # Verify API key using prefix lookup and hash
    api_key = await api_key_service.verify_key_by_prefix(db, x_api_key)
    if not api_key or not api_key.is_valid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired API key"
        )

    # Check permission (sso:read or sso:*)
    if "sso:read" not in api_key.permissions and "sso:*" not in api_key.permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API key lacks sso:read permission",
        )

    # Update last used tracking for audit
    await api_key_service.update_last_used(db, api_key.id)

    # Validate hospital_id format
    try:
        hospital_uuid = uuid.UUID(hospital_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid hospital_id format"
        )

    # Hospital isolation: if API key is scoped to a hospital, must match requested hospital
    if api_key.hospital_id and api_key.hospital_id != hospital_uuid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API key is not authorized for this hospital",
        )

    # Fetch credentials for all active users in the hospital
    try:
        credentials = await auth_service.get_sso_credentials(hospital_id, db)
        return credentials
    except Exception as e:
        logger.error(f"Error fetching SSO credentials for hospital {hospital_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch credentials",
        )


# ─────────────────────────────────────────────────────────────
# Token Validation Endpoint
# ─────────────────────────────────────────────────────────────


@router.get("/validate", response_model=schemas.UserResponse)
async def validate_token(
    request: Request,
    current_user_payload: dict = Depends(get_current_user_payload),
):
    """
    Validate the current JWT token and return user context.

    **Authentication**: Requires valid JWT in Authorization header:
    ```
    Authorization: Bearer <token>
    ```

    **Returns**: User profile with roles, permissions, and tenant info:
    ```json
    {
      "id": "user-uuid",
      "email": "user@hospital.com",
      "full_name": "Dr. John Doe",
      "hospital_id": "tenant-uuid",
      "role_names": ["doctor", "staff"],
      "permissions": ["patients:read", "attendance:write"],
      "is_admin": false,
      "is_hospital_admin": false,
      "is_active": true
    }
    ```

    **Use Cases**:
    - Frontend app to check if token is still valid
    - Service-to-service authentication verification
    - Refresh token validity on auth timeout

    **Response Codes**:
    - `200`: Token valid, returns user context
    - `401`: Token missing, expired, or invalid signature
    - `403`: Token valid but user is inactive or disabled
    """
    # The get_current_user_payload dependency already validated the JWT
    # It either returns the decoded payload or raises HTTPException

    # For Supabase auth, we need to fetch full user details from DB
    # The payload contains sub (user_id), but we need roles/permissions
    from app.core.database import get_async_session_maker
    from app.domain.users.services import users_service

    db = await get_async_session_maker()()
    try:
        user_id = current_user_payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing user identifier",
            )

        # Fetch user from database
        user = await users_service.get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Check if user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is disabled",
            )

        # Get roles and permissions for this user
        from app.core.supabase_client import supabase_client
        user_roles_response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/user_roles",
            params={"user_id": f"eq.{user_id}", "select": "role_id,roles(id,name,permissions)"},
            headers=supabase_client.headers,
        )
        if user_roles_response.status_code != 200:
            logger.error(f"Failed to fetch user roles: {user_roles_response.status_code}")
            role_names = []
            permissions = []
        else:
            user_roles_data = user_roles_response.json()
            role_names = [role.get("roles", {}).get("name") for role in user_roles_data if role.get("roles")]
            # Collect all permissions from all roles
            permissions = []
            for role in user_roles_data:
                if role.get("roles") and role["roles"].get("permissions"):
                    permissions.extend(role["roles"]["permissions"])
            permissions = list(set(permissions))  # Deduplicate

        # Determine admin flags
        is_admin = "superadmin" in role_names or "admin" in role_names
        is_hospital_admin = "tenant_admin" in role_names or "hospital_admin" in role_names

        # Build response
        return UserResponse(
            id=str(user.id),
            email=user.email,
            full_name=user.full_name,
            hospital_id=str(user.hospital_id) if user.hospital_id else None,
            role_names=role_names,
            permissions=permissions,
            is_admin=is_admin,
            is_hospital_admin=is_hospital_admin,
            hospital_code=user.hospital_code if hasattr(user, 'hospital_code') else None,
            department=user.department if hasattr(user, 'department') else None,
            is_active=user.is_active,
        )
    finally:
        await db.close()
