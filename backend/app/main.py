from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.config import settings
from app.core.middleware.rate_limit_headers import RateLimitHeadersMiddleware
from app.core.rate_limiter import limiter, rate_limit_exceeded_handler
from app.core.dependencies_rate_limit import global_rate_limit_dependency
from app.core.exceptions import (
    EntityNotFoundException,
    InvalidCredentialsException,
    EntityAlreadyExistsException,
    ForbiddenException,
    InvalidStateTransitionException
)
from app.core.monitoring import PerformanceMonitoringMiddleware
from app.core.error_tracking import ErrorTrackingMiddleware
from app.middleware.database_router import DatabaseRouterMiddleware
from app.core.middleware.tenant_isolation import TenantIsolationMiddleware
from app.core.middleware.activity_logging import ActivityLoggingMiddleware
import logging
import asyncio
import sys

# Ensure all models are imported and registered with SQLAlchemy before initializing anything else
import app.database

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

@app.on_event("startup")
async def startup_event():
    """Initialize Supabase client and Redis on startup"""
    from app.core.supabase_client import init_db_connection
    from app.domain.rbac.cache.redis_client import redis_manager
    from app.core.config import settings
    from app.database.router import database_router
    from app.core.webhooks.models import WebhookEvent  # Ensure model is registered
    from app.core.webhooks.dispatcher import WebhookDispatcher
    from app.core.database import get_async_session_maker

    # Initialize Database Router
    try:
        await database_router.initialize()
        logger.info("Database router initialized successfully")
    except Exception as e:
        logger.error(f"Database router initialization failed: {e}")

    # Initialize Supabase connection
    try:
        method = init_db_connection(enable_direct=False)
        logger.info(f"Database connected via: {method}")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        if settings.USE_MOCK_DATA:
            logger.info("Using mock data mode")
        else:
            logger.warning("API will return errors for database operations")

    # Initialize Redis cache
    if settings.CACHE_ENABLED:
        try:
            await redis_manager.initialize()
            if redis_manager.is_connected():
                logger.info(f"Redis cache connected: {settings.REDIS_URL or f'{settings.REDIS_HOST}:{settings.REDIS_PORT}'}")
            else:
                logger.warning("Redis connection failed. Cache will be disabled.")
        except Exception as e:
            logger.warning(f"Redis initialization error: {e}. Cache will be disabled.")
    else:
        logger.info("Cache disabled by configuration")

    # Start webhook dispatcher background processor
    try:
        from app.core.webhooks import webhook_dispatcher as _webhook_dispatcher
        if _webhook_dispatcher is None:
            _webhook_dispatcher = WebhookDispatcher(get_async_session_maker)
        await _webhook_dispatcher.start()
        logger.info("Webhook dispatcher started")
    except Exception as e:
        logger.warning(f"Webhook dispatcher failed to start: {e}")

    # Inventory API client is lazy-initialized on first use via dependency injection
    logger.info("Inventory integration configured (API client, lazy init)")

@app.on_event("shutdown")
async def shutdown_event():
    """Close connections on shutdown"""
    from app.domain.rbac.cache.redis_client import close_redis_connections

    await close_redis_connections()
    logger.info("Redis connections closed")

# --- Middleware Stack (order matters: last added = first executed) ---

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.DEBUG else settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    # Add Vary: Origin header for proper caching
    # This is automatically handled by CORSMiddleware when allow_origins is not ["*"]
)

# Database routing (harus sebelum error tracking)
app.add_middleware(DatabaseRouterMiddleware)

# Performance monitoring (adds X-Request-ID and X-Response-Time headers)
app.add_middleware(PerformanceMonitoringMiddleware)

# Error tracking (captures all unhandled exceptions)
app.add_middleware(ErrorTrackingMiddleware)

# Tenant isolation (enforces multi-tenancy)
app.add_middleware(TenantIsolationMiddleware)

# Activity logging (tracks user actions)
app.add_middleware(ActivityLoggingMiddleware)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Rate limit headers (adds X-RateLimit-* to responses)
if hasattr(app.state, 'limiter'):
    app.add_middleware(RateLimitHeadersMiddleware, limiter=limiter)

# Rate limiting is now applied via global_rate_limit_dependency to all routers

# --- Exception Handlers ---

@app.exception_handler(EntityNotFoundException)
async def not_found_exception_handler(request: Request, exc: EntityNotFoundException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

@app.exception_handler(InvalidStateTransitionException)
async def invalid_state_transition_exception_handler(request: Request, exc: InvalidStateTransitionException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

@app.exception_handler(InvalidCredentialsException)
async def invalid_credentials_exception_handler(request: Request, exc: InvalidCredentialsException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=exc.headers)

@app.exception_handler(EntityAlreadyExistsException)
async def conflict_exception_handler(request: Request, exc: EntityAlreadyExistsException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

@app.exception_handler(ForbiddenException)
async def forbidden_exception_handler(request: Request, exc: ForbiddenException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

# --- Routers ---

# CORE DOMAIN ROUTERS ONLY (Ultra-thin Core API)
# These serve the Core Platform functionality - shared across all products
from app.domain.tenants.router import router as tenants_router
from app.domain.users.router import router as users_router
from app.domain.auth.router import router as auth_router
from app.domain.rbac.router import router as rbac_router
from app.domain.products.router import router as products_router
from app.domain.licenses.router import router as licenses_router
from app.domain.vendors.router import router as vendors_router
from app.domain.departments.router import router as departments_router
from app.domain.rooms.router import router as rooms_router
from app.domain.tariffs.router import router as tariffs_router
from app.domain.patients.router import router as patients_router
from app.domain.staff.router import router as staff_router
from app.domain.attendance.router import router as attendance_router
from app.domain.shifts.router import router as shifts_router
from app.domain.integration.router import router as integration_router
from app.domain.inventory_items.router import router as inventory_items_router
from app.core.health import router as health_router
from app.core.db_optimization_router import router as db_optimization_router
from app.routers.database_health import router as database_health_router

# Include core routers
app.include_router(tenants_router, prefix=f"{settings.API_V1_STR}/tenants", tags=["tenants"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(users_router, prefix=f"{settings.API_V1_STR}/users", tags=["users"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(auth_router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(rbac_router, prefix=f"{settings.API_V1_STR}", tags=["rbac"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(products_router, prefix=f"{settings.API_V1_STR}/products", tags=["products"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(licenses_router, prefix=f"{settings.API_V1_STR}/licenses", tags=["licenses"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(vendors_router, prefix=f"{settings.API_V1_STR}/vendors", tags=["vendors"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(departments_router, prefix=f"{settings.API_V1_STR}/departments", tags=["departments"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(rooms_router, prefix=f"{settings.API_V1_STR}/rooms", tags=["rooms"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(tariffs_router, prefix=f"{settings.API_V1_STR}/tariffs", tags=["tariffs"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(patients_router, prefix=f"{settings.API_V1_STR}/patients", tags=["patients"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(staff_router, prefix=f"{settings.API_V1_STR}/staff", tags=["staff"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(attendance_router, prefix=f"{settings.API_V1_STR}/attendance", tags=["attendance"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(shifts_router, prefix=f"{settings.API_V1_STR}/shifts", tags=["shifts"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(integration_router, prefix=f"{settings.API_V1_STR}/integration", tags=["integration"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(inventory_items_router, prefix=f"{settings.API_V1_STR}", dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(health_router, prefix=f"{settings.API_V1_STR}/monitoring", tags=["monitoring"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(db_optimization_router, prefix=f"{settings.API_V1_STR}/db-optimization", tags=["database", "optimization"], dependencies=[Depends(global_rate_limit_dependency)])
app.include_router(database_health_router, prefix=f"{settings.API_V1_STR}", tags=["database"], dependencies=[Depends(global_rate_limit_dependency)])

# REMOVED PRODUCT-SPECIFIC ROUTERS (will be in separate services):
# - invoices_router → RIS Service
# - orders_router → Inventory Service
# - bundles_router → Product Management Service
# - ai_router → AI Service
# - payments_router → Billing Service
# - admin_router → Admin Dashboard Service (system metrics will move there)
# - sso_auth_router → Consolidated into auth_router

logger.info(
    f"Core API initialized with {len(app.routes)} routes. "
    f"Using database: {settings.SQLALCHEMY_DATABASE_URI.split('@')[-1] if '@' in settings.SQLALCHEMY_DATABASE_URI else settings.SQLALCHEMY_DATABASE_URI}"
)
