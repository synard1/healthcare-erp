"""
Invoice-specific caching configurations.
"""
from typing import Optional
from app.core.cache.hybrid_cache import HybridCacheService, hybrid_cache_service

# Cache TTLs (seconds)
INVOICE_TTL = 300  # 5 minutes
INVOICES_LIST_TTL = 60  # 1 minute for list views
PAYMENT_TTL = 300  # 5 minutes
PAYMENTS_LIST_TTL = 60  # 1 minute


class InvoiceCacheService:
    """
    Invoice-specific cache service wrapper.
    Provides semantic cache operations for invoices.
    """
    def __init__(self, cache_service: HybridCacheService):
        self.cache_service = cache_service

    def invoice_key(self, invoice_id: str) -> str:
        """Cache key for a single invoice."""
        return f"invoice:{invoice_id}"

    def invoices_list_key(self, hospital_id: str, status: Optional[str] = None) -> str:
        """Cache key for invoices list."""
        if status:
            return f"invoices:hospital:{hospital_id}:status:{status}"
        return f"invoices:hospital:{hospital_id}:all"

    def payment_key(self, payment_id: str) -> str:
        """Cache key for a single payment."""
        return f"payment:{payment_id}"

    def payments_list_key(self, hospital_id: str, status: Optional[str] = None) -> str:
        """Cache key for payments list."""
        if status:
            return f"payments:hospital:{hospital_id}:status:{status}"
        return f"payments:hospital:{hospital_id}:all"

    async def get_invoice(self, invoice_id: str):
        """Get invoice from cache."""
        return await self.cache_service.get(self.invoice_key(invoice_id))

    async def set_invoice(self, invoice, ttl: int = INVOICE_TTL):
        """Cache an invoice."""
        await self.cache_service.set(self.invoice_key(str(invoice.id)), invoice, ttl=ttl)

    async def invalidate_invoice(self, invoice_id: str):
        """Invalidate invoice cache."""
        await self.cache_service.delete(self.invoice_key(invoice_id))

    async def get_invoices_list(self, hospital_id: str, status: Optional[str] = None):
        """Get invoices list from cache."""
        return await self.cache_service.get(self.invoices_list_key(hospital_id, status))

    async def set_invoices_list(self, invoices, hospital_id: str, status: Optional[str] = None, ttl: int = INVOICES_LIST_TTL):
        """Cache invoices list."""
        await self.cache_service.set(self.invoices_list_key(hospital_id, status), invoices, ttl=ttl)

    async def invalidate_invoices_list(self, hospital_id: str):
        """Invalidate all invoices list caches for a hospital."""
        keys = [
            self.invoices_list_key(hospital_id),
            self.invoices_list_key(hospital_id, "drafted"),
            self.invoices_list_key(hospital_id, "sent"),
            self.invoices_list_key(hospital_id, "paid"),
            self.invoices_list_key(hospital_id, "overdue"),
            self.invoices_list_key(hospital_id, "void"),
        ]
        for key in keys:
            await self.cache_service.delete(key)

    async def get_payment(self, payment_id: str):
        """Get payment from cache."""
        return await self.cache_service.get(self.payment_key(payment_id))

    async def set_payment(self, payment, ttl: int = PAYMENT_TTL):
        """Cache a payment."""
        await self.cache_service.set(self.payment_key(str(payment.id)), payment, ttl=ttl)

    async def invalidate_payment(self, payment_id: str):
        """Invalidate payment cache."""
        await self.cache_service.delete(self.payment_key(payment_id))

    async def invalidate_payments_list(self, hospital_id: str):
        """Invalidate all payments list caches for a hospital."""
        keys = [
            self.payments_list_key(hospital_id),
            self.payments_list_key(hospital_id, "pending"),
            self.payments_list_key(hospital_id, "verified"),
            self.payments_list_key(hospital_id, "failed"),
            self.payments_list_key(hospital_id, "disputed"),
        ]
        for key in keys:
            await self.cache_service.delete(key)


# Global instance
invoice_cache_service = InvoiceCacheService(hybrid_cache_service)
