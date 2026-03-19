import asyncio
import logging
logging.basicConfig(level=logging.ERROR)
from app.core.rate_limiter import tenant_rate_limiter

class MockRequest:
    def __init__(self):
        self.client = type('MockClient', (), {'host': '1.2.3.4'})()
        self.headers = {}
        self.state = type('MockState', (), {})()

async def test():
    req = MockRequest()
    dep = tenant_rate_limiter.limit('10/minute')
    await dep(req)
    
asyncio.run(test())
