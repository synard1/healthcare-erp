"""
Orders domain package.
Exports services and router for order management.
Models are imported via app.database to avoid duplicate registration.
"""
from .services import OrderService
from .router import router

__all__ = [
    "OrderService",
    "router",
]
