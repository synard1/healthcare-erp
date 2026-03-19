from fastapi import Request, HTTPException, Depends
from fastapi.responses import JSONResponse
from typing import Callable, Optional
import json
from app.dependencies import get_db


class HospitalContextMiddleware:
    """Middleware untuk memastikan semua request memiliki konteks hospital"""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            request = Request(scope, receive)

            # Skip middleware untuk endpoint tertentu
            if self._should_skip_middleware(request):
                return await self.app(scope, receive, send)

            # Inject hospital context ke request state
            await self._inject_hospital_context(request)

        return await self.app(scope, receive, send)

    def _should_skip_middleware(self, request: Request) -> bool:
        """Skip middleware untuk public endpoints"""
        skip_paths = ["/api/auth/", "/api/health", "/docs", "/redoc", "/openapi.json"]

        return any(request.url.path.startswith(path) for path in skip_paths)

    async def _inject_hospital_context(self, request: Request):
        """Inject hospital context dari user atau header"""
        # Coba dapatkan hospital_id dari berbagai sumber
        hospital_id = await self._get_hospital_id_from_request(request)

        if hospital_id:
            request.state.hospital_id = hospital_id
        else:
            # Jika tidak ada hospital_id, beri error (kecuali untuk endpoint tertentu)
            if not self._is_hospital_optional_endpoint(request):
                raise HTTPException(
                    status_code=400,
                    detail="Hospital context is required for this endpoint",
                )

    async def _get_hospital_id_from_request(self, request: Request) -> Optional[str]:
        """Dapatkan hospital_id dari berbagai sumber"""

        # 1. Coba dari authenticated user (jika ada)
        if hasattr(request.state, "user") and request.state.user:
            user = request.state.user
            if hasattr(user, "hospital_id") and user.hospital_id:
                return user.hospital_id

        # 2. Coba dari header X-Hospital-ID
        hospital_header = request.headers.get("X-Hospital-ID")
        if hospital_header:
            return hospital_header

        # 3. Coba dari query parameter
        hospital_query = request.query_params.get("hospital_id")
        if hospital_query:
            return hospital_query

        # 4. Coba dari body (untuk POST/PUT requests)
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                body = await request.json()
                if isinstance(body, dict) and body.get("hospital_id"):
                    return body["hospital_id"]
            except:
                pass

        return None

    def _is_hospital_optional_endpoint(self, request: Request) -> bool:
        """Endpoint yang tidak memerlukan hospital context"""
        optional_paths = ["/api/auth/login", "/api/auth/register", "/api/system/info"]

        return any(request.url.path == path for path in optional_paths)


def hospital_context_required():
    """Decorator untuk memastikan endpoint memiliki hospital context"""

    def decorator(func: Callable):
        async def wrapper(*args, **kwargs):
            request = None

            # Cari request object dari args
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break

            # Juga cek di kwargs
            if not request and "request" in kwargs:
                request = kwargs["request"]

            if request and not hasattr(request.state, "hospital_id"):
                raise HTTPException(
                    status_code=400,
                    detail="Hospital context is required for this endpoint",
                )

            return await func(*args, **kwargs)

        return wrapper

    return decorator


def hospital_context_filter(query: str, hospital_id: str) -> tuple[str, list]:
    """
    Helper function untuk menambahkan filter hospital_id ke query SQL (parameterized).
    Returns tuple of (query_string, params_list).
    """
    if "WHERE" in query.upper():
        where_index = query.upper().index("WHERE")
        query = (
            query[: where_index + 5]
            + " hospital_id = $1 AND "
            + query[where_index + 5 :]
        )
    else:
        if "ORDER BY" in query.upper():
            order_index = query.upper().index("ORDER BY")
            query = (
                query[:order_index] + " WHERE hospital_id = $1 " + query[order_index:]
            )
        elif "LIMIT" in query.upper():
            limit_index = query.upper().index("LIMIT")
            query = (
                query[:limit_index] + " WHERE hospital_id = $1 " + query[limit_index:]
            )
        else:
            query += " WHERE hospital_id = $1"

    return query, [hospital_id]


def get_hospital_context(request: Request) -> str:
    """Dapatkan hospital_id dari request context"""
    if not hasattr(request.state, "hospital_id"):
        raise HTTPException(
            status_code=400, detail="Hospital context not found in request"
        )

    return request.state.hospital_id


# Database helper functions dengan hospital context
class HospitalAwareDB:
    """Wrapper untuk database operations dengan hospital context"""

    def __init__(self, db_connection, hospital_id: str):
        self.db = db_connection
        self.hospital_id = hospital_id

    async def fetch(self, query: str, *args):
        """Execute query dengan hospital filter"""
        filtered_query, params = hospital_context_filter(query, self.hospital_id)
        all_params = list(params) + list(args)
        return await self.db.fetch(filtered_query, *all_params)

    async def fetchrow(self, query: str, *args):
        """Execute query dengan hospital filter (single row)"""
        filtered_query, params = hospital_context_filter(query, self.hospital_id)
        all_params = list(params) + list(args)
        return await self.db.fetchrow(filtered_query, *all_params)

    async def execute(self, query: str, *args):
        """Execute query dengan hospital filter"""
        filtered_query, params = hospital_context_filter(query, self.hospital_id)
        all_params = list(params) + list(args)
        return await self.db.execute(filtered_query, *all_params)

    async def fetch_hospital_data(
        self, table: str, filters: Optional[dict] = None, limit: int = 100
    ):
        """Fetch data dari tabel tertentu dengan hospital context"""
        base_query = f"SELECT * FROM {table} WHERE hospital_id = $1"
        params = [self.hospital_id]

        if filters:
            for i, (key, value) in enumerate(filters.items(), start=2):
                base_query += f" AND {key} = ${i}"
                params.append(value)

        base_query += f" LIMIT {limit}"

        return await self.db.fetch(base_query, *params)


# Dependency untuk mendapatkan hospital-aware database
async def get_hospital_db(request: Request, db=Depends(get_db)):
    """Dependency injection untuk hospital-aware database"""
    hospital_id = get_hospital_context(request)
    return HospitalAwareDB(db, hospital_id)
