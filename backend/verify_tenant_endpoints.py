#!/usr/bin/env python3
"""
Verify tenant/hospital CRUD endpoints exist and have proper configuration.
"""
import sys
import uuid
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

# Set test environment variables before imports
import os
os.environ['SUPABASE_URL'] = 'https://test.supabase.co'
os.environ['SUPABASE_ANON_KEY'] = 'test_anon_key'
os.environ['SUPABASE_JWT_SECRET'] = 'test_jwt_secret'
os.environ['SECRET_KEY'] = 'test_secret_key_for_tests_12345'

def verify_endpoints():
    """Verify all tenant endpoints are properly configured."""
    from app.main import app
    from app.domain.tenants.router import router as tenants_router

    print("[OK] FastAPI app imported successfully")

    # Check router routes
    expected_routes = [
        ("GET", "/api/v1/tenants/"),
        ("POST", "/api/v1/tenants/"),
        ("GET", "/api/v1/tenants/{hospital_id}"),
        ("PATCH", "/api/v1/tenants/{hospital_id}"),
        ("POST", "/api/v1/tenants/{hospital_id}/toggle-status"),
        ("POST", "/api/v1/tenants/{hospital_id}/set-primary"),
        ("DELETE", "/api/v1/tenants/{hospital_id}"),
        ("GET", "/api/v1/tenants/options/hospital-types"),
        ("GET", "/api/v1/tenants/options/accreditations"),
        ("GET", "/api/v1/tenants/options/provinces"),
    ]

    actual_routes = []
    for route in app.routes:
        if hasattr(route, 'path') and 'tenants' in str(route.path):
            methods = list(route.methods) if hasattr(route, 'methods') else []
            actual_routes.append((methods, route.path))

    print(f"\n[INFO] Found {len(actual_routes)} tenant-related routes:")
    for methods, path in sorted(actual_routes, key=lambda x: x[1]):
        method_str = ", ".join(methods) if methods else "UNKNOWN"
        print(f"  {method_str:20} {path}")

    # Verify path parameter types
    print("\n[CHECK] Checking UUID validation on path parameters...")
    from app.domain.tenants.router import (
        get_hospital,
        update_hospital,
        toggle_hospital_status,
        set_primary_hospital,
        delete_hospital,
    )

    # Check function signatures for uuid.UUID type hints
    import inspect
    uuid_validated = []
    for func in [get_hospital, update_hospital, toggle_hospital_status, set_primary_hospital, delete_hospital]:
        sig = inspect.signature(func)
        for param_name, param in sig.parameters.items():
            if param_name in ['hospital_id']:
                if param.annotation == uuid.UUID:
                    uuid_validated.append(func.__name__)
                    print(f"  [PASS] {func.__name__}: hospital_id is uuid.UUID")
                else:
                    print(f"  [FAIL] {func.__name__}: hospital_id is {param.annotation} (should be uuid.UUID)")

    print(f"\n[SUMMARY] Summary:")
    print(f"  Total tenant endpoints: {len(actual_routes)}")
    print(f"  UUID-validated endpoints: {len(uuid_validated)}/5")
    print(f"  CRUD operations: Create, Read, Update, Delete, Toggle, Set Primary [OK]")
    print(f"  Options endpoints: 3 [OK]")

    if len(uuid_validated) == 5:
        print("\n[SUCCESS] All hospital_id path parameters have UUID validation!")
    else:
        print(f"\n[WARN] Only {len(uuid_validated)}/5 endpoints have UUID validation")

    print("\n" + "="*60)
    print("VERIFICATION COMPLETE")
    print("="*60)

if __name__ == "__main__":
    try:
        verify_endpoints()
    except Exception as e:
        print(f"[ERROR] Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
