import os
import logging
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    PROJECT_NAME: str = "Hospital SaaS ERP"
    API_V1_STR: str = "/api/v1"

    # Debug mode
    DEBUG: bool = False

    # Mock data - when false, API returns error if DB fails instead of mock data
    USE_MOCK_DATA: bool = False

    # Auth Provider Config (local or supabase)
    AUTH_PROVIDER: str = "supabase"
    SUPABASE_URL: str  # Required: Supabase project URL
    SUPABASE_JWT_SECRET: str  # Required: JWT secret from Supabase Auth settings

    # JWT Auth (Local provider mode - NOT used with Supabase)
    # Note: These are REQUIRED if AUTH_PROVIDER=local, but we recommend Supabase
    SECRET_KEY: Optional[str] = None  # Will be validated based on AUTH_PROVIDER
    REFRESH_SECRET_KEY: Optional[str] = None  # If not set, uses SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15  # 15 minutes for access tokens
    REFRESH_TOKEN_EXPIRE_DAYS: int = (
        7  # 7 days for refresh tokens (default for "remember me")
    )
    REFRESH_TOKEN_SHORT_EXPIRE_HOURS: int = (
        1  # 1 hour for session-only (no "remember me")
    )

    # Database
    DATABASE_URL: Optional[str] = None  # Set via DATABASE_URL env var (legacy hospital_erp DB)
    CORE_DATABASE_URL: Optional[str] = None  # Set via CORE_DATABASE_URL env var (core_db)
    POSTGRES_USER: str = "postgres"  # Default, can be overridden
    POSTGRES_PASSWORD: str = ""  # MUST be set via env var
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: str = "5432"
    POSTGRES_DB: str = "hospital_erp"

    # Inventory Integration (API-based, JWT token forwarding)
    INVENTORY_API_URL: Optional[str] = None  # e.g., http://localhost:8001
    INVENTORY_API_TIMEOUT: int = 30  # seconds

    # Gemini AI
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_BASE_URL: Optional[str] = None
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemma-3-27b-it")

    # CORS Configuration
    # Default allows localhost:5173 for development. Set via env var in prod.
    # Example: CORS_ALLOWED_ORIGINS='["https://myhospital.com","https://admin.hospital.com"]'
    CORS_ALLOWED_ORIGINS: list[str] = ["http://localhost:5173"]

    # Redis Cache Configuration
    CACHE_ENABLED: bool = True
    REDIS_URL: Optional[str] = None
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None

    # Inter-Service Authentication (for Inventory sync)
    # MUST be set via HOSPITAL_ERP_API_KEY env var - no default
    HOSPITAL_ERP_API_KEY: str = ""

    # Rate Limiting
    RATE_LIMITING_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "100/minute"  # Default for unauthenticated endpoints
    RATE_LIMIT_AUTHENTICATED: str = "1000/15minute"  # Default per-tenant limit

    # Email/SMTP Configuration
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: Optional[str] = None
    SMTP_FROM_NAME: Optional[str] = None
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False
    EMAIL_ENABLED: bool = False  # Set to True to enable actual email sending

    # Memory Cache Configuration
    CACHE_STRATEGY: str = "hybrid"  # hybrid|memory|redis|none
    MEMORY_CACHE_MAX_SIZE: int = 1000
    MEMORY_CACHE_DEFAULT_TTL: int = 300
    CACHE_WARM_ON_STARTUP: bool = True

    # Multi-Tenant Migration Feature Flag
    # Set to True to use the new 'tenants' table, False to use legacy 'hospitals' table
    USE_TENANTS_TABLE: bool = True  # Phase 3: Enable tenant table routing

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        # Prefer CORE_DATABASE_URL for core platform database (multi-tenant core)
        if self.CORE_DATABASE_URL:
            url = self.CORE_DATABASE_URL
        elif self.DATABASE_URL:
            url = self.DATABASE_URL
        else:
            # Fallback to connection parts
            return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

        # Ensure proper asyncpg scheme
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=True, extra="ignore"
    )

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._validate_required_settings()

    def _validate_required_settings(self):
        """Validate that all required settings are present."""
        errors = []

        # SUPABASE_URL and SUPABASE_JWT_SECRET are always required now
        if not self.SUPABASE_URL:
            errors.append("SUPABASE_URL is required")
        if not self.SUPABASE_JWT_SECRET:
            errors.append("SUPABASE_JWT_SECRET is required")

        # HOSPITAL_ERP_API_KEY is required for inter-service auth
        if not self.HOSPITAL_ERP_API_KEY:
            errors.append("HOSPITAL_ERP_API_KEY is required")

        # Validate based on auth provider
        if self.AUTH_PROVIDER == "local" and not self.SECRET_KEY:
            errors.append("SECRET_KEY is required when AUTH_PROVIDER=local")

        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")


settings = Settings()
logger.info(
    f"Configuration loaded successfully. AUTH_PROVIDER: {settings.AUTH_PROVIDER}"
)
