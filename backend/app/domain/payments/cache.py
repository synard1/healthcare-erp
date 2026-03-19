"""
Payments-specific caching configurations.
"""
from app.core.cache.hybrid_cache import HybridCacheService, hybrid_cache_service

# Cache TTLs
PAYMENT_TTL = 300
PAYMENTS_LIST_TTL = 60


class PaymentCacheService:
    """Payment-specific cache service wrapper."""
    def __init__(self, cache_service: HybridCacheService):
        self.cache_service = cache_service

    def payment_key(self, payment_id: str) -> str:
        return f"payment:{payment_id}"

    def payments_list_key(self, hospital_id: str, status: str = None) -> str:
        if status:
            return f"payments:hospital:{hospital_id}:status:{status}"
        return f"payments:hospital:{hospital_id}:all"

    async def get_payment(self, payment_id: str):
        return await self.cache_service.get(self.payment_key(payment_id))

    async def set_payment(self, payment, ttl: int = PAYMENT_TTL):
        await self.cache_service.set(self.payment_key(str(payment.id)), payment, ttl=ttl)

    async def invalidate_payment(self, payment_id: str):
        await self.cache_service.delete(self.payment_key(payment_id))

    async def invalidate_payments_list(self, hospital_id: str):
        keys = [
            self.payments_list_key(hospital_id),
            self.payments_list_key(hospital_id, "pending"),
            self.payments_list_key(hospital_id, "verified"),
            self.payments_list_key(hospital_id, "failed"),
            self.payments_list_key(hospital_id, "disputed"),
        ]
        for key in keys:
            await self.cache_service.delete(key)


payment_cache_service = PaymentCacheService(hybrid_cache_service)
