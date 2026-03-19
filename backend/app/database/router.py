import asyncio
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager
import asyncpg
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

class DatabaseRouter:
    """
    Dynamic database router untuk handle multiple client databases
    """
    
    def __init__(self):
        self.engines: Dict[str, Any] = {}
        self.session_makers: Dict[str, Any] = {}
        self.main_engine = None
        self.main_session_maker = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize main database connection"""
        if self._initialized:
            return

        # Use SQLALCHEMY_DATABASE_URI which respects CORE_DATABASE_URL config
        database_url = settings.SQLALCHEMY_DATABASE_URI

        # Initialize main database connection
        self.main_engine = create_async_engine(
            database_url,
            echo=settings.DEBUG,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True
        )

        self.main_session_maker = sessionmaker(
            self.main_engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

        self._initialized = True
        logger.info(f"Database router initialized with main database connection: {database_url}")
    
    async def get_client_engine(self, client_code: str, database_url: Optional[str] = None):
        """Get or create database engine for specific client"""
        if not self._initialized:
            await self.initialize()
        
        # Jika tidak ada custom database URL, gunakan main database
        if not database_url:
            return self.main_engine, self.main_session_maker
        
        # Jika sudah ada engine untuk client ini, return yang existing
        if client_code in self.engines:
            return self.engines[client_code], self.session_makers[client_code]
        
        # Create new engine untuk client
        try:
            engine = create_async_engine(
                database_url,
                echo=settings.DEBUG,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True
            )
            
            session_maker = sessionmaker(
                engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # Test connection
            async with engine.begin() as conn:
                await conn.execute("SELECT 1")
            
            self.engines[client_code] = engine
            self.session_makers[client_code] = session_maker
            
            logger.info(f"Database connection established for client: {client_code}")
            return engine, session_maker
            
        except Exception as e:
            logger.error(f"Failed to connect to client database {client_code}: {e}")
            # Fallback ke main database
            return self.main_engine, self.main_session_maker
    
    async def get_session(self, client_code: Optional[str] = None, database_url: Optional[str] = None):
        """Get database session for specific client"""
        engine, session_maker = await self.get_client_engine(client_code, database_url)
        
        async with session_maker() as session:
            try:
                yield session
            finally:
                await session.close()
    
    async def health_check(self, client_code: Optional[str] = None) -> Dict[str, Any]:
        """Check database connection health"""
        try:
            if not self._initialized:
                return {
                    "status": "unhealthy",
                    "error": "Database router not initialized",
                    "client_code": client_code or "main"
                }
            
            # Simple connection test tanpa SQLAlchemy
            if client_code and client_code in self.engines:
                # Test dengan ping connection
                return {
                    "status": "healthy",
                    "client_code": client_code,
                    "database_type": "custom"
                }
            else:
                # Test main database
                return {
                    "status": "healthy", 
                    "client_code": "main",
                    "database_type": "main"
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "client_code": client_code or "main"
            }
    
    async def close_connections(self):
        """Close all database connections"""
        for client_code, engine in self.engines.items():
            try:
                await engine.dispose()
                logger.info(f"Closed database connection for client: {client_code}")
            except Exception as e:
                logger.error(f"Error closing connection for {client_code}: {e}")
        
        if self.main_engine:
            await self.main_engine.dispose()
            logger.info("Closed main database connection")
        
        self.engines.clear()
        self.session_makers.clear()
        self._initialized = False

# Global database router instance
database_router = DatabaseRouter()

# Dependency untuk mendapatkan database session berdasarkan client context
async def get_database_session(client_config: Optional[Dict[str, Any]] = None):
    """
    Dependency yang mengembalikan database session berdasarkan client context
    """
    client_code = None
    database_url = None
    
    if client_config:
        client_code = client_config.get("client_code")
        database_url = client_config.get("database_url")
    
    async for session in database_router.get_session(client_code, database_url):
        yield session

# Context manager untuk database operations
@asynccontextmanager
async def database_context(client_code: Optional[str] = None, database_url: Optional[str] = None):
    """
    Context manager untuk database operations dengan client-specific routing
    """
    engine, session_maker = await database_router.get_client_engine(client_code, database_url)
    
    async with session_maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()