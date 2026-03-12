from __future__ import annotations

from typing import Any


def flatten_reasons(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "code": item.get("code") or item.get("key"),
            "message": item.get("message"),
            "metric": item.get("metric") or item.get("key"),
            "value": item.get("value"),
            "threshold": item.get("threshold"),
            "comparison": item.get("comparison"),
        }
        for item in items
    ]


def summarize_signal_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "as_of_time": row.get("as_of_time"),
            "strategy": row.get("strategy"),
            "symbol": row.get("symbol"),
            "direction": row.get("direction"),
            "regime": row.get("regime"),
            "confidence": row.get("confidence"),
            "rr": row.get("rr"),
            "entry": row.get("entry"),
            "stop": row.get("stop"),
        }
        for row in rows
    ]
