"""
License Validation Middleware - FastAPI dependency for product license enforcement.
Provides RequireLicense dependency to protect endpoints requiring specific product licenses.
"""

import json
import logging
from typing import Optional, Callable
from fastapi import Request, HTTPException, Depends
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.domain.users.models import User
from app.domain.licenses.services import LicenseService

logger = logging.getLogger(__name__)


class RequireLicense:
    """
    FastAPI dependency that enforces the current user has an active license for a specific product.

    Usage in endpoint:
        @router.get("/radiology/studies", dependencies=[Depends(RequireLicense("radiology"))])

    With minimum tier requirement:
        @router.get("/enterprise/reports", dependencies=[Depends(RequireLicense("reporting", min_tier=3))])
    """

    def __init__(self, product_code: str, min_plan_tier: int = 1):
        """
        Initialize license requirement.

        Args:
            product_code: Product code/identifier that must be licensed
            min_plan_tier: Minimum plan tier level required (1=Basic, 2=Pro, 3=Enterprise, etc.)
        """
        self.product_code = product_code
        self.min_plan_tier = min_plan_tier

    async def __call__(
        self,
        request: Request,
        current_user: User = Depends(lambda: None),  # Will be replaced by actual dependency
        db: AsyncSession = Depends(get_db)
    ) -> bool:
        """
        Check if the current user has the required license.

        Returns True if license is valid.
        Raises HTTPException 403 if license check fails.
        """
        # Import get_current_user here to avoid circular import
        from app.core.dependencies import get_current_user
        current_user = await get_current_user(request, db)

        # Superadmin bypass
        if hasattr(current_user, 'roles'):
            role_names = [r.name for r in current_user.roles]
            if "superadmin" in role_names:
                return True

        # Hospital admin bypass (they have full access to their hospital's licensed products)
        # The actual product check will be done via validate_access which knows about hospital
        # But hospital_admin role bypasses restriction to allow administrative visibility
        if hasattr(current_user, 'roles'):
            role_names = [r.name for r in current_user.roles]
            if "hospital_admin" in role_names:
                # Hospital admin can proceed; final check still validates license via service
                pass

        if not current_user.hospital_id:
            logger.warning(f"User {current_user.id} missing hospital_id - cannot validate license")
            raise HTTPException(
                status_code=403,
                detail="User not associated with a hospital - license required"
            )

        # Fast cache check: get user's licensed product codes from cache
        cache_key = f"user_licenses:{current_user.id}"
        try:
            cached = await hybrid_cache_service.get(cache_key)
            if cached:
                cached_data = json.loads(cached) if isinstance(cached, str) else cached
                licensed_product_codes = set(cached_data.get("products", []))
                if self.product_code not in licensed_product_codes:
                    logger.debug(f"User {current_user.id} product {self.product_code} not in cached licenses")
                    raise HTTPException(
                        status_code=403,
                        detail=f"Active license required for product: {self.product_code}"
                    )
                # Cache hit shows product is licensed; we still need to check tier if required
                if self.min_plan_tier > 1:
                    # Cache may not have tier info; fall through to DB check
                    pass
                else:
                    # Cache confirms access
                    return True
        except Exception as e:
            logger.debug(f"Cache lookup failed (non-critical): {e}")
            # Continue to DB validation

        # DB validation via LicenseService (includes its own caching)
        try:
            license = await LicenseService.validate_access(
                db=db,
                user_id=current_user.id,
                hospital_id=current_user.hospital_id,
                product_code=self.product_code
            )
        except Exception as e:
            logger.error(f"License validation error for user {current_user.id}, product {self.product_code}: {e}")
            raise HTTPException(
                status_code=500,
                detail="License validation service error"
            )

        if not license:
            raise HTTPException(
                status_code=403,
                detail=f"No active license for product: {self.product_code}"
            )

        # Check tier requirement if specified
        if self.min_plan_tier > 1:
            plan = license.get("plan") if isinstance(license, dict) else None
            if plan:
                tier_level = plan.get("tier_level") if isinstance(plan, dict) else getattr(plan, "tier_level", 1)
                if tier_level < self.min_plan_tier:
                    raise HTTPException(
                        status_code=403,
                        detail=f"Minimum tier {self.min_plan_tier} required; current license tier is {tier_level}"
                    )

        # Attach license to request state for downstream use
        request.state.license = license

        return True


def require_license(product_code: str, min_tier: int = 1) -> RequireLicense:
    """
    Factory function to create RequireLicense dependency.
    Provides cleaner syntax in endpoint definitions.

    Example:
        @router.get("/reports", dependencies=[Depends(require_license("reporting", min_tier=2))])
    """
    return RequireLicense(product_code=product_code, min_plan_tier=min_tier)


# Alternative: function-based dependency for direct use
async def verify_license(
    product_code: str,
    request: Request,
    current_user: User = None,
    db: AsyncSession = Depends(get_db)
) -> bool:
    """
    Standalone function dependency to verify license for a product.
    Can be used directly in endpoint signatures.
    """
    dependency = RequireLicense(product_code)
    return await dependency(request, current_user, db)
