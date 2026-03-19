"""
Auth Services - Authentication and authorization business logic.
Provides JWT token management, session handling, and user authentication with caching.
"""

import uuid
import hashlib
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, delete
from sqlalchemy.orm import selectinload

from app.core.security import create_access_token, verify_password, get_password_hash
from app.core.config import settings
from app.domain.users.models import User
from app.domain.rbac.models import Role
from app.domain.rbac.cache.cache_service import cache_service
from app.domain.rbac.cache.cache_keys import CacheKeys, CacheTTL
from app.domain.rbac.cache.invalidation import cache_invalidation_service
from app.core.exceptions import EntityNotFoundException, EntityAlreadyExistsException, InvalidCredentialsException
from app.domain.auth.models import UserSession, UserGroup, UserGroupMember


class AuthService:
    """Service for authentication operations with caching."""
    
    def __init__(self):
        self.cache_service = cache_service
        self.invalidation_service = cache_invalidation_service
    
    # ==================== USER AUTHENTICATION ====================
    
    async def authenticate_user(self, email: str, password: str, db: AsyncSession) -> Optional[User]:
        """
        Authenticate user with email and password.
        Cache: 5 minutes for user data
        """
        # Try cache first
        cache_key = CacheKeys.user_profile_by_email(email)
        cached = await self.cache_service.get(cache_key)
        if cached:
            user = cached
        else:
            # Get user by email
            query = select(User).filter(User.email == email)
            result = await db.execute(query)
            user = result.scalar_one_or_none()
            
            if user:
                # Cache user data
                await self.cache_service.set(cache_key, user, CacheTTL.USER_PROFILE)
        
        if not user or not verify_password(password, user.password):
            return None
        
        return user
    
    async def get_user_by_id(self, user_id: str, db: AsyncSession) -> Optional[User]:
        """
        Get user by ID with caching.
        Cache: 60 minutes
        """
        # Try cache first (note: cache key requires hospital_id for tenant isolation)
        # We'll construct the proper cache key after fetching user to get hospital_id
        # For now, we use a global lookup since we don't have hospital_id yet
        cache_key = CacheKeys.user_profile_by_email(None)  # Placeholder to avoid old single-param method

        # Try cache first using hospital_id if available
        # We'll need to construct a proper key; for now, use simple approach
        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached

        # Get user from database
        query = select(User).filter(User.id == user_id)
        result = await db.execute(query)
        user = result.scalar_one_or_none()

        if user:
            # Cache user data with proper tenant isolation
            # Use hospital_id if available, otherwise use "global" sentinel
            hospital_id = str(user.hospital_id) if user.hospital_id else "global"
            cache_key = CacheKeys.user_profile(hospital_id, user_id)
            await self.cache_service.set(cache_key, user, CacheTTL.USER_PROFILE)

        return user
    
    async def get_user_by_email(self, email: str, db: AsyncSession) -> Optional[User]:
        """
        Get user by email with caching.
        Cache: 60 minutes
        """
        cache_key = CacheKeys.user_profile_by_email(email)
        
        # Try cache first
        cached = await self.cache_service.get(cache_key)
        if cached:
            return cached
        
        # Get user from database
        query = select(User).filter(User.email == email)
        result = await db.execute(query)
        user = result.scalar_one_or_none()
        
        if user:
            # Cache user data
            await self.cache_service.set(cache_key, user, CacheTTL.USER_PROFILE)
        
        return user
    
    # ==================== JWT TOKEN MANAGEMENT ====================
    
    async def create_access_token(self, user_id: str, db: AsyncSession) -> Dict[str, Any]:
        """
        Create JWT access token for user.
        Cache: 5 minutes for token validation
        """
        # Get user to include in token
        user = await self.get_user_by_id(user_id, db)
        if not user:
            raise EntityNotFoundException(entity_name="User", entity_id=user_id)
        
        # Create token data
        token_data = {
            "user_id": user_id,
            "email": user.email,
            "name": user.name,
            "roles": await self.get_user_roles_list(user_id, db),
            "permissions": await self.get_user_permissions_list(user_id, db),
        }
        
        # Create access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data=token_data, expires_delta=access_token_expires
        )
        
        # Cache token validation data
        token_hash = hashlib.sha256(access_token.encode()).hexdigest()
        token_cache_key = CacheKeys.token_validation(token_hash)
        
        token_info = {
            "user_id": user_id,
            "email": user.email,
            "expires_at": (datetime.utcnow() + access_token_expires).isoformat(),
            "is_valid": True,
        }
        
        await self.cache_service.set(token_cache_key, token_info, CacheTTL.TOKEN_VALIDATION)
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user_info": {
                "id": user_id,
                "email": user.email,
                "name": user.name,
            }
        }
    
    async def validate_token(self, token: str, db: AsyncSession) -> Optional[Dict[str, Any]]:
        """
        Validate JWT token and return user info.
        Cache: 5 minutes for token validation
        """
        from app.core.security import decode_access_token
        
        try:
            # Decode token
            payload = decode_access_token(token)
            if payload is None:
                return None
            
            user_id = payload.get("user_id")
            if user_id is None:
                return None
            
            # Check if token is cached as valid
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            token_cache_key = CacheKeys.token_validation(token_hash)
            
            cached_token = await self.cache_service.get(token_cache_key)
            if cached_token and cached_token.get("is_valid", False):
                return payload
            
            # Verify user still exists and is active
            user = await self.get_user_by_id(user_id, db)
            if not user or not user.is_active:
                return None
            
            # Update token cache
            token_info = {
                "user_id": user_id,
                "email": user.email,
                "expires_at": payload.get("exp"),
                "is_valid": True,
            }
            
            await self.cache_service.set(token_cache_key, token_info, CacheTTL.TOKEN_VALIDATION)
            
            return payload
            
        except Exception:
            return None
    
    async def revoke_token(self, token: str) -> bool:
        """
        Revoke a JWT token by blacklisting it.
        """
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        token_cache_key = CacheKeys.token_validation(token_hash)
        
        # Set token as invalid in cache
        token_info = {
            "is_valid": False,
            "revoked_at": datetime.utcnow().isoformat(),
        }
        
        await self.cache_service.set(token_cache_key, token_info, CacheTTL.TOKEN_VALIDATION)
        
        return True
    
    # ==================== USER MANAGEMENT ====================
    
    async def create_user(
        self, 
        email: str, 
        password: str, 
        name: str, 
        hospital_id: Optional[str] = None,
        db: AsyncSession = None
    ) -> User:
        """
        Create a new user with password hashing.
        Cache Invalidation: Clears user-related caches
        """
        # Check if user already exists
        existing_user = await self.get_user_by_email(email, db)
        if existing_user:
            raise EntityAlreadyExistsException(entity_name="User", conflict_field="email")
        
        # Hash password
        hashed_password = get_password_hash(password)
        
        # Create user
        user = User(
            email=email,
            password=hashed_password,
            name=name,
            hospital_id=hospital_id,
            is_active=True,
            is_verified=False,
        )
        
        db.add(user)
        await db.commit()
        await db.refresh(user)
        
        # Invalidate user-related caches
        await self.invalidation_service.invalidate_user(str(user.id))
        
        return user
    
    async def update_user(
        self, 
        user_id: str, 
        update_data: Dict[str, Any], 
        db: AsyncSession
    ) -> User:
        """
        Update user information.
        Cache Invalidation: Clears user-related caches
        """
        user = await self.get_user_by_id(user_id, db)
        if not user:
            raise EntityNotFoundException(entity_name="User", entity_id=user_id)
        
        # Update user fields
        for field, value in update_data.items():
            if field == "password":
                # Hash password if being updated
                value = get_password_hash(value)
            setattr(user, field, value)
        
        await db.commit()
        await db.refresh(user)
        
        # Invalidate user-related caches
        await self.invalidation_service.invalidate_user(user_id)
        
        return user
    
    async def delete_user(self, user_id: str, db: AsyncSession) -> bool:
        """
        Delete a user (soft delete by setting is_active=False).
        Cache Invalidation: Clears user-related caches
        """
        user = await self.get_user_by_id(user_id, db)
        if not user:
            raise EntityNotFoundException(entity_name="User", entity_id=user_id)
        
        user.is_active = False
        await db.commit()
        
        # Invalidate user-related caches
        await self.invalidation_service.invalidate_user(user_id)
        
        return True
    
    # ==================== USER GROUPS (ROLES) ====================
    
    async def get_user_roles_list(self, user_id: str, db: AsyncSession) -> List[str]:
        """Get list of role names for a user."""
        query = select(UserGroup.name).join(
            UserGroupMember, UserGroupMember.user_group_id == UserGroup.id
        ).filter(UserGroupMember.user_id == user_id)
        
        result = await db.execute(query)
        return [row[0] for row in result.fetchall()]
    
    async def get_user_permissions_list(self, user_id: str, db: AsyncSession) -> List[str]:
        """Get list of permission keys for a user."""
        from app.domain.rbac.services import rbac_service
        
        permissions = await rbac_service.get_user_permissions(user_id, db)
        return [p.key for p in permissions]
    
    async def assign_user_to_role(self, user_id: str, role_name: str, db: AsyncSession) -> bool:
        """
        Assign a user to a role by role name.
        Cache Invalidation: Clears user permissions cache
        """
        # Get role by name
        role_query = select(UserGroup).filter(UserGroup.name == role_name)
        role_result = await db.execute(role_query)
        role = role_result.scalar_one_or_none()
        
        if not role:
            raise EntityNotFoundException(entity_name="Role", entity_id=role_name)
        
        # Check if user already has this role
        existing_query = select(UserGroupMember).filter(
            UserGroupMember.user_id == user_id,
            UserGroupMember.user_group_id == role.id
        )
        existing_result = await db.execute(existing_query)
        if existing_result.scalar_one_or_none():
            return False  # Already assigned
        
        # Create user role assignment
        user_role = UserGroupMember(user_id=user_id, user_group_id=role.id)
        db.add(user_role)
        await db.commit()
        
        # Invalidate user permissions cache
        await self.invalidation_service.invalidate_user_permissions(user_id)
        
        return True
    
    async def remove_user_from_role(self, user_id: str, role_name: str, db: AsyncSession) -> bool:
        """
        Remove a user from a role by role name.
        Cache Invalidation: Clears user permissions cache
        """
        # Get role by name
        role_query = select(UserGroup).filter(UserGroup.name == role_name)
        role_result = await db.execute(role_query)
        role = role_result.scalar_one_or_none()
        
        if not role:
            raise EntityNotFoundException(entity_name="Role", entity_id=role_name)
        
        # Find and delete user role assignment
        query = select(UserGroupMember).filter(
            UserGroupMember.user_id == user_id,
            UserGroupMember.user_group_id == role.id
        )
        result = await db.execute(query)
        user_role = result.scalar_one_or_none()
        
        if not user_role:
            return False
        
        await db.delete(user_role)
        await db.commit()
        
        # Invalidate user permissions cache
        await self.invalidation_service.invalidate_user_permissions(user_id)
        
        return True
    
    # ==================== SESSION MANAGEMENT ====================
    
    async def create_user_session(self, user_id: str, session_data: Dict[str, Any], db: AsyncSession) -> str:
        """
        Create a user session.
        Cache: 60 minutes for session data
        """
        session_id = str(uuid.uuid4())
        
        session = UserSession(
            id=session_id,
            user_id=user_id,
            data=session_data,
            expires_at=datetime.utcnow() + timedelta(hours=24),
            is_active=True,
        )
        
        db.add(session)
        await db.commit()
        
        # Cache session data
        session_cache_key = CacheKeys.user_session(session_id)
        await self.cache_service.set(session_cache_key, session_data, CacheTTL.USER_SESSION)
        
        return session_id
    
    async def get_user_session(self, session_id: str, db: AsyncSession) -> Optional[Dict[str, Any]]:
        """
        Get user session data.
        Cache: 60 minutes
        """
        # Try cache first
        session_cache_key = CacheKeys.user_session(session_id)
        cached = await self.cache_service.get(session_cache_key)
        if cached:
            return cached
        
        # Get session from database
        query = select(UserSession).filter(
            UserSession.id == session_id,
            UserSession.is_active == True,
            UserSession.expires_at > datetime.utcnow()
        )
        result = await db.execute(query)
        session = result.scalar_one_or_none()
        
        if session:
            # Cache session data
            await self.cache_service.set(session_cache_key, session.data, CacheTTL.USER_SESSION)
            return session.data
        
        return None
    
    async def update_user_session(self, session_id: str, session_data: Dict[str, Any], db: AsyncSession) -> bool:
        """Update user session data."""
        query = select(UserSession).filter(UserSession.id == session_id)
        result = await db.execute(query)
        session = result.scalar_one_or_none()
        
        if not session:
            return False
        
        session.data = session_data
        session.updated_at = datetime.utcnow()
        await db.commit()
        
        # Update cache
        session_cache_key = CacheKeys.user_session(session_id)
        await self.cache_service.set(session_cache_key, session_data, CacheTTL.USER_SESSION)
        
        return True
    
    async def delete_user_session(self, session_id: str, db: AsyncSession) -> bool:
        """Delete user session."""
        query = select(UserSession).filter(UserSession.id == session_id)
        result = await db.execute(query)
        session = result.scalar_one_or_none()
        
        if not session:
            return False
        
        session.is_active = False
        await db.commit()
        
        # Remove from cache
        session_cache_key = CacheKeys.user_session(session_id)
        await self.cache_service.delete(session_cache_key)
        
        return True
    
    # ==================== USER GROUPS MANAGEMENT ====================
    
    async def get_user_groups(self, db: AsyncSession) -> List[UserGroup]:
        """Get all user groups (roles)."""
        query = select(UserGroup).order_by(UserGroup.name)
        result = await db.execute(query)
        return list(result.scalars().all())
    
    async def create_user_group(self, name: str, description: str, db: AsyncSession) -> UserGroup:
        """
        Create a new user group (role).
        Cache Invalidation: Clears role-related caches
        """
        # Check if group already exists
        existing_query = select(UserGroup).filter(UserGroup.name == name)
        existing_result = await db.execute(existing_query)
        if existing_result.scalar_one_or_none():
            raise EntityAlreadyExistsException(entity_name="UserGroup", conflict_field="name")
        
        # Create user group
        user_group = UserGroup(name=name, description=description)
        db.add(user_group)
        await db.commit()
        await db.refresh(user_group)
        
        # Invalidate role-related caches
        await self.invalidation_service.invalidate_role(str(user_group.id))
        
        return user_group
    
    async def delete_user_group(self, group_id: str, db: AsyncSession) -> bool:
        """
        Delete a user group (role).
        Cache Invalidation: Clears role-related caches
        """
        query = select(UserGroup).filter(UserGroup.id == group_id)
        result = await db.execute(query)
        user_group = result.scalar_one_or_none()
        
        if not user_group:
            raise EntityNotFoundException(entity_name="UserGroup", entity_id=group_id)
        
        await db.delete(user_group)
        await db.commit()
        
        # Invalidate role-related caches
        await self.invalidation_service.invalidate_role(group_id)
        
        return True
    
    # ==================== CACHE MANAGEMENT ====================
    
    async def clear_user_cache(self, user_id: str) -> int:
        """Clear all cache entries for a specific user."""
        return await self.invalidation_service.invalidate_user(user_id)
    
    async def clear_session_cache(self, session_id: str) -> bool:
        """Clear session cache."""
        session_cache_key = CacheKeys.user_session(session_id)
        return await self.cache_service.delete(session_cache_key)
    
    async def get_cache_stats(self) -> Dict[str, Any]:
        """Get authentication-related cache statistics."""
        stats = await self.cache_service.get_stats()

        auth_stats = {
            "cache_enabled": stats.get("enabled", False),
            "cache_status": stats.get("status", "unknown"),
            "auth_keys": {},
            "total_auth_keys": 0,
        }

        if "key_counts" in stats:
            key_counts = stats["key_counts"]
            for pattern, count in key_counts.items():
                if any(keyword in pattern for keyword in ["auth", "user", "session", "token"]):
                    auth_stats["auth_keys"][pattern] = count
                    auth_stats["total_auth_keys"] += count

        return auth_stats

    # ==================== PASSWORD RESET ====================

    async def generate_password_reset_token(self, user_id: str, db: AsyncSession, ttl_hours: int = 1) -> str:
        """
        Generate a password reset token for the given user, store its hash in DB,
        and return the plaintext token (to be sent via email).

        Returns:
            Plaintext token string to be included in the reset link.
        """
        import secrets
        import uuid

        # Generate a secure random token (32 bytes, URL-safe)
        raw_token = secrets.token_urlsafe(32)

        # Create and store hashed token
        reset_token = PasswordResetToken.create_token(user_id=user_id, token=raw_token, ttl_hours=ttl_hours)
        db.add(reset_token)
        await db.commit()
        await db.refresh(reset_token)

        logger.info(f"Password reset token generated for user {user_id}")

        return raw_token

    async def verify_password_reset_token(self, token: str, db: AsyncSession) -> Optional[User]:
        """
        Verify a password reset token: look up the hash, check expiry, and return the user if valid.
        """
        import hashlib

        token_hash = hashlib.sha256(token.encode()).hexdigest()

        query = select(PasswordResetToken).filter(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > datetime.now(timezone.utc)
        ).options(selectinload(PasswordResetToken.user))

        result = await db.execute(query)
        reset_record = result.scalar_one_or_none()

        if not reset_record:
            return None

        # Token valid; return the associated user
        return reset_record.user

    async def reset_password(self, user_id: str, new_password: str, db: AsyncSession) -> bool:
        """
        Reset a user's password to a new value (already validated).
        Also invalidates all existing refresh tokens/sessions (log out all devices).
        """
        # Hash the new password
        new_hashed_password = get_password_hash(new_password)

        # Update user's password
        user = await self.get_user_by_id(user_id, db)
        if not user:
            return False

        user.hashed_password = new_hashed_password
        user.password_changed_at = datetime.now(timezone.utc) if hasattr(user, 'password_changed_at') else None

        # Invalidate all user sessions (delete from DB)
        # We'll delete all UserSession entries for this user
        await db.execute(
            delete(UserSession).where(UserSession.user_id == user_id)
        )

        # Also clear cached tokens
        await self.invalidation_service.invalidate_user(user_id)

        await db.commit()

        logger.info(f"Password reset successful for user {user_id}. All sessions invalidated.")

        return True

    # ==================== SSO CREDENTIALS ====================

    async def get_sso_credentials(self, hospital_id: str, db: AsyncSession) -> List[Dict[str, Any]]:
        """
        Get SSO credentials for all active users in a hospital.
        Used by RIS/PACS integration to fetch user credentials.

        Returns:
            List of user dicts with user_id, email, full_name, roles, permissions, is_active.
        """
        # Query all active users for the given hospital
        query = select(User).filter(
            User.hospital_id == hospital_id,
            User.is_active == True
        ).options(selectinload(User.roles), selectinload(User.group_memberships))

        result = await db.execute(query)
        users = result.scalars().all()

        credentials_list = []
        for user in users:
            # Get roles via group memberships
            role_names = [group.name for group in user.groups] if hasattr(user, 'groups') else []

            # Get permissions via RBAC service
            permissions = await self.get_user_permissions_list(str(user.id), db)

            credentials_list.append({
                "user_id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "roles": role_names,
                "permissions": permissions,
                "is_active": user.is_active,
            })

        return credentials_list


# Global auth service instance
auth_service = AuthService()