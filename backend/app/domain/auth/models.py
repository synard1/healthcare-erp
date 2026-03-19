"""
Authentication domain models for password reset, user sessions, and simple RBAC groups.
"""

import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base


class PasswordResetToken(Base):
    """
    Password reset token model for secure password reset flow.

    Stores hashed version of reset token (not plaintext) for security.
    Tokens are single-use and have a 1-hour expiry.
    """
    __tablename__ = "password_reset_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False, index=True)  # SHA256 hash of the token
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    used_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationship
    user = relationship("User", back_populates="password_reset_tokens")

    @classmethod
    def create_token(cls, user_id: str, token: str, ttl_hours: int = 1) -> "PasswordResetToken":
        """Factory method to create a new password reset token."""
        import hashlib
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)

        return cls(
            user_id=uuid.UUID(user_id) if isinstance(user_id, str) else user_id,
            token_hash=token_hash,
            expires_at=expires_at
        )

    def is_valid(self) -> bool:
        """Check if the token is still valid (not expired and not used)."""
        now = datetime.now(timezone.utc)
        return self.used_at is None and self.expires_at > now

    def mark_used(self):
        """Mark the token as used."""
        self.used_at = datetime.now(timezone.utc)


class UserSession(Base):
    """
    User session tracking for active user sessions.
    Optional, can be used for audit or forced logout.
    """
    __tablename__ = "user_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token_hash = Column(String(64), nullable=False, index=True)  # Hash of refresh token
    data = Column(Text, nullable=True)  # JSON string with session metadata
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationship
    user = relationship("User", back_populates="sessions")

    @classmethod
    def create_session(cls, user_id: str, refresh_token: str, session_data: Optional[Dict] = None, ttl_days: int = 7) -> "UserSession":
        """Factory to create a new user session."""
        import hashlib
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        expires_at = datetime.now(timezone.utc) + timedelta(days=ttl_days)

        return cls(
            user_id=uuid.UUID(user_id) if isinstance(user_id, str) else user_id,
            session_token_hash=token_hash,
            expires_at=expires_at,
            data=json.dumps(session_data) if session_data else None
        )


class UserGroup(Base):
    """
    Simple role/group model for RBAC.
    Maps to 'roles' table in some schemas; here called UserGroup to avoid confusion.
    """
    __tablename__ = "user_groups"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(String(500), nullable=True)
    is_system = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships via many-to-many
    members = relationship("UserGroupMember", back_populates="group", cascade="all, delete-orphan")


class UserGroupMember(Base):
    """
    Junction table: user <-> user_group (role assignment)
    """
    __tablename__ = "user_group_members"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    user_group_id = Column(UUID(as_uuid=True), ForeignKey("user_groups.id", ondelete="CASCADE"), primary_key=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="group_memberships")
    group = relationship("UserGroup", back_populates="members")


# Extend existing models with new relationships:

# In app/domain/users/models.py, add to User class:
#   sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
#   group_memberships = relationship("UserGroupMember", back_populates="user", cascade="all, delete-orphan")
#
# In UserGroup, add:
#   members = relationship("UserGroupMember", back_populates="group", cascade="all, delete-orphan")
