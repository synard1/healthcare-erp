from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import logging
from datetime import datetime
from app.database.router import database_router

logger = logging.getLogger(__name__)

class DatabaseRouterMiddleware(BaseHTTPMiddleware):
    """
    Middleware untuk menangani database routing berdasarkan client context
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next):
        """
        Process request dan set database context berdasarkan JWT token
        """
        # Extract client information dari Authorization header
        client_code = None
        database_url = None
        
        # Coba extract dari JWT token di header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            try:
                # Dalam implementasi real, kita akan decode JWT token
                # Untuk sekarang, kita akan extract dari custom headers
                client_code = request.headers.get("X-Client-Code")
                database_url = request.headers.get("X-Database-URL")
                
                # Jika tidak ada di headers, coba dari query parameters
                if not client_code:
                    client_code = request.query_params.get("client_code")
                
            except Exception as e:
                logger.warning(f"Error extracting client context: {e}")
        
        # Set database context di request state
        request.state.client_code = client_code
        request.state.database_url = database_url
        
        # Log request dengan client context
        if client_code:
            logger.debug(f"Request routed to client database: {client_code}")
        
        # Process request
        response = await call_next(request)
        
        return response

# Health check endpoint untuk database router
async def database_health_check():
    """
    Health check untuk semua database connections
    """
    health_results = {}
    
    # Check main database
    main_health = await database_router.health_check()
    health_results["main"] = main_health
    
    # Check semua client databases
    for client_code in list(database_router.engines.keys()):
        client_health = await database_router.health_check(client_code)
        health_results[client_code] = client_health
    
    # Aggregate status
    all_healthy = all(result["status"] == "healthy" for result in health_results.values())
    
    return {
        "status": "healthy" if all_healthy else "degraded",
        "databases": health_results,
        "total_connections": len(database_router.engines) + 1,  # +1 untuk main
        "timestamp": datetime.utcnow().isoformat()
    }

# Utility function untuk mendapatkan database context dari request
def get_database_context(request: Request) -> dict:
    """
    Extract database context dari request
    """
    return {
        "client_code": getattr(request.state, "client_code", None),
        "database_url": getattr(request.state, "database_url", None)
    }