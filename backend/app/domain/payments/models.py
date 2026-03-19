"""
Payments Domain Models
Re-exports Payment model from invoices domain for consistency.
"""
from app.domain.invoices.models import Payment

__all__ = ["Payment"]
