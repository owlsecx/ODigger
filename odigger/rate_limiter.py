from __future__ import annotations

import threading
import time

# ══════════════════════════════════════════════════════════════
#  RATE LIMITER
# ══════════════════════════════════════════════════════════════


class RateLimiter:
    """Token-bucket per-thread rate limiter."""

    def __init__(self, delay: float) -> None:
        self._delay = delay
        self._lock  = threading.Lock()
        self._last  = 0.0

    def wait(self) -> None:
        if self._delay <= 0:
            return
        with self._lock:
            now  = time.monotonic()
            wait = self._delay - (now - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
