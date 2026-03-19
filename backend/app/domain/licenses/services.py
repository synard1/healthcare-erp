"""
LicenseService - Business logic for license lifecycle and seat management.
Provides CRUD operations, atomic seat assignment with advisory locks, and cached validation.
"""

from typing import List, Optional, Set, Dict, Any
from uuid import UUID
from datetime import date, datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, text as sql_text, and_
from sqlalchemy.exc import IntegrityError
import logging

# Database session is passed as parameter to service methods (dependency injection)
from app.core.cache.hybrid_cache import hybrid_cache_service
from app.domain.rbac.models import Product, ProductPlan
from .models import License, SeatAssignment
from app.domain.tenants.models import Hospital
from app.domain.users.models import User
from app.domain.orders.models import OrderItem
from app.core.exceptions import (
    ConflictException,
    EntityNotFoundException,
    ForbiddenException,
    InvalidStateTransitionException,
)

# Module-level logger
logger = logging.getLogger(__name__)

# Cache TTL constants (seconds)
LICENSE_TTL = 300  # 5 minutes
USER_LICENSES_TTL = 300  # 5 minutes
SEAT_ASSIGNMENTS_TTL = 300  # 5 minutes


def _cache_key_license(license_id: str) -> str:
    """Generate cache key for a specific license."""
    return f"license:{license_id}"


def _cache_key_hospital_product(hospital_id: str, product_id: str) -> str:
    """Generate cache key for hospital-product license lookup."""
    return f"license:hospital:{hospital_id}:product:{product_id}"


def _cache_key_user_licenses(user_id: str) -> str:
    """Generate cache key for user's licensed products set."""
    return f"user_licenses:{user_id}"


def _cache_key_seat_assignments(license_id: str) -> str:
    """Generate cache key for license seat assignments."""
    return f"seats:{license_id}"


async def _invalidate_license_caches(license: License) -> None:
    """
    Invalidate all cache entries related to a license.
    Called after mutations to ensure consistency.
    """
    cache_keys = [
        _cache_key_license(str(license.id)),
        _cache_key_hospital_product(str(license.hospital_id), str(license.product_id)),
        _cache_key_user_licenses(str(license.hospital_id)),  # All users in hospital
        _cache_key_seat_assignments(str(license.id)),
    ]

    for key in cache_keys:
        try:
            await hybrid_cache_service.delete(key)
        except Exception as e:
            logger.warning(f"Failed to invalidate cache key {key}: {e}")

    # Also invalidate pattern for any derived access cache keys
    try:
        await hybrid_cache_service.invalidate_pattern(
            f"license_access:*:{license.product_id}"
        )
    except Exception as e:
        logger.warning(f"Failed to invalidate pattern: {e}")

    logger.info("Invalidated license caches", license_id=str(license.id))


async def _invalidate_seat_caches(license_id: UUID, user_id: UUID) -> None:
    """
    Invalidate seat-related cache entries.
    Called after seat assignment or revocation.
    """
    cache_keys = [
        _cache_key_seat_assignments(str(license_id)),
        _cache_key_user_licenses(str(user_id)),
    ]

    for key in cache_keys:
        try:
            await hybrid_cache_service.delete(key)
        except Exception as e:
            logger.warning(f"Failed to invalidate seat cache key {key}: {e}")

    logger.info(
        "Invalidated seat caches", license_id=str(license_id), user_id=str(user_id)
    )


class LicenseService:
    """Service for license management with atomic seat assignment and caching."""

    def __init__(self):
        self.cache_service = hybrid_cache_service

    # ==================== LICENSE CRUD ====================

    async def get_license(
        self, db: AsyncSession, license_id: UUID
    ) -> Optional[License]:
        """
        Get a license by ID.

        Args:
            db: Database session
            license_id: License UUID

        Returns:
            License object if found and active, None otherwise
        """
        cache_key = _cache_key_license(str(license_id))

        # Try cache first
        cached = await self.cache_service.get(cache_key)
        if cached:
            logger.debug("License cache hit", license_id=str(license_id))
            return cached

        # DB query
        stmt = select(License).where(
            License.id == license_id, License.status == "active"
        )
        result = await db.execute(stmt)
        license = result.scalar_one_or_none()

        if license:
            await self.cache_service.set(cache_key, license, ttl=LICENSE_TTL)
            logger.debug("License cached", license_id=str(license_id))
        else:
            logger.debug("License not found", license_id=str(license_id))

        return license

    async def list_licenses(
        self,
        db: AsyncSession,
        hospital_id: Optional[UUID] = None,
        product_id: Optional[UUID] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 10,
    ) -> tuple[int, list[License]]:
        """
        List licenses with optional filters.

        Args:
            db: Database session
            hospital_id: Filter by hospital UUID
            product_id: Filter by product UUID
            status: Filter by status (active, expired, revoked)
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            Tuple of (total_count, list of License objects)
        """
        stmt = select(License)

        if hospital_id:
            stmt = stmt.where(License.hospital_id == hospital_id)
        if product_id:
            stmt = stmt.where(License.product_id == product_id)
        if status:
            stmt = stmt.where(License.status == status)

        # Get total count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await db.execute(count_stmt)
        total = total_result.scalar() or 0

        # Get paginated results
        stmt = stmt.order_by(License.created_at.desc())
        stmt = stmt.offset(skip).limit(limit)

        result = await db.execute(stmt)
        licenses = result.scalars().all()

        return total, list(licenses)

    async def get_license_by_hospital_product(
        self, db: AsyncSession, hospital_id: UUID, product_id: UUID
    ) -> Optional[License]:
        """
        Get active license for a hospital and product combination.

        Args:
            db: Database session
            hospital_id: Hospital UUID
            product_id: Product UUID

        Returns:
            License object if found with active status, None otherwise
        """
        cache_key = _cache_key_hospital_product(str(hospital_id), str(product_id))

        # Try cache first
        cached = await self.cache_service.get(cache_key)
        if cached:
            logger.debug(
                "Hospital product license cache hit",
                hospital_id=str(hospital_id),
                product_id=str(product_id),
            )
            return cached

        # DB query - check for active license only
        stmt = select(License).where(
            License.hospital_id == hospital_id,
            License.product_id == product_id,
            License.status == "active",
        )
        result = await db.execute(stmt)
        license = result.scalar_one_or_none()

        if license:
            await self.cache_service.set(cache_key, license, ttl=LICENSE_TTL)
            logger.debug(
                "Hospital product license cached",
                hospital_id=str(hospital_id),
                product_id=str(product_id),
            )
        else:
            logger.debug(
                "No active license for hospital+product",
                hospital_id=str(hospital_id),
                product_id=str(product_id),
            )

        return license

    async def create_license(
        self,
        db: AsyncSession,
        hospital_id: UUID,
        product_id: UUID,
        plan_id: UUID,
        assigned_by: UUID,
        start_date: Optional[date] = None,
        expiration_date: Optional[date] = None,
        seat_capacity: Optional[int] = None,
        notes: Optional[str] = None,
    ) -> License:
        """
        Create a new license for a hospital and product.

        Args:
            db: Database session
            hospital_id: Hospital UUID
            product_id: Product UUID
            plan_id: ProductPlan UUID
            assigned_by: User UUID who is assigning the license
            start_date: Optional start date (defaults to today)
            expiration_date: Optional expiration date (None for perpetual)
            seat_capacity: Optional seat limit (None = unlimited, or use plan.max_seats if None)
            notes: Optional notes

        Returns:
            Created License object

        Raises:
            EntityNotFoundException: If hospital, product, or plan doesn't exist
            ConflictException: If license already exists for hospital+product
            ConflictException: If plan doesn't belong to product
        """
        # Validate hospital exists
        hospital = await db.get(Hospital, hospital_id)
        if not hospital:
            raise EntityNotFoundException(entity_name="Hospital", entity_id=hospital_id)

        # Validate product exists
        product = await db.get(Product, product_id)
        if not product:
            raise EntityNotFoundException(entity_name="Product", entity_id=product_id)

        # Validate plan exists and belongs to product
        plan = await db.get(ProductPlan, plan_id)
        if not plan:
            raise EntityNotFoundException(entity_name="ProductPlan", entity_id=plan_id)
        if plan.product_id != product_id:
            raise ConflictException(
                f"Plan {plan_id} does not belong to product {product_id}"
            )

        # Check for existing active license
        existing = await self.get_license_by_hospital_product(
            db, hospital_id, product_id
        )
        if existing:
            raise ConflictException(
                f"License already exists for hospital {hospital_id} and product {product_id}"
            )

        # Determine seat capacity
        if seat_capacity is None:
            seat_capacity = plan.max_seats if plan.max_seats is not None else None

        # Create license
        license = License(
            hospital_id=hospital_id,
            product_id=product_id,
            plan_id=plan_id,
            status="active",
            start_date=start_date or date.today(),
            expiration_date=expiration_date,
            seat_capacity=seat_capacity,
            seat_usage_count=0,
            assigned_by=assigned_by,
            notes=notes,
            version=1,
        )

        db.add(license)
        await db.flush()
        await db.refresh(license)

        # Invalidate caches
        await _invalidate_license_caches(license)

        logger.info(
            "License created",
            license_id=str(license.id),
            hospital_id=str(hospital_id),
            product_id=str(product_id),
            plan_id=str(plan_id),
            seat_capacity=seat_capacity,
        )

        return license

    async def update_license(
        self, db: AsyncSession, license_id: UUID, update_data: Dict[str, Any]
    ) -> License:
        """
        Update an existing license.

        Args:
            db: Database session
            license_id: License UUID
            update_data: Dictionary with fields to update (status, expiration_date, seat_capacity, notes)

        Returns:
            Updated License object

        Raises:
            EntityNotFoundException: If license not found
            ConflictException: If seat_capacity would be below current usage
        """
        # Fetch license
        stmt = select(License).where(License.id == license_id)
        result = await db.execute(stmt)
        license = result.scalar_one_or_none()

        if not license:
            raise EntityNotFoundException(entity_name="License", entity_id=license_id)

        # Allowed fields
        allowed_fields = {"status", "expiration_date", "seat_capacity", "notes"}
        update_fields = {
            k: v
            for k, v in update_data.items()
            if k in allowed_fields and v is not None
        }

        # Validate seat_capacity change
        if "seat_capacity" in update_fields:
            new_capacity = update_fields["seat_capacity"]
            if new_capacity is not None and license.seat_usage_count > new_capacity:
                raise ConflictException(
                    f"Cannot reduce seat capacity to {new_capacity} "
                    f"because {license.seat_usage_count} seats are already assigned"
                )

        # Apply updates
        for field, value in update_fields.items():
            setattr(license, field, value)

        # Increment version for optimistic locking
        license.version = License.version + 1
        license.updated_at = datetime.now(timezone.utc)

        await db.flush()
        await db.refresh(license)

        # Invalidate caches
        await _invalidate_license_caches(license)

        logger.info(
            "License updated",
            license_id=str(license_id),
            fields=list(update_fields.keys()),
        )

        return license

    async def revoke_license(
        self, db: AsyncSession, license_id: UUID, revoked_by: UUID
    ) -> License:
        """
        Revoke a license and all its active seat assignments.

        Args:
            db: Database session
            license_id: License UUID
            revoked_by: User UUID who is revoking

        Returns:
            Revoked License object
        """
        # Fetch license
        stmt = select(License).where(License.id == license_id)
        result = await db.execute(stmt)
        license = result.scalar_one_or_none()

        if not license:
            raise EntityNotFoundException(entity_name="License", entity_id=license_id)

        # Set status to revoked and increment version
        license.status = "revoked"
        license.version = License.version + 1
        license.updated_at = datetime.now(timezone.utc)

        # Revoke all active seat assignments
        now = datetime.now(timezone.utc)
        revoke_stmt = (
            update(SeatAssignment)
            .where(
                SeatAssignment.license_id == license_id,
                SeatAssignment.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        await db.execute(revoke_stmt)

        await db.flush()
        await db.refresh(license)

        # Invalidate caches
        await _invalidate_license_caches(license)

        logger.info(
            "License revoked", license_id=str(license_id), revoked_by=str(revoked_by)
        )

        return license

    # ==================== SEAT ASSIGNMENT ====================

    async def assign_seat(
        self, db: AsyncSession, license_id: UUID, user_id: UUID, assigned_by: UUID
    ) -> SeatAssignment:
        """
        Assign a seat on a license to a user with atomic transaction and advisory lock.

        Uses PostgreSQL advisory lock to serialize concurrent seat assignments
        and prevent over-assignment beyond seat capacity.

        Args:
            db: Database session
            license_id: License UUID
            user_id: User UUID to assign seat to
            assigned_by: User UUID who is assigning

        Returns:
            Created SeatAssignment object

        Raises:
            EntityNotFoundException: If license not found
            ConflictException: If license is not active or user already has seat
            ConflictException: If seat capacity is exceeded
        """
        # Note: Caller should manage transaction. This method uses flush, not commit.
        # Acquire advisory lock on license to serialize concurrent assignments
        # Hash the UUID to a 32-bit integer (PostgreSQL advisory lock range)
        lock_key = f"license_seat:{license_id}"
        lock_int = abs(hash(lock_key)) % (2**31)  # 32-bit signed integer

        lock_acquired = False
        # Skip advisory lock for SQLite (used in tests) - it's not supported
        if db.bind.dialect.name != "sqlite":
            try:
                await db.execute(
                    sql_text("SELECT pg_advisory_xact_lock(:lock_key)"),
                    {"lock_key": lock_int},
                )
                lock_acquired = True
                logger.debug("Acquired advisory lock", lock_key=lock_int)
            except Exception:
                logger.warning("Failed to acquire advisory lock", exc_info=True)
                # Continue without lock - will still use row-level locking

        # Re-fetch license with row-level FOR UPDATE lock (skip for SQLite)
        # For PostgreSQL, this acquires a row-level lock to prevent concurrent modifications
        stmt = select(License).where(License.id == license_id)
        if db.bind.dialect.name != "sqlite":
            stmt = stmt.with_for_update()
        result = await db.execute(stmt)
        license = result.scalar_one_or_none()

        if not license:
            raise EntityNotFoundException(entity_name="License", entity_id=license_id)

        # Force eager load of all scalar attributes to avoid lazy-load issues in SQLite
        # Access all attributes to ensure they're loaded in the session context
        _ = (
            license.id,
            license.hospital_id,
            license.product_id,
            license.plan_id,
            license.status,
            license.start_date,
            license.expiration_date,
            license.seat_capacity,
            license.seat_usage_count,
            license.assigned_by,
            license.assigned_at,
            license.last_used_at,
            license.notes,
            license.version,
            license.created_at,
            license.updated_at,
        )

        if license.status != "active":
            raise ConflictException(f"Cannot assign seat: license is {license.status}")

        # Check seat capacity (if limited)
        if license.seat_capacity is not None:
            if license.seat_usage_count >= license.seat_capacity:
                raise ConflictException(
                    f"Seat capacity ({license.seat_capacity}) exceeded. "
                    f"Currently assigned: {license.seat_usage_count}"
                )

        # Check if user already has an active seat on this license
        existing_stmt = select(SeatAssignment).where(
            SeatAssignment.license_id == license_id,
            SeatAssignment.user_id == user_id,
            SeatAssignment.revoked_at.is_(None),
        )
        existing_result = await db.execute(existing_stmt)
        if existing_result.scalar_one_or_none():
            raise ConflictException("User already has an assigned seat on this license")

        # Create seat assignment
        seat = SeatAssignment(
            license_id=license_id,
            user_id=user_id,
            assigned_by=assigned_by,
            assigned_at=datetime.now(timezone.utc),
        )
        db.add(seat)

        # Increment seat_usage_count
        new_usage_count = license.seat_usage_count + 1
        license.seat_usage_count = new_usage_count
        license.updated_at = datetime.now(timezone.utc)

        # Note: Caller manages transaction, just flush
        await db.flush()
        await db.refresh(seat)

        # Invalidate caches
        await _invalidate_seat_caches(license_id, user_id)

        logger.info(
            "Seat assigned",
            license_id=str(license_id),
            user_id=str(user_id),
            assigned_by=str(assigned_by),
            seat_usage_count=new_usage_count,
            lock_acquired=lock_acquired,
        )

        return seat

    async def bulk_assign_seats(
        self,
        db: AsyncSession,
        license_id: UUID,
        user_ids: List[UUID],
        assigned_by: UUID,
    ) -> List[SeatAssignment]:
        """
        Assign seats to multiple users in an atomic transaction.

        All assignments succeed or fail together (all-or-nothing).

        Args:
            db: Database session
            license_id: License UUID
            user_ids: List of user UUIDs to assign
            assigned_by: User UUID who is assigning

        Returns:
            List of created SeatAssignment objects

        Raises:
            EntityNotFoundException: If license not found
            ConflictException: If any user already has a seat or license not active
            ConflictException: If adding all seats would exceed capacity
            IntegrityError: On any constraint violation (triggers rollback)
        """
        if not user_ids:
            return []

        # Acquire advisory lock
        lock_key = f"license_seat:{license_id}"
        lock_int = abs(hash(lock_key)) % (2**31)
        # Skip advisory lock for SQLite (used in tests) - it's not supported
        if db.bind.dialect.name != "sqlite":
            try:
                await db.execute(
                    sql_text("SELECT pg_advisory_xact_lock(:lock_key)"),
                    {"lock_key": lock_int},
                )
                logger.debug("Bulk assign: acquired advisory lock", lock_key=lock_int)
            except Exception:
                logger.warning(
                    "Failed to acquire advisory lock in bulk assign", exc_info=True
                )

        # Fetch license with FOR UPDATE (skip for SQLite)
        stmt = select(License).where(License.id == license_id)
        if db.bind.dialect.name != "sqlite":
            stmt = stmt.with_for_update()
        result = await db.execute(stmt)
        license = result.scalar_one_or_none()

        if not license:
            raise EntityNotFoundException(entity_name="License", entity_id=license_id)

        # Force eager load of all scalar attributes to avoid lazy-load issues in SQLite
        _ = (
            license.id,
            license.hospital_id,
            license.product_id,
            license.plan_id,
            license.status,
            license.start_date,
            license.expiration_date,
            license.seat_capacity,
            license.seat_usage_count,
            license.assigned_by,
            license.assigned_at,
            license.last_used_at,
            license.notes,
            license.version,
            license.created_at,
            license.updated_at,
        )

        if license.status != "active":
            raise ConflictException(f"Cannot assign seats: license is {license.status}")

        # Check capacity before any assignments
        if license.seat_capacity is not None:
            new_usage = license.seat_usage_count + len(user_ids)
            if new_usage > license.seat_capacity:
                raise ConflictException(
                    f"Bulk assignment would exceed seat capacity. "
                    f"Current: {license.seat_usage_count}, Adding: {len(user_ids)}, "
                    f"Limit: {license.seat_capacity}"
                )

        # Check for existing active assignments for any user
        if user_ids:
            existing_stmt = select(SeatAssignment).where(
                SeatAssignment.license_id == license_id,
                SeatAssignment.user_id.in_(user_ids),
                SeatAssignment.revoked_at.is_(None),
            )
            existing_result = await db.execute(existing_stmt)
            existing_users = {seat.user_id for seat in existing_result.scalars().all()}
            if existing_users:
                raise ConflictException(
                    f"Some users already have seats: {existing_users}"
                )

        # Create seat assignments
        now = datetime.now(timezone.utc)
        seats = []
        for user_id in user_ids:
            seat = SeatAssignment(
                license_id=license_id,
                user_id=user_id,
                assigned_by=assigned_by,
                assigned_at=now,
            )
            db.add(seat)
            seats.append(seat)

        # Update seat_usage_count (use integer assignment, not SQL expression)
        new_usage = license.seat_usage_count + len(user_ids)
        license.seat_usage_count = new_usage
        license.updated_at = now

        # Flush to persist changes (caller manages transaction)
        await db.flush()

        # Refresh all seats and the license to ensure consistent state
        for seat in seats:
            await db.refresh(seat)
        await db.refresh(license)

        # Invalidate caches
        await _invalidate_seat_caches(license_id, None)  # No specific user
        # Also invalidate license cache for capacity update
        await _invalidate_license_caches(license)

        logger.info(
            "Bulk seats assigned",
            license_id=str(license_id),
            seats_assigned=len(user_ids),
            assigned_by=str(assigned_by),
        )

        return seats

    async def revoke_seat(
        self, db: AsyncSession, seat_assignment_id: UUID, revoked_by: UUID
    ) -> SeatAssignment:
        """
        Revoke a seat assignment.

        Args:
            db: Database session
            seat_assignment_id: SeatAssignment UUID
            revoked_by: User UUID who is revoking

        Returns:
            Revoked SeatAssignment object

        Raises:
            EntityNotFoundException: If seat assignment not found or already revoked
            ConflictException: If seat assignment is already revoked
        """
        # Fetch seat assignment with row lock
        seat = await db.get(SeatAssignment, seat_assignment_id)
        if not seat:
            raise EntityNotFoundException(
                entity_name="SeatAssignment", entity_id=seat_assignment_id
            )

        if seat.revoked_at is not None:
            raise ConflictException("Seat assignment is already revoked")

        # Revoke
        now = datetime.now(timezone.utc)
        seat.revoked_at = now

        # Decrement seat_usage_count on license
        license = await db.get(License, seat.license_id)
        if license:
            license.seat_usage_count = license.seat_usage_count - 1
            license.updated_at = now

        # Flush changes (caller manages transaction commit)
        await db.flush()
        await db.refresh(seat)
        if license:
            await db.refresh(license)

        # Invalidate caches (outside transaction to avoid cache inconsistencies)
        await _invalidate_seat_caches(seat.license_id, seat.user_id)
        if license:
            await _invalidate_license_caches(license)

        logger.info(
            "Seat revoked",
            seat_id=str(seat_assignment_id),
            license_id=str(seat.license_id),
            user_id=str(seat.user_id),
            revoked_by=str(revoked_by),
        )

        return seat

    async def get_license_seats(
        self, db: AsyncSession, license_id: UUID, include_revoked: bool = False
    ) -> List[SeatAssignment]:
        """
        Get all seat assignments for a license.

        Args:
            db: Database session
            license_id: License UUID
            include_revoked: Whether to include revoked seats

        Returns:
            List of SeatAssignment objects ordered by assigned_at DESC
        """
        cache_key = _cache_key_seat_assignments(str(license_id))

        # Try cache first (unless we need revoked which changes rarely)
        if not include_revoked:
            cached = await self.cache_service.get(cache_key)
            if cached:
                logger.debug("Seat assignments cache hit", license_id=str(license_id))
                return cached

        # DB query
        stmt = select(SeatAssignment).where(SeatAssignment.license_id == license_id)

        if not include_revoked:
            stmt = stmt.where(SeatAssignment.revoked_at.is_(None))

        stmt = stmt.order_by(SeatAssignment.assigned_at.desc())

        result = await db.execute(stmt)
        seats = list(result.scalars().all())

        # Cache the result (only active seats typically)
        if not include_revoked:
            try:
                await self.cache_service.set(cache_key, seats, ttl=SEAT_ASSIGNMENTS_TTL)
            except Exception as e:
                logger.warning(f"Failed to cache seat assignments: {e}")

        return seats

    # ==================== VALIDATION & ACCESS ====================

    async def validate_access(
        self, db: AsyncSession, user_id: UUID, hospital_id: UUID, product_code: str
    ) -> Optional[License]:
        """
        Validate if a user has access to a product through their hospital's license.
        Uses two-level caching for performance.

        Cache strategy:
        1. Check user's licensed products set cache (user_licenses:{user_id})
        2. If product_code in set, check license cache for full details
        3. On cache miss, query DB and populate all related caches

        Args:
            db: Database session
            user_id: User UUID
            hospital_id: Hospital UUID (for validation)
            product_code: Product code string (e.g., "radiology", "cardiology")

        Returns:
            License object if access granted (active license exists), None otherwise
        """
        # Fast path: check user's cached license set
        user_licenses_key = _cache_key_user_licenses(str(user_id))
        cached_product_set = await self.cache_service.get(user_licenses_key)

        if cached_product_set:
            # cached_product_set should be a set of product codes (or IDs)
            # For simplicity, assume it's a set of product codes
            if product_code not in cached_product_set:
                logger.debug(
                    "Access denied: product not in cached set",
                    user_id=str(user_id),
                    product_code=product_code,
                )
                return None

        # Fallback: need full DB query
        # Join License → Product to match product.code
        stmt = (
            select(License)
            .join(Product, License.product_id == Product.id)
            .where(
                License.hospital_id == hospital_id,
                Product.code == product_code,
                License.status == "active",
                (License.expiration_date.is_(None))
                | (License.expiration_date >= date.today()),
            )
        )

        result = await db.execute(stmt)
        license = result.scalar_one_or_none()

        if license:
            # Cache the full license object
            await self.cache_service.set(
                _cache_key_license(str(license.id)), license, ttl=LICENSE_TTL
            )
            await self.cache_service.set(
                _cache_key_hospital_product(str(hospital_id), str(license.product_id)),
                license,
                ttl=LICENSE_TTL,
            )
            logger.debug(
                "Access validated and cached",
                user_id=str(user_id),
                product_code=product_code,
            )
        else:
            logger.debug(
                "Access denied: no active license",
                user_id=str(user_id),
                product_code=product_code,
                hospital_id=str(hospital_id),
            )

        return license

    async def get_user_licensed_products(
        self, db: AsyncSession, user_id: UUID
    ) -> Set[str]:
        """
        Get the set of product codes that a user has access to through their hospital's licenses.

        Args:
            db: Database session
            user_id: User UUID

        Returns:
            Set of product code strings (e.g., {"radiology", "cardiology"})
        """
        cache_key = _cache_key_user_licenses(str(user_id))

        # Try cache first
        cached = await self.cache_service.get(cache_key)
        if cached:
            logger.debug("User licensed products cache hit", user_id=str(user_id))
            return cached

        # Get user's hospital
        user = await db.get(User, user_id)
        if not user:
            raise EntityNotFoundException(entity_name="User", entity_id=user_id)

        hospital_id = user.hospital_id
        if not hospital_id:
            # User not associated with any hospital
            return set()

        # Query all active licenses for the hospital with product codes
        stmt = (
            select(License, Product)
            .join(Product, License.product_id == Product.id)
            .where(
                License.hospital_id == hospital_id,
                License.status == "active",
                (License.expiration_date.is_(None))
                | (License.expiration_date >= date.today()),
            )
        )

        result = await db.execute(stmt)
        rows = result.all()

        # Extract product codes
        product_codes: Set[str] = set()
        for license_obj, product_obj in rows:
            if product_obj and product_obj.code:
                product_codes.add(product_obj.code)

        # Cache the result
        await self.cache_service.set(cache_key, product_codes, ttl=USER_LICENSES_TTL)

        logger.debug(
            "User licensed products fetched",
            user_id=str(user_id),
            product_count=len(product_codes),
        )

        return product_codes

    # ==================== BACKGROUND EXPIRATION ====================

    async def expire_old_licenses(self, db: AsyncSession) -> int:
        """
        Run daily to expire licenses past their expiration_date.
        Returns count of expired licenses.

        Args:
            db: Database session

        Returns:
            Number of licenses that were expired
        """
        stmt = (
            update(License)
            .where(
                License.status == "active",
                License.expiration_date.isnot(None),
                License.expiration_date < date.today(),
            )
            .values(status="expired")
            .returning(License.id)
        )

        result = await db.execute(stmt)
        expired_ids = result.scalars().all()

        count = len(expired_ids)

        if count > 0:
            # Invalidate caches for all expired licenses
            # We need to fetch licenses to get hospital_id and product_id
            for lic_id in expired_ids:
                lic = await db.get(License, lic_id)
                if lic:
                    await _invalidate_license_caches(lic)

            await db.commit()
            logger.info(
                "Expired old licenses",
                count=count,
                license_ids=[str(i) for i in expired_ids],
            )
        else:
            await db.commit()

        return count

    async def license_expiration_scheduler(self):
        """
        Background task that runs expire_old_licenses once per day.
        Spawned at application startup.
        """
        from app.core.database import get_async_session_maker
        import asyncio

        logger.info("License expiration scheduler started")

        while True:
            try:
                # Sleep 24 hours (86400 seconds)
                await asyncio.sleep(86400)

                # Get new DB session
                session_maker = get_async_session_maker()
                async with session_maker() as db:
                    try:
                        count = await self.expire_old_licenses(db)
                        logger.info(
                            "Daily license expiration check completed",
                            expired_count=count,
                        )
                    except Exception as e:
                        logger.error("Error in license expiration check", error=str(e))
                        await db.rollback()
            except asyncio.CancelledError:
                logger.info("License expiration scheduler shutting down")
                break
            except Exception as e:
                logger.error("Unexpected error in scheduler", error=str(e))
                # Continue loop despite errors

    # ==================== ORDER INTEGRATION ====================

    async def activate_license_for_order(
        self,
        db: AsyncSession,
        order: "Order",
        order_items: List["OrderItem"],
        activated_by: UUID,
    ) -> List[SeatAssignment]:
        """
        Activate licenses for all products in an order.

        This method is called after order is marked as payment_received.
        It adjusts license seat capacity based on order quantity but does NOT
        create seat assignments (seat assignments are managed separately).

        Args:
            db: Database session
            order: Order object (must be payment_received)
            order_items: List of order items (from order.items)
            activated_by: User ID who is activating the license

        Returns:
            List of created SeatAssignment objects (empty for now,
            kept for backward compatibility - always returns empty list)

        Raises:
            EntityNotFoundException: If hospital/user not found
            ConflictException: If license doesn't exist or seat capacity exceeded
        """
        if order.status != "payment_received":
            raise InvalidStateTransitionException(
                f"Cannot activate license for order in '{order.status}' status. Order must be payment_received."
            )

        hospital_id = order.hospital_id
        ordered_by = order.ordered_by

        if not ordered_by:
            raise ConflictException(
                "Order has no ordered_by user; cannot activate license"
            )

        # Note: Seat assignments are managed separately. This method only adjusts
        # license seat capacity based on order quantity.
        seat_assignments = []

        for item in order_items:
            product_id = item.product_id
            plan_id = item.plan_id
            quantity = item.quantity

            # Find or create license for this product/plan combination
            existing_license = await self.get_license_by_hospital_product(
                db, hospital_id, product_id
            )

            if not existing_license:
                # Create a new license with seat capacity based on order quantity
                product = await db.get(Product, product_id)
                if not product:
                    raise EntityNotFoundException(
                        entity_name="Product", entity_id=product_id
                    )

                plan = await db.get(ProductPlan, plan_id)
                if not plan:
                    raise EntityNotFoundException(
                        entity_name="ProductPlan", entity_id=plan_id
                    )

                if plan.product_id != product_id:
                    raise ConflictException(
                        f"Plan {plan_id} does not belong to product {product_id}"
                    )

                # Validate quantity against plan max_seats if limited
                if plan.max_seats is not None and quantity > plan.max_seats:
                    raise ConflictException(
                        f"Cannot create license with {quantity} seats because plan "
                        f"max_seats is {plan.max_seats}"
                    )

                # Seat capacity equals quantity purchased (or 1 if quantity is zero)
                seat_capacity = max(1, quantity)

                license_obj = await self.create_license(
                    db=db,
                    hospital_id=hospital_id,
                    product_id=product_id,
                    plan_id=plan_id,
                    assigned_by=activated_by,
                    start_date=order.created_at.date(),
                    expiration_date=None,
                    seat_capacity=seat_capacity,
                    notes=f"Auto-created from order {order.order_number}",
                )

                # Update hospital features to include this product in licensed_products
                try:
                    from sqlalchemy.orm import attributes

                    # Need to fetch hospital to update its features
                    hospital = await db.get(Hospital, hospital_id)
                    if hospital:
                        if hospital.features is None:
                            hospital.features = {}
                        licensed_products = hospital.features.get(
                            "licensed_products", []
                        )
                        # Get product SKU to add
                        product_obj = await db.get(Product, product_id)
                        if product_obj and product_obj.sku not in licensed_products:
                            licensed_products.append(product_obj.sku)
                            hospital.features["licensed_products"] = licensed_products
                            # Mark features as modified to ensure SQLAlchemy detects change
                            attributes.flag_modified(hospital, "features")
                            await db.flush()
                            await db.refresh(hospital)
                except Exception as e:
                    logger.warning(f"Failed to update hospital licensed_products: {e}")

                logger.info(
                    "License created for order",
                    order_id=str(order.id),
                    product_id=str(product_id),
                    plan_id=str(plan_id),
                    seat_capacity=seat_capacity,
                    license_id=str(license_obj.id),
                )
            else:
                # Existing license: increase seat capacity, respecting plan max if set
                license_obj = existing_license

                # Fetch the plan to check max_seats constraint
                plan = await db.get(ProductPlan, plan_id)
                if not plan:
                    raise EntityNotFoundException(
                        entity_name="ProductPlan", entity_id=plan_id
                    )

                if plan.product_id != product_id:
                    raise ConflictException(
                        f"Plan {plan_id} does not belong to product {product_id}"
                    )

                # Calculate new total capacity: add quantity to current
                current_capacity = (
                    license_obj.seat_capacity
                    if license_obj.seat_capacity is not None
                    else 0
                )
                additional_seats = quantity
                new_capacity = current_capacity + additional_seats

                # Validate against plan max_seats if limited
                if plan.max_seats is not None and new_capacity > plan.max_seats:
                    raise ConflictException(
                        f"Cannot increase seat capacity to {new_capacity} because it would exceed "
                        f"plan's max_seats of {plan.max_seats}. Current: {current_capacity}, Adding: {quantity}"
                    )

                # Update license capacity using simple assignment (SQLAlchemy tracks change)
                license_obj.seat_capacity = new_capacity
                license_obj.version = license_obj.version + 1
                license_obj.updated_at = datetime.now(timezone.utc)
                await db.flush()
                await db.refresh(license_obj)

                logger.info(
                    "License capacity increased for order",
                    order_id=str(order.id),
                    license_id=str(license_obj.id),
                    previous_capacity=current_capacity,
                    additional=additional_seats,
                    new_capacity=new_capacity,
                )

            # Dispatch webhook event for license activation
            try:
                from app.core.webhooks import get_dispatcher
                from app.domain.integration.services import webhook_config_service

                dispatcher = await get_dispatcher()

                # Look up hospital's webhook configuration for this event type
                config = await webhook_config_service.get_config(
                    db, hospital_id, "license.activated"
                )

                # Only dispatch if hospital has configured a webhook endpoint
                if config and config.target_url:
                    await dispatcher.dispatch(
                        event_type="license.activated",
                        payload={
                            "license_id": str(license_obj.id),
                            "hospital_id": str(hospital_id),
                            "product_id": str(product_id),
                            "order_id": str(order.id),
                            "seat_capacity": license_obj.seat_capacity or 0,
                        },
                        db=db,
                        hospital_id=hospital_id,
                        target_url=config.target_url,
                        signature_secret=config.secret,
                    )
                    logger.info(
                        "Webhook dispatched for license activation",
                        license_id=str(license_obj.id),
                        order_id=str(order.id),
                        target_url=config.target_url,
                        signed=bool(config.secret),
                    )
                else:
                    logger.info(
                        "No webhook URL configured for license.activated event; skipping dispatch",
                        hospital_id=str(hospital_id),
                    )
                logger.info(
                    "Webhook dispatched for license activation",
                    license_id=str(license_obj.id),
                    order_id=str(order.id),
                )
            except Exception as e:
                logger.warning(f"Failed to dispatch license activation webhook: {e}")
                # Don't raise - allow activation to continue even if webhook fails

        logger.info(
            "License activation completed for order",
            order_id=str(order.id),
            activated_by=str(activated_by),
        )

        # Return empty list for backward compatibility (no seat assignments created)
        return seat_assignments


# Global service instance
license_service = LicenseService()
