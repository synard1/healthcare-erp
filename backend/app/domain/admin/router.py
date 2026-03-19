"""
Admin API endpoints for dashboard metrics and administrative functions.

Provides two main endpoints:
- GET /api/v1/admin/dashboard/metrics - Superadmin dashboard metrics
- GET /api/v1/admin/hospital-admin/dashboard/metrics - Hospital admin dashboard metrics

All endpoints require authentication and appropriate role-based permissions.
"""

import logging
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import List, Optional
from datetime import datetime

from app.core.dependencies import get_current_user
from app.core.supabase_client import supabase_client
from app.domain.rbac.dependencies import RequirePermissions
from app.domain.admin.services import AdminMetricsService
from app.domain.admin.models import (
    SuperadminDashboardMetrics,
    HospitalAdminDashboardMetrics,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])

# Global service instance
admin_metrics_service = AdminMetricsService()


@router.get("/dashboard/metrics", response_model=SuperadminDashboardMetrics)
async def get_superadmin_dashboard_metrics(
    current_user=Depends(get_current_user),
    _: bool = Depends(RequirePermissions(["admin:dashboard:read"])),
):
    """
    Retrieve aggregated dashboard metrics for superadmin users.

    Returns system-wide statistics including:
    - Hospital counts (total, active, inactive)
    - Pending approval orders
    - License expirations within 30 days
    - System health indicators
    - Recent activity logs
    - Revenue summaries (today, this month, this year)

    Requires: superadmin role or admin:dashboard:read permission
    """
    try:
        logger.info("Fetching superadmin dashboard metrics")
        metrics = await admin_metrics_service.get_superadmin_metrics()
        return metrics
    except Exception as e:
        logger.error(
            f"Failed to fetch superadmin dashboard metrics: {str(e)}", exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve dashboard metrics",
        )


@router.get(
    "/hospital-admin/dashboard/metrics", response_model=HospitalAdminDashboardMetrics
)
async def get_hospital_admin_dashboard_metrics(current_user=Depends(get_current_user)):
    """
    Retrieve dashboard metrics for hospital admin users.

    Returns hospital-specific statistics including:
    - Active product licenses
    - Shopping cart status
    - Recent orders
    - User count (total and active this week)
    - Featured products
    - System notifications

    Requires: hospital_admin role (automatically enforced via get_current_user payload)
    """
    try:
        user_roles = getattr(current_user, "roles", [])
        role_names = [
            role.name if hasattr(role, "name") else str(role) for role in user_roles
        ]

        # Check if user is hospital_admin
        if "hospital_admin" not in role_names and "superadmin" not in role_names:
            logger.warning(
                f"User attempted to access hospital admin metrics without proper role: {str(current_user.id)}, roles: {role_names}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This endpoint is restricted to hospital administrators",
            )

        # For superadmin, they can optionally specify a hospital_id via query param
        # For now, we'll require the hospital_id to be in the user's payload
        hospital_id = getattr(current_user, "hospital_id", None)
        if not hospital_id and "superadmin" not in role_names:
            logger.warning(
                f"Hospital admin user missing hospital_id: {str(current_user.id)}"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User not associated with a hospital",
            )

        # For superadmin, return empty metrics or could be expanded to show all hospitals summary
        if "superadmin" in role_names:
            # Superadmin shouldn't use this endpoint, but if they do, return empty or redirect
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Superadmin should use /admin/dashboard/metrics instead",
            )

        logger.info(
            f"Fetching hospital admin metrics for user: {str(current_user.id)}, hospital: {str(hospital_id)}"
        )

        metrics = await admin_metrics_service.get_hospital_admin_metrics(hospital_id)
        return metrics

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to fetch hospital admin dashboard metrics: {str(e)}",
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve hospital dashboard metrics",
        )


@router.get("/activity-logs")
async def get_activity_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    tenant_id: Optional[UUID] = Query(None),
    current_user=Depends(get_current_user),
    _: bool = Depends(RequirePermissions(["admin:audit:read", "users:users:read"])),
):
    """
    Retrieve activity logs with optional filtering.

    Returns enriched log entries with user names included.
    For non-superadmin users, logs are automatically restricted to their own hospital.
    Pagination supported via skip/limit parameters.

    Requires: admin:audit:read or users:users:read permission
    """
    try:
        user_roles = getattr(current_user, "roles", [])
        role_names = [
            role.name if hasattr(role, "name") else str(role) for role in user_roles
        ]
        is_superadmin = "superadmin" in role_names

        # Build query for activity_logs via Supabase
        params = {
            "select": "id,action,details,ip_address,created_at,user_id,tenant_id",
            "order": "created_at.desc",
            "offset": skip,
            "limit": limit,
        }

        # If not superadmin, restrict to own hospital
        if not is_superadmin:
            current_hospital_id = getattr(current_user, "hospital_id", None)
            if not current_hospital_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User not associated with a hospital",
                )
            params["tenant_id"] = f"eq.{current_hospital_id}"
        elif tenant_id:
            params["tenant_id"] = f"eq.{tenant_id}"

        activity_response = await supabase_client.client.get(
            f"{supabase_client.supabase_url}/rest/v1/activity_logs",
            params=params,
            headers=supabase_client.headers,
        )

        if activity_response.status_code != 200:
            raise HTTPException(
                status_code=activity_response.status_code,
                detail="Failed to fetch activity logs",
            )

        activity_data = activity_response.json()

        # Batch fetch user names for all logs
        user_ids = list(
            set([act.get("user_id") for act in activity_data if act.get("user_id")])
        )
        user_names = {}

        if user_ids:
            users_response = await supabase_client.client.get(
                f"{supabase_client.supabase_url}/rest/v1/users",
                params={
                    "id": f"in.({','.join(map(str, user_ids))})",
                    "select": "id,full_name",
                },
                headers=supabase_client.headers,
            )
            if users_response.status_code == 200:
                for user in users_response.json():
                    user_names[user["id"]] = user["full_name"]

        # Enrich activity logs with user_name
        enriched_logs = []
        for act in activity_data:
            enriched_logs.append(
                {**act, "user_name": user_names.get(act.get("user_id"), "Unknown User")}
            )

        logger.info(
            f"Fetched activity logs for user: {str(current_user.id)}, count: {len(enriched_logs)}, filters: tenant_id={tenant_id if tenant_id else 'own' if not is_superadmin else 'all'}"
        )

        return enriched_logs

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to fetch activity logs: {str(e)}",
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve activity logs",
        )
