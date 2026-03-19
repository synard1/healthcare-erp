from fastapi import APIRouter, Depends
from typing import Dict, Any
from app.middleware.database_router import database_health_check
from app.database.router import database_router

router = APIRouter(prefix="/database", tags=["Database Health"])

@router.get("/health")
async def get_database_health():
    """
    Health check untuk semua database connections
    """
    return await database_health_check()

@router.get("/health/{client_code}")
async def get_client_database_health(client_code: str):
    """
    Health check untuk specific client database
    """
    return await database_router.health_check(client_code)

@router.get("/connections")
async def get_active_connections():
    """
    Get informasi tentang semua active database connections
    """
    connections = {
        "main": {
            "status": "active",
            "type": "main_database"
        }
    }
    
    # Add client connections
    for client_code in database_router.engines.keys():
        connections[client_code] = {
            "status": "active",
            "type": "client_database"
        }
    
    return {
        "total_connections": len(connections),
        "connections": connections
    }

@router.post("/connections/{client_code}/test")
async def test_client_connection(client_code: str, database_url: str):
    """
    Test connection ke client database
    """
    try:
        # Test connection
        engine, session_maker = await database_router.get_client_engine(client_code, database_url)
        
        async with engine.begin() as conn:
            result = await conn.execute("SELECT 1")
            
        return {
            "status": "success",
            "message": f"Connection to {client_code} database successful",
            "client_code": client_code
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Connection failed: {str(e)}",
            "client_code": client_code
        }

@router.delete("/connections/{client_code}")
async def close_client_connection(client_code: str):
    """
    Close connection ke specific client database
    """
    if client_code in database_router.engines:
        await database_router.engines[client_code].dispose()
        del database_router.engines[client_code]
        del database_router.session_makers[client_code]
        
        return {
            "status": "success",
            "message": f"Connection to {client_code} closed"
        }
    else:
        return {
            "status": "error", 
            "message": f"No active connection found for {client_code}"
        }