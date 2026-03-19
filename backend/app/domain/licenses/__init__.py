"""
Licenses domain package.
Exports models and service classes for license management.
"""

from .models import License, SeatAssignment
from .services import LicenseService, license_service

__all__ = [
    "License",
    "SeatAssignment",
    "ProductPlan",
    "LicenseService",
    "license_service",
]
