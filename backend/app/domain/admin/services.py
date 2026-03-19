"""
AdminMetricsService - Business logic for dashboard metrics aggregation.

Provides two main methods:
- get_superadmin_metrics(): System-wide aggregated metrics for superadmin dashboard
- get_hospital_admin_metrics(hospital_id): Hospital-specific metrics for admin dashboard

Data sources: tenants, orders, licenses, users, activity_logs, payments/invoices.
"""

import logging
from datetime import date, datetime, timedelta, timezone
from typing import List, Optional, Dict, Any
from uuid import UUID

from app.core.supabase_client import supabase_client
from app.domain.licenses.services import license_service
from app.domain.users.models import User
from app.domain.tenants.models import Hospital
from app.core.cache.hybrid_cache import hybrid_cache_service

from .models import (
    SuperadminDashboardMetrics,
    HospitalAdminDashboardMetrics,
    HospitalMetrics,
    PendingOrdersMetrics,
    PendingOrderInfo,
    LicenseExpirationsMetrics,
    LicenseExpirationInfo,
    SystemHealthMetrics,
    ActivityLogInfo,
    RevenueSummary,
    ActiveLicenseInfo,
    ShoppingCartMetrics,
    RecentOrderInfo,
    UserCountMetrics,
    NotificationInfo
)

logger = logging.getLogger(__name__)

# Cache TTLs
ADMIN_METRICS_TTL = 300  # 5 minutes


def _cache_key_superadmin_metrics() -> str:
    """Cache key for superadmin dashboard metrics."""
    return "admin:metrics:superadmin"


def _cache_key_hospital_admin_metrics(hospital_id: str) -> str:
    """Cache key for hospital admin dashboard metrics."""
    return f"admin:metrics:hospital:{hospital_id}"


class AdminMetricsService:
    """Service for aggregating and providing dashboard metrics."""

    def __init__(self):
        self.cache_service = hybrid_cache_service

    # ==================== SUPERADMIN METRICS ====================

    async def get_superadmin_metrics(self) -> SuperadminDashboardMetrics:
        """
        Aggregate system-wide metrics for superadmin dashboard.

        Returns:
            SuperadminDashboardMetrics with aggregated data from all hospitals
        """
        cache_key = _cache_key_superadmin_metrics()
        cached = await self.cache_service.get(cache_key)
        if cached:
            logger.debug("Superadmin metrics cache hit")
            return cached

        try:
            # 1. Hospital metrics
            hospitals = await supabase_client.list_hospitals(limit=1000)
            hospital_items = hospitals.get("items", [])
            total_hospitals = len(hospital_items)
            active_hospitals = sum(1 for h in hospital_items if h.get('is_active', False))
            inactive_hospitals = total_hospitals - active_hospitals

            hospital_metrics = HospitalMetrics(
                total=total_hospitals,
                active=active_hospitals,
                inactive=inactive_hospitals
            )

            # 2. Pending orders
            # Note: order_service.list_orders needs a user and db session. For superadmin,
            # we'll query directly via Supabase for simplicity, or we can pass a mock user
            # For now, query pending orders via REST API directly
            pending_orders_count = 0
            recent_pending_orders = []

            try:
                # Query orders with status 'pending_approval'
                pending_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/orders",
                    params={
                        "status": "eq.pending_approval",
                        "select": "order_number,total_amount,created_at,hospital_id",
                        "order": "created_at.desc",
                        "limit": 10
                    },
                    headers=supabase_client.headers
                )
                if pending_response.status_code == 200:
                    pending_orders_data = pending_response.json()
                    pending_orders_count = len(pending_orders_data)
                    for order_data in pending_orders_data[:10]:
                        recent_pending_orders.append(PendingOrderInfo(
                            order_number=order_data.get('order_number', ''),
                            total_amount=float(order_data.get('total_amount', 0) or 0),
                            created_at=datetime.fromisoformat(order_data.get('created_at').replace('Z', '+00:00')) if order_data.get('created_at') else datetime.now(timezone.utc)
                        ))
            except Exception as e:
                logger.warning(f"Failed to fetch pending orders: {e}")

            pending_orders_metrics = PendingOrdersMetrics(
                count=pending_orders_count,
                recent=recent_pending_orders
            )

            # 3. License expirations
            expiring_soon_count = 0
            expiring_soon_list = []

            try:
                # Get all active licenses
                licenses_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/licenses",
                    params={
                        "status": "eq.active",
                        "select": "id,expires_at,subscriptions(hospitals:hospital_id(name),products:product_id(name))"
                    },
                    headers=supabase_client.headers
                )
                if licenses_response.status_code == 200:
                    licenses_data = licenses_response.json()
                    today = date.today()
                    thirty_days_from_now = today + timedelta(days=30)

                    for lic in licenses_data:
                        expires_at_str = lic.get('expires_at')
                        if expires_at_str:
                            try:
                                expires_at = date.fromisoformat(expires_at_str.split('T')[0])
                                if today <= expires_at <= thirty_days_from_now:
                                    expiring_soon_count += 1
                                    # Extract product name from join
                                    product_info = lic.get('products', {})
                                    product_name = product_info.get('name', 'Unknown Product') if isinstance(product_info, dict) else 'Unknown Product'
                                    expiring_soon_list.append(LicenseExpirationInfo(
                                        product_name=product_name,
                                        expiration_date=expires_at,
                                        seat_count=lic.get('seat_count', 0)
                                    ))
                            except (ValueError, KeyError) as e:
                                logger.debug(f"Failed to parse license expiry date: {e}")
                                continue
            except Exception as e:
                logger.warning(f"Failed to fetch license expirations: {e}")

            license_expirations = LicenseExpirationsMetrics(
                next_30_days=expiring_soon_count,
                expiring_soon=expiring_soon_list[:20]  # Limit to 20
            )

            # 4. System health (static placeholder)
            system_health = SystemHealthMetrics(
                api_response_time_ms=50,
                db_status='ok',
                error_rate_last_hour=0.0
            )

            # 5. Recent activity
            recent_activity = []
            try:
                activity_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/activity_logs",
                    params={
                        "select": "action,created_at,user_id,tenant_id",
                        "order": "created_at.desc",
                        "limit": 10
                    },
                    headers=supabase_client.headers
                )
                if activity_response.status_code == 200:
                    activity_data = activity_response.json()

                    # Fetch user and hospital names in batch (simple approach)
                    user_ids = list(set([act.get('user_id') for act in activity_data if act.get('user_id')]))
                    tenant_ids = list(set([act.get('tenant_id') for act in activity_data if act.get('tenant_id')]))

                    # Get user names
                    user_names = {}
                    if user_ids:
                        users_response = await supabase_client.client.get(
                            f"{supabase_client.supabase_url}/rest/v1/users",
                            params={
                                "id": f"in.({','.join(map(str, user_ids))})",
                                "select": "id,full_name"
                            },
                            headers=supabase_client.headers
                        )
                        if users_response.status_code == 200:
                            for user in users_response.json():
                                user_names[user.get('id')] = user.get('full_name', 'Unknown')

                    # Get hospital names
                    hospital_names = {}
                    if tenant_ids:
                        hospitals_resp = await supabase_client.client.get(
                            f"{supabase_client.supabase_url}/rest/v1/hospitals",
                            params={
                                "id": f"in.({','.join(map(str, tenant_ids))})",
                                "select": "id,name"
                            },
                            headers=supabase_client.headers
                        )
                        if hospitals_resp.status_code == 200:
                            for h in hospitals_resp.json():
                                hospital_names[h.get('id')] = h.get('name', 'Unknown')

                    # Build activity logs with resolved names
                    for act in activity_data:
                        user_id = act.get('user_id')
                        tenant_id = act.get('tenant_id')
                        user_name = user_names.get(user_id, 'Unknown User')
                        hospital_name = hospital_names.get(tenant_id, 'Unknown Hospital')

                        recent_activity.append(ActivityLogInfo(
                            user_name=user_name,
                            action=act.get('action', 'Unknown action'),
                            hospital_name=hospital_name,
                            created_at=datetime.fromisoformat(act.get('created_at').replace('Z', '+00:00')) if act.get('created_at') else datetime.now(timezone.utc)
                        ))
            except Exception as e:
                logger.warning(f"Failed to fetch recent activity: {e}")

            # 6. Revenue summary
            today = date.today()
            start_of_today = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)
            start_of_month = datetime.combine(today.replace(day=1), datetime.min.time()).replace(tzinfo=timezone.utc)
            start_of_year = datetime.combine(today.replace(month=1, day=1), datetime.min.time()).replace(tzinfo=timezone.utc)

            revenue_today = 0.0
            revenue_month = 0.0
            revenue_year = 0.0

            try:
                # Query payments with status 'completed' or 'paid'
                payments_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/payments",
                    params={
                        "status": "in.(completed,paid)",
                        "select": "amount,paid_at,created_at"
                    },
                    headers=supabase_client.headers
                )
                if payments_response.status_code == 200:
                    payments_data = payments_response.json()
                    for payment in payments_data:
                        try:
                            amount = float(payment.get('amount', 0) or 0)
                            # Determine timestamp to use
                            paid_at = payment.get('paid_at')
                            created_at = payment.get('created_at')
                            timestamp_str = paid_at or created_at
                            if not timestamp_str:
                                continue
                            timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))

                            if timestamp >= start_of_today:
                                revenue_today += amount
                            if timestamp >= start_of_month:
                                revenue_month += amount
                            if timestamp >= start_of_year:
                                revenue_year += amount
                        except (ValueError, KeyError, TypeError):
                            continue
            except Exception as e:
                logger.warning(f"Failed to fetch revenue data: {e}")

            revenue_summary = RevenueSummary(
                today=revenue_today,
                this_month=revenue_month,
                this_year=revenue_year
            )

            # Assemble final metrics
            metrics = SuperadminDashboardMetrics(
                hospitals=hospital_metrics,
                pending_orders=pending_orders_metrics,
                license_expirations=license_expirations,
                system_health=system_health,
                recent_activity=recent_activity[:20],  # Limit to 20
                revenue_summary=revenue_summary
            )

            # Cache the result
            await self.cache_service.set(cache_key, metrics, ttl=ADMIN_METRICS_TTL)

            logger.info("Superadmin metrics computed successfully",
                       hospitals_count=total_hospitals,
                       pending_orders=pending_orders_count)

            return metrics

        except Exception as e:
            logger.error(f"Error computing superadmin metrics: {e}", exc_info=True)
            # Return empty but valid metrics on error
            return SuperadminDashboardMetrics()

    # ==================== HOSPITAL ADMIN METRICS ====================

    async def get_hospital_admin_metrics(self, hospital_id: UUID) -> HospitalAdminDashboardMetrics:
        """
        Aggregate hospital-specific metrics for hospital admin dashboard.

        Args:
            hospital_id: UUID of the hospital

        Returns:
            HospitalAdminDashboardMetrics with hospital-specific data
        """
        cache_key = _cache_key_hospital_admin_metrics(str(hospital_id))
        cached = await self.cache_service.get(cache_key)
        if cached:
            logger.debug("Hospital admin metrics cache hit", hospital_id=str(hospital_id))
            return cached

        try:
            # 1. Active licenses
            active_licenses = []

            try:
                # Query licenses for this hospital with status 'active'
                licenses_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/licenses",
                    params={
                        "hospital_id": f"eq.{hospital_id}",
                        "status": "eq.active",
                        "select": "id,seat_count,expires_at,product_id,subscriptions:product_id(products:product_id(name,code))"
                    },
                    headers=supabase_client.headers
                )
                if licenses_response.status_code == 200:
                    licenses_data = licenses_response.json()
                    for lic in licenses_data:
                        product_info = lic.get('products', {})
                        product_name = product_info.get('name', 'Unknown Product') if isinstance(product_info, dict) else 'Unknown Product'
                        plan_type = lic.get('billing_cycle', 'monthly')  # or get from subscription

                        expiration_date = None
                        expires_at_str = lic.get('expires_at')
                        if expires_at_str:
                            try:
                                expiration_date = date.fromisoformat(expires_at_str.split('T')[0])
                            except ValueError:
                                pass

                        active_licenses.append(ActiveLicenseInfo(
                            product_name=product_name,
                            plan_type=plan_type,
                            seat_count=lic.get('seat_count', 0),
                            expiration_date=expiration_date
                        ))
            except Exception as e:
                logger.warning(f"Failed to fetch active licenses for hospital {hospital_id}: {e}")

            # 2. Shopping cart metrics
            item_count = 0
            estimated_total = 0.0

            try:
                # Get cart items for hospital (assuming carts table links to hospital and user)
                # First, get all carts for this hospital
                carts_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/carts",
                    params={
                        "hospital_id": f"eq.{hospital_id}",
                        "select": "id"
                    },
                    headers=supabase_client.headers
                )
                if carts_response.status_code == 200:
                    carts_data = carts_response.json()
                    cart_ids = [cart.get('id') for cart in carts_data if cart.get('id')]

                    if cart_ids:
                        # Get cart items for these carts
                        cart_items_response = await supabase_client.client.get(
                            f"{supabase_client.supabase_url}/rest/v1/cart_items",
                            params={
                                "cart_id": f"in.({','.join(cart_ids)})",
                                "select": "quantity,unit_price"
                            },
                            headers=supabase_client.headers
                        )
                        if cart_items_response.status_code == 200:
                            cart_items_data = cart_items_response.json()
                            item_count = len(cart_items_data)
                            for item in cart_items_data:
                                qty = item.get('quantity', 0)
                                price = float(item.get('unit_price', 0) or 0)
                                estimated_total += qty * price
            except Exception as e:
                logger.warning(f"Failed to fetch shopping cart data for hospital {hospital_id}: {e}")

            shopping_cart = ShoppingCartMetrics(
                item_count=item_count,
                estimated_total=estimated_total
            )

            # 3. Recent orders
            recent_orders = []
            try:
                orders_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/orders",
                    params={
                        "hospital_id": f"eq.{hospital_id}",
                        "select": "order_number,status,total_amount,created_at",
                        "order": "created_at.desc",
                        "limit": 10
                    },
                    headers=supabase_client.headers
                )
                if orders_response.status_code == 200:
                    orders_data = orders_response.json()
                    for order in orders_data:
                        created_at_str = order.get('created_at')
                        created_at = datetime.now(timezone.utc)
                        if created_at_str:
                            try:
                                created_at = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
                            except ValueError:
                                pass

                        recent_orders.append(RecentOrderInfo(
                            order_number=order.get('order_number', ''),
                            status=order.get('status', ''),
                            total_amount=float(order.get('total_amount', 0) or 0),
                            created_at=created_at
                        ))
            except Exception as e:
                logger.warning(f"Failed to fetch recent orders for hospital {hospital_id}: {e}")

            # 4. User count metrics
            total_users = 0
            active_this_week = 0

            try:
                users_response = await supabase_client.client.get(
                    f"{supabase_client.supabase_url}/rest/v1/users",
                    params={
                        "hospital_id": f"eq.{hospital_id}",
                        "select": "id,last_login,is_active"
                    },
                    headers=supabase_client.headers
                )
                if users_response.status_code == 200:
                    users_data = users_response.json()
                    total_users = len(users_data)

                    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
                    for user in users_data:
                        if user.get('is_active', False):
                            last_login_str = user.get('last_login')
                            if last_login_str:
                                try:
                                    last_login = datetime.fromisoformat(last_login_str.replace('Z', '+00:00'))
                                    if last_login >= week_ago:
                                        active_this_week += 1
                                except ValueError:
                                    pass
            except Exception as e:
                logger.warning(f"Failed to fetch user count for hospital {hospital_id}: {e}")

            user_count = UserCountMetrics(
                total=total_users,
                active_this_week=active_this_week
            )

            # 5. Featured products (empty for now, can be populated later)
            featured_products = []

            # 6. Notifications (empty for now)
            notifications = []

            # Assemble final metrics
            metrics = HospitalAdminDashboardMetrics(
                active_licenses=active_licenses,
                shopping_cart=shopping_cart,
                recent_orders=recent_orders,
                user_count=user_count,
                featured_products=featured_products,
                notifications=notifications
            )

            # Cache the result
            await self.cache_service.set(cache_key, metrics, ttl=ADMIN_METRICS_TTL)

            logger.info("Hospital admin metrics computed successfully",
                       hospital_id=str(hospital_id),
                       total_users=total_users,
                       active_licenses=len(active_licenses))

            return metrics

        except Exception as e:
            logger.error(f"Error computing hospital admin metrics: {e}", exc_info=True)
            return HospitalAdminDashboardMetrics()
