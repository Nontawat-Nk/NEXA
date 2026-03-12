from __future__ import annotations

from app.features.helpers import safe_ratio
from app.features.types import OrderBookSnapshotInput, TradeInput


def compute_orderbook_imbalance(snapshot: OrderBookSnapshotInput, level_count: int = 5) -> float | None:
    bids = [level.quantity for level in snapshot.levels if level.side == "bid" and level.level_index < level_count]
    asks = [level.quantity for level in snapshot.levels if level.side == "ask" and level.level_index < level_count]
    total_bid = sum(bids)
    total_ask = sum(asks)
    denominator = total_bid + total_ask
    if denominator == 0:
        return None
    return (total_bid - total_ask) / denominator


def compute_trade_imbalance(trades: list[TradeInput]) -> float | None:
    if not trades:
        return None
    buy_volume = sum(trade.quote_quantity for trade in trades if not trade.is_buyer_maker)
    sell_volume = sum(trade.quote_quantity for trade in trades if trade.is_buyer_maker)
    denominator = buy_volume + sell_volume
    if denominator == 0:
        return None
    return (buy_volume - sell_volume) / denominator


def compute_spread_bps(snapshot: OrderBookSnapshotInput) -> float | None:
    if snapshot.best_bid_price is None or snapshot.best_ask_price is None:
        return None
    midpoint = (snapshot.best_bid_price + snapshot.best_ask_price) / 2.0
    ratio = safe_ratio(snapshot.best_ask_price - snapshot.best_bid_price, midpoint)
    return None if ratio is None else ratio * 10_000.0


def compute_microstructure_features(
    order_book: OrderBookSnapshotInput | None,
    trades: list[TradeInput],
) -> dict[str, float | None]:
    return {
        "micro_spread_bps": compute_spread_bps(order_book) if order_book else None,
        "micro_orderbook_imbalance_top5": compute_orderbook_imbalance(order_book) if order_book else None,
        "micro_trade_imbalance_50": compute_trade_imbalance(trades),
    }
