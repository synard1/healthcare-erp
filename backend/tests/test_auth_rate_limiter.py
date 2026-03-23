import pytest
from unittest.mock import patch, MagicMock
from app.core.auth_rate_limiter import get_client_ip, record_failed_attempt, reset_failed_attempts, is_ip_locked, check_auth_rate_limit, _failed_attempts
from fastapi import Request, HTTPException
import time

@pytest.fixture
def mock_request():
    request = MagicMock(spec=Request)
    request.client.host = "127.0.0.1"
    request.headers = {}
    return request

@pytest.fixture(autouse=True)
def reset_state():
    _failed_attempts.clear()
    yield
    _failed_attempts.clear()

def test_get_client_ip_forwarded(mock_request):
    mock_request.headers = {"X-Forwarded-For": "10.0.0.1, 192.168.1.1"}
    ip = get_client_ip(mock_request)
    assert ip == "10.0.0.1"

def test_get_client_ip_real_ip(mock_request):
    mock_request.headers = {"X-Real-IP": "10.0.0.2"}
    ip = get_client_ip(mock_request)
    assert ip == "10.0.0.2"

def test_get_client_ip_client_host(mock_request):
    ip = get_client_ip(mock_request)
    assert ip == "127.0.0.1"

def test_record_failed_attempt():
    ip = "192.168.1.10"
    count = record_failed_attempt(ip)
    assert count == 1
    count = record_failed_attempt(ip)
    assert count == 2

def test_reset_failed_attempts():
    ip = "192.168.1.11"
    record_failed_attempt(ip)
    record_failed_attempt(ip)
    assert len(_failed_attempts[ip]) == 2
    reset_failed_attempts(ip)
    assert ip not in _failed_attempts

def test_is_ip_locked():
    ip = "192.168.1.12"
    # Less than max attempts
    for _ in range(4):
        record_failed_attempt(ip)

    locked, remaining = is_ip_locked(ip)
    assert not locked
    assert remaining is None

    # Reach max attempts
    record_failed_attempt(ip)
    locked, remaining = is_ip_locked(ip)
    assert locked
    assert remaining is not None
    assert remaining > 0 and remaining <= 300

@pytest.mark.asyncio
async def test_check_auth_rate_limit_allow(mock_request):
    # Should not raise exception
    await check_auth_rate_limit(mock_request)

@pytest.mark.asyncio
async def test_check_auth_rate_limit_block(mock_request):
    ip = "127.0.0.1"
    for _ in range(5):
        record_failed_attempt(ip)

    with pytest.raises(HTTPException) as excinfo:
        await check_auth_rate_limit(mock_request)

    assert excinfo.value.status_code == 429
    assert "Too many failed attempts" in excinfo.value.detail
