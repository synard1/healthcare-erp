import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    department = Column(String(255), nullable=True)
    
    # Multi-tenancy Isolation Rule
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=True, index=True)
    
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    @property
    def name(self) -> str:
        return self.full_name
    
    # RBAC Inter-domain relationship (单向，不定义back_populates避免循环导入)
    roles = relationship("Role", secondary="user_roles", lazy="selectin")

    # Activity logs
    activity_logs = relationship("ActivityLog", back_populates="user", cascade="all, delete-orphan")

    # Staff reference (optional - staff may exist without user account)
    staff = relationship("Staff", back_populates="user", uselist=False)

    # Password reset tokens
    password_reset_tokens = relationship("PasswordResetToken", back_populates="user", cascade="all, delete-orphan")

    # User sessions
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")

    # RBAC group memberships (for simple role/group-based auth)
    group_memberships = relationship("UserGroupMember", back_populates="user", cascade="all, delete-orphan")

    # Shopping carts
    carts = relationship("Cart", back_populates="user", cascade="all, delete-orphan")

    # Orders created by this user
    orders_created = relationship("Order", foreign_keys="Order.ordered_by", back_populates="ordered_by_user", cascade="all, delete-orphan")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=True, index=True)
    action = Column(String(100), nullable=False)
    details = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

    user = relationship("User", back_populates="activity_logs")
