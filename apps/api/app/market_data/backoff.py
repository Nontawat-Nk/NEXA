from __future__ import annotations


class ExponentialBackoff:
    def __init__(self, initial_seconds: float, max_seconds: float) -> None:
        self._initial_seconds = initial_seconds
        self._max_seconds = max_seconds
        self._current_seconds = initial_seconds

    def next_delay(self) -> float:
        delay = self._current_seconds
        self._current_seconds = min(self._current_seconds * 2, self._max_seconds)
        return delay

    def reset(self) -> None:
        self._current_seconds = self._initial_seconds
