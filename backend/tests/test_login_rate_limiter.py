"""Unit tests for the sliding window, using a fake clock (no database needed)."""

import pytest

from app.core.errors import TooManyAttemptsError
from app.services.login_rate_limiter import LoginRateLimiter


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def limiter(clock: FakeClock) -> LoginRateLimiter:
    return LoginRateLimiter(
        max_failed_per_email=3, max_failed_per_ip=5, window_seconds=60, clock=clock
    )


def fail(limiter: LoginRateLimiter, times: int, email: str = "a@x.com", ip: str = "1.1.1.1"):
    for _ in range(times):
        limiter.record_failure(email, ip)


def test_blocks_email_after_limit_and_reports_retry_after(limiter, clock):
    fail(limiter, 3)
    clock.now += 10

    with pytest.raises(TooManyAttemptsError) as exc:
        limiter.ensure_allowed("a@x.com", "9.9.9.9")

    assert exc.value.retry_after_seconds == 50


def test_failures_expire_after_the_window(limiter, clock):
    fail(limiter, 3)
    clock.now += 61

    limiter.ensure_allowed("a@x.com", "1.1.1.1")  # does not raise


def test_blocks_ip_spraying_many_emails(limiter):
    for i in range(5):
        fail(limiter, 1, email=f"user{i}@x.com")

    with pytest.raises(TooManyAttemptsError):
        limiter.ensure_allowed("fresh@x.com", "1.1.1.1")


def test_successful_login_resets_email_counter(limiter):
    fail(limiter, 2)
    limiter.reset("a@x.com")
    fail(limiter, 2)

    limiter.ensure_allowed("a@x.com", "2.2.2.2")  # 2 < 3 since the reset
