"""
Integration Domain Schemas
Pydantic models for integration endpoints.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict, validator


# ==================== API Key Schemas ====================

class APIKeyCreateRequest(BaseModel):
    """Request to create a new API key."""
    name: str = Field(..., min_length=1, max_length=100, description="Human-readable name")
    permissions: List[str] = Field(..., min_items=1, description="List of permissions")
    expires_days: Optional[int] = Field(90, ge=1, le=365, description="Expiry in days (None for permanent)")

    model_config = ConfigDict(from_attributes=True)


class APIKeyResponse(BaseModel):
    """API key response (includes plaintext key on creation only)."""
    id: UUID
    name: str
    key_prefix: str
    hospital_id: UUID
    permissions: List[str]
    is_active: bool
    expires_at: Optional[datetime] = None
    last_used_at: Optional[datetime] = None
    created_at: datetime
    # Plaintext key only present on creation response
    plaintext_key: Optional[str] = Field(None, description="Only present in create response")

    model_config = ConfigDict(from_attributes=True)


class APIKeyRotateRequest(BaseModel):
    """Request to rotate an API key."""
    reason: Optional[str] = Field(None, description="Reason for rotation")


# ==================== Webhook Configuration Schemas ====================

class WebhookConfigCreateRequest(BaseModel):
    """Request to create a webhook configuration."""
    event_type: str = Field(..., min_length=1, max_length=100, description="Event type pattern")
    target_url: str = Field(..., min_length=10, description="Webhook endpoint URL")
    secret: Optional[str] = Field(None, min_length=32, description="HMAC secret for signatures (min 32 chars)")
    is_active: bool = Field(True, description="Whether webhook is enabled")
    retry_policy: Optional[Dict[str, Any]] = Field(None, description="Retry policy overrides")

    @validator('target_url')
    def validate_url_scheme(cls, v):
        """Ensure HTTPS in production (allow HTTP for localhost in dev)."""
        import os
        from app.core.config import settings

        if settings.ENVIRONMENT == 'production' and not v.startswith('https://'):
            raise ValueError('HTTPS required for webhook URLs in production')
        return v

    model_config = ConfigDict(from_attributes=True)


class WebhookConfigUpdateRequest(BaseModel):
    """Request to update a webhook configuration."""
    target_url: Optional[str] = Field(None, min_length=10)
    secret: Optional[str] = Field(None, min_length=32)
    is_active: Optional[bool] = None
    retry_policy: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class WebhookConfigResponse(BaseModel):
    """Webhook configuration response (never includes secret)."""
    id: UUID
    hospital_id: UUID
    event_type: str
    target_url: str
    is_active: bool
    retry_policy: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WebhookTestRequest(BaseModel):
    """Request to test a webhook endpoint."""
    target_url: Optional[str] = Field(None, description="Override target URL")
    payload: Optional[Dict[str, Any]] = Field(None, description="Custom payload")

    model_config = ConfigDict(from_attributes=True)


# ==================== SSO / Credential Schemas ====================

class SSOCredentialsResponse(BaseModel):
    """Response containing SSO credentials for external system."""
    sso_url: str = Field(..., description="SSO initiation URL")
    saml_entity_id: Optional[str] = Field(None, description="SAML entity ID")
    saml_acs_url: Optional[str] = Field(None, description="Assertion Consumer Service URL")
    saml_certificate: Optional[str] = Field(None, description="X.509 certificate (PEM format)")
    jwks_uri: Optional[str] = Field(None, description="JWKS endpoint for OIDC")
    client_id: Optional[str] = Field(None, description="OAuth2 client ID")
    client_secret: Optional[str] = Field(None, description="OAuth2 client secret (only on creation)")
    instructions: Optional[str] = Field(None, description="Human-readable setup instructions")

    model_config = ConfigDict(from_attributes=True)


class LicenseValidationRequest(BaseModel):
    """Request to validate a license from external system."""
    user_id: str = Field(..., min_length=1)
    product_code: str = Field(..., min_length=1)

    model_config = ConfigDict(from_attributes=True)


class LicenseValidationResponse(BaseModel):
    """Response from license validation."""
    valid: bool
    license_id: Optional[UUID] = None
    plan: Optional[str] = None
    seats_remaining: Optional[int] = None
    expires_at: Optional[datetime] = None
    message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class WebhookSignatureVerifyRequest(BaseModel):
    """Request to verify a webhook signature."""
    payload: str = Field(..., description="Raw webhook payload (string)")
    signature: str = Field(..., description="Signature header value (e.g., 'sha256=...')")
    secret: str = Field(..., description="HMAC secret")

    model_config = ConfigDict(from_attributes=True)


class WebhookSignatureVerifyResponse(BaseModel):
    """Response from signature verification."""
    valid: bool
    algorithm: Optional[str] = None
    timestamp: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
