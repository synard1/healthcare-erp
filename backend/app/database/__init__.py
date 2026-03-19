# Database package initialization
from .router import database_router, get_database_session, database_context

# Import all models to ensure they are registered with SQLAlchemy's declarative base
# This prevents "failed to locate a name" errors when resolving relationships
try:
    # Import APIKey FIRST before Hospital (Hospital has relationship to APIKey)
    from app.domain.integration.models import APIKey
    from app.domain.tenants.models import Hospital
    from app.domain.users.models import User
    from app.domain.rbac.models import (
        Role, Permission, Module, Product, SubModule, Feature,
        HospitalSubscription, HospitalAddon, HospitalFeatureOverride,
        ProductModule, ProductPlan, ProductPlanModule, ProductBundle, ProductBundleItem
    )
    from app.domain.products.models import Category, Item
    from app.domain.departments.models import Department
    from app.domain.patients.models import Patient
    from app.domain.rooms.models import Room
    from app.domain.tariffs.models import Tariff
    from app.domain.attendance.models import Attendance
    from app.domain.shifts.models import Shift
    from app.domain.staff.models import Staff, StaffShift
    from app.domain.auth.models import PasswordResetToken, UserSession, UserGroup, UserGroupMember
    from app.domain.carts.models import Cart, CartItem
    from app.domain.orders.models import Order, OrderItem
    from app.domain.licenses.models import License, SeatAssignment
except ImportError as e:


    # Non-blocking import fail for testing environments
    import logging
    logging.getLogger(__name__).warning(f"Could not import some models in app.database: {e}")