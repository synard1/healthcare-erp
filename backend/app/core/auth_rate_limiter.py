import logging
import time
from typing import Optional, Tuple
from collections import defaultdict
from fastapi import Request

logger = logging.getLogger(__name__)

MAX_FAILED_ATTEMPTS = 5
FAILED_ATTEMPT_WINDOW = 60
LOCKOUT_DURATION = 300

_failed_attempts = defaultdict(list)

def get_client_ip(request):
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    return request.client.host if request.client else "unknown"

def record_failed_attempt(ip):
    now = time.time()
    attempts = _failed_attempts[ip]
    cutoff = now - FAILED_ATTEMPT_WINDOW
    while attempts and attempts[0][0] < cutoff:
        attempts.pop(0)
    attempts.append((now, 1))
    current_count = sum(count for _, count in attempts)
    logger.warning(f"Failed login attempt from IP {ip}. Count: {current_count}")
    return current_count

def reset_failed_attempts(ip):
    if ip in _failed_attempts:
        del _failed_attempts[ip]
        logger.info(f"Reset failed attempts for IP {ip} after successful login")

def is_ip_locked(ip):
    if ip not in _failed_attempts:
        return False, None
    attempts = _failed_attempts[ip]
    now = time.time()
    cutoff = now - FAILED_ATTEMPT_WINDOW
    while attempts and attempts[0][0] < cutoff:
        attempts.pop(0)
    if not attempts:
        return False, None
    current_count = sum(count for _, count in attempts)
    if current_count >= MAX_FAILED_ATTEMPTS:
        newest_attempt = attempts[-1][0]
        lockout_end = newest_attempt + LOCKOUT_DURATION
        if now < lockout_end:
            remaining = int(lockout_end - now)
            return True, remaining
        del _failed_attempts[ip]
        return False, None
    return False, None

async def check_auth_rate_limit(request):
    from fastapi import HTTPException, status
    ip = get_client_ip(request)
    is_locked, remaining = is_ip_locked(ip)
    if is_locked:
        logger.warning(f"IP {ip} is locked out. Retry after {remaining}s")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed attempts. Please try again in {remaining} seconds.",
            headers={"Retry-After": str(remaining)}
        )
