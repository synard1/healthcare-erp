"""
Dashboard metrics Pydantic schemas for admin interface.

These schemas define the data transfer objects used by the admin dashboard API endpoints
to deliver aggregated metrics to the frontend.
"""

from datetime import date, datetime
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict
from pydantic.types import confloat, conint


# ==================== Superadmin Metrics ====================

class HospitalMetrics(BaseModel):
    """Hospital count statistics."""
    total: int = Field(0, ge=0, description="Total number of hospitals")
    active: int = Field(0, ge=0, description="Number of active hospitals")
    inactive: int = Field(0, ge=0, description="Number of inactive hospitals")


class PendingOrderInfo(BaseModel):
    """Information about a pending order."""
    order_number: str = Field(..., description="Order number")
    total_amount: confloat(ge=0) = Field(..., description="Total order amount")
    created_at: datetime = Field(..., description="Order creation timestamp")


class PendingOrdersMetrics(BaseModel):
    """Pending approval orders statistics."""
    count: int = Field(0, ge=0, description="Number of orders pending approval")
    recent: List[PendingOrderInfo] = Field(default_factory=list, description="Recent pending orders (max 10)")


class LicenseExpirationInfo(BaseModel):
    """Information about an expiring license."""
    product_name: str = Field(..., description="Name of the licensed product")
    expiration_date: date = Field(..., description="License expiration date")
    seat_count: int = Field(..., ge=1, description="Number of seats in the license")


class LicenseExpirationsMetrics(BaseModel):
    """License expiration statistics."""
    next_30_days: int = Field(0, ge=0, description="Number of licenses expiring in next 30 days")
    expiring_soon: List[LicenseExpirationInfo] = Field(default_factory=list, description="Licenses expiring soon (next 30 days)")


class SystemHealthMetrics(BaseModel):
    """System health indicators."""
    api_response_time_ms: int = Field(50, ge=0, description="Average API response time in milliseconds")
    db_status: str = Field('ok', pattern=r'^(ok|degraded|down)$', description="Database connection status")
    error_rate_last_hour: confloat(ge=0, le=100) = Field(0.0, description="Error rate in last hour as percentage")


class ActivityLogInfo(BaseModel):
    """Recent activity log entry."""
    user_name: str = Field(..., description="Name of the user who performed the action")
    action: str = Field(..., description="Action performed")
    hospital_name: str = Field(..., description="Hospital associated with the activity")
    created_at: datetime = Field(..., description="Activity timestamp")


class RevenueSummary(BaseModel):
    """Revenue aggregation for different time periods."""
    today: confloat(ge=0) = Field(0.0, description="Revenue collected today")
    this_month: confloat(ge=0) = Field(0.0, description="Revenue collected this month")
    this_year: confloat(ge=0) = Field(0.0, description="Revenue collected this year")


class SuperadminDashboardMetrics(BaseModel):
    """
    Complete dashboard metrics for superadmin users.

    Aggregates data from all hospitals and system-wide statistics.
    """
    model_config = ConfigDict(from_attributes=True)

    hospitals: HospitalMetrics = Field(default_factory=HospitalMetrics, description="Hospital statistics")
    pending_orders: PendingOrdersMetrics = Field(default_factory=PendingOrdersMetrics, description="Pending orders")
    license_expirations: LicenseExpirationsMetrics = Field(default_factory=LicenseExpirationsMetrics, description="License expiration warnings")
    system_health: SystemHealthMetrics = Field(default_factory=SystemHealthMetrics, description="System health status")
    recent_activity: List[ActivityLogInfo] = Field(default_factory=list, description="Recent activity logs")
    revenue_summary: RevenueSummary = Field(default_factory=RevenueSummary, description="Revenue overview")


# ==================== Hospital Admin Metrics ====================

class ActiveLicenseInfo(BaseModel):
    """Information about an active license for a hospital."""
    product_name: str = Field(..., description="Name of the licensed product")
    plan_type: str = Field(..., description="Subscription plan type")
    seat_count: int = Field(..., ge=1, description="Number of licensed seats")
    expiration_date: Optional[date] = Field(None, description="License expiration date (null for perpetual)")


class ShoppingCartMetrics(BaseModel):
    """Hospital's current shopping cart status."""
    item_count: int = Field(0, ge=0, description="Number of distinct items in cart")
    estimated_total: confloat(ge=0) = Field(0.0, description="Estimated total value of cart items")


class RecentOrderInfo(BaseModel):
    """Information about a recent order."""
    order_number: str = Field(..., description="Order number")
    status: str = Field(..., description="Order status")
    total_amount: confloat(ge=0) = Field(..., description="Total order amount")
    created_at: datetime = Field(..., description="Order creation timestamp")


class UserCountMetrics(BaseModel):
    """User statistics for the hospital."""
    total: int = Field(0, ge=0, description="Total number of users in the hospital")
    active_this_week: int = Field(0, ge=0, description="Number of users active in the last 7 days")


class FeaturedProductInfo(BaseModel):
    """Information about a featured product."""
    id: UUID = Field(..., description="Product UUID")
    name: str = Field(..., description="Product name")
    description: Optional[str] = Field(None, description="Product description")
    price: Optional[confloat(ge=0)] = Field(None, description="Product price")
    # Additional fields as needed from Product model


class NotificationInfo(BaseModel):
    """System notification for hospital admin."""
    type: str = Field(..., description="Notification type (e.g., 'alert', 'info', 'warning')")
    title: str = Field(..., description="Notification title")
    message: str = Field(..., description="Notification message")
    created_at: datetime = Field(..., description="Notification creation timestamp")


class HospitalAdminDashboardMetrics(BaseModel):
    """
    Complete dashboard metrics for hospital admin users.

    Provides hospital-specific aggregated data and actionable insights.
    """
    model_config = ConfigDict(from_attributes=True)

    active_licenses: List[ActiveLicenseInfo] = Field(default_factory=list, description="Active product licenses")
    shopping_cart: ShoppingCartMetrics = Field(default_factory=ShoppingCartMetrics, description="Current shopping cart status")
    recent_orders: List[RecentOrderInfo] = Field(default_factory=list, description="Recent orders (max 10)")
    user_count: UserCountMetrics = Field(default_factory=UserCountMetrics, description="User statistics")
    featured_products: List[Dict[str, Any]] = Field(default_factory=list, description="Featured products available for licensing")
    notifications: List[NotificationInfo] = Field(default_factory=list, description="System notifications")
