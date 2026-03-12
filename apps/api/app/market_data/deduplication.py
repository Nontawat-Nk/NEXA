from __future__ import annotations

from collections import defaultdict


class StreamDeduplicator:
    def __init__(self) -> None:
        self._last_trade_id: dict[str, int] = {}
        self._last_order_book_update_id: dict[str, int] = {}
        self._last_kline_key: dict[tuple[str, str], str] = {}

    def should_accept_trade(self, symbol: str, trade_id: int) -> bool:
        last_trade_id = self._last_trade_id.get(symbol)
        if last_trade_id is not None and trade_id <= last_trade_id:
            return False
        self._last_trade_id[symbol] = trade_id
        return True

    def should_accept_order_book(self, symbol: str, final_update_id: int) -> bool:
        last_update_id = self._last_order_book_update_id.get(symbol)
        if last_update_id is not None and final_update_id <= last_update_id:
            return False
        self._last_order_book_update_id[symbol] = final_update_id
        return True

    def should_accept_kline(self, symbol: str, interval: str, open_time_key: str) -> bool:
        key = (symbol, interval)
        last_key = self._last_kline_key.get(key)
        if last_key == open_time_key:
            return False
        self._last_kline_key[key] = open_time_key
        return True


class FailureCounter:
    def __init__(self) -> None:
        self._counts: dict[str, int] = defaultdict(int)

    def increment(self, key: str) -> int:
        self._counts[key] += 1
        return self._counts[key]

    def reset(self, key: str) -> None:
        self._counts.pop(key, None)
