from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import UTC, date, datetime


def _utc_today() -> date:
    return datetime.now(UTC).date()


class DailyMessageBudget:
    """Count questions across all visitors and refuse once the UTC day's cap is hit.

    In-memory on purpose: one public process, and a restart only makes the cap
    more generous for the rest of that day. A cap of 0 or less disables it.
    """

    def __init__(self, limit: int, today: Callable[[], date] = _utc_today) -> None:
        self.limit = limit
        self._today = today
        self._day = today()
        self._used = 0
        self._lock = threading.Lock()

    def try_consume(self) -> bool:
        if self.limit <= 0:
            return True
        with self._lock:
            current = self._today()
            if current != self._day:
                self._day = current
                self._used = 0
            if self._used >= self.limit:
                return False
            self._used += 1
            return True
