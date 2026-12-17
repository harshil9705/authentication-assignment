import math
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

from app.core.errors import TooManyAttemptsError


class LoginRateLimiter:
    """Sliding-window counter of *failed* logins, keyed by email and by client IP.

    In-memory, so it is per-process. Fine for a single instance; with several API
    replicas this would move to Redis behind the same interface.
    """

    def __init__(
        self,
        max_failed_per_email: int,
        max_failed_per_ip: int,
        window_seconds: int,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._limits = {"email": max_failed_per_email, "ip": max_failed_per_ip}
        self._window = window_seconds
        self._clock = clock
        self._failures: defaultdict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def ensure_allowed(self, email: str, ip: str) -> None:
        with self._lock:
            now = self._clock()
            for kind, key in self._keys(email, ip):
                attempts = self._prune(key, now)
                if len(attempts) >= self._limits[kind]:
                    retry_after = math.ceil(attempts[0] + self._window - now)
                    raise TooManyAttemptsError(retry_after_seconds=max(retry_after, 1))

    def record_failure(self, email: str, ip: str) -> None:
        with self._lock:
            now = self._clock()
            for _, key in self._keys(email, ip):
                self._failures[key].append(now)

    def reset(self, email: str) -> None:
        """A successful login clears the email counter (the IP counter keeps running)."""
        with self._lock:
            self._failures.pop(f"email:{email}", None)

    def _prune(self, key: str, now: float) -> deque[float]:
        attempts = self._failures[key]
        while attempts and attempts[0] <= now - self._window:
            attempts.popleft()
        return attempts

    @staticmethod
    def _keys(email: str, ip: str) -> list[tuple[str, str]]:
        return [("email", f"email:{email}"), ("ip", f"ip:{ip}")]
