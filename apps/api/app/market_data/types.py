from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def ensure_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class StreamKind(str, Enum):
    TRADE = "trade"
    KLINE = "kline"
    ORDER_BOOK = "order_book"
    FUNDING_RATE = "funding_rate"
    OPEN_INTEREST = "open_interest"


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class NormalizedSymbolMetadata(FrozenModel):
    exchange_code: str
    symbol: str
    base_asset: str
    quote_asset: str
    status: str
    contract_type: str | None = None
    price_precision: int
    quantity_precision: int
    tick_size: Decimal | None = None
    step_size: Decimal | None = None
    onboard_at: datetime | None = None

    _normalize_onboard_at = field_validator("onboard_at", mode="after")(ensure_utc)


class NormalizedOhlcvBar(FrozenModel):
    symbol: str
    interval: str
    open_time: datetime
    close_time: datetime
    open_price: Decimal
    high_price: Decimal
    low_price: Decimal
    close_price: Decimal
    volume: Decimal
    quote_volume: Decimal
    trade_count: int
    taker_buy_base_volume: Decimal
    taker_buy_quote_volume: Decimal
    is_closed: bool = True
    source_event_time: datetime | None = None

    _normalize_open_time = field_validator("open_time", mode="after")(ensure_utc)
    _normalize_close_time = field_validator("close_time", mode="after")(ensure_utc)
    _normalize_source_event_time = field_validator("source_event_time", mode="after")(ensure_utc)


class NormalizedTrade(FrozenModel):
    symbol: str
    trade_id: int
    event_time: datetime
    trade_time: datetime
    price: Decimal
    quantity: Decimal
    quote_quantity: Decimal
    is_buyer_maker: bool

    _normalize_event_time = field_validator("event_time", mode="after")(ensure_utc)
    _normalize_trade_time = field_validator("trade_time", mode="after")(ensure_utc)


class NormalizedOrderBookLevel(FrozenModel):
    side: str
    level_index: int = Field(ge=0)
    price: Decimal
    quantity: Decimal
    notional: Decimal

    @field_validator("side")
    @classmethod
    def validate_side(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"bid", "ask"}:
            raise ValueError("order book side must be 'bid' or 'ask'")
        return normalized


class NormalizedOrderBookSnapshot(FrozenModel):
    symbol: str
    event_time: datetime
    transaction_time: datetime | None = None
    first_update_id: int
    final_update_id: int
    previous_final_update_id: int | None = None
    bids: list[NormalizedOrderBookLevel]
    asks: list[NormalizedOrderBookLevel]
    depth_levels: int = Field(ge=1)
    best_bid_price: Decimal | None = None
    best_bid_quantity: Decimal | None = None
    best_ask_price: Decimal | None = None
    best_ask_quantity: Decimal | None = None
    spread: Decimal | None = None

    _normalize_event_time = field_validator("event_time", mode="after")(ensure_utc)
    _normalize_transaction_time = field_validator("transaction_time", mode="after")(ensure_utc)

    @model_validator(mode="after")
    def populate_top_of_book(self) -> "NormalizedOrderBookSnapshot":
        best_bid = self.bids[0] if self.bids else None
        best_ask = self.asks[0] if self.asks else None
        spread = None
        if best_bid and best_ask:
            spread = best_ask.price - best_bid.price
        object.__setattr__(self, "best_bid_price", best_bid.price if best_bid else None)
        object.__setattr__(self, "best_bid_quantity", best_bid.quantity if best_bid else None)
        object.__setattr__(self, "best_ask_price", best_ask.price if best_ask else None)
        object.__setattr__(self, "best_ask_quantity", best_ask.quantity if best_ask else None)
        object.__setattr__(self, "spread", spread)
        return self


class NormalizedFundingRate(FrozenModel):
    symbol: str
    funding_time: datetime
    funding_rate: Decimal
    mark_price: Decimal | None = None

    _normalize_funding_time = field_validator("funding_time", mode="after")(ensure_utc)


class NormalizedOpenInterest(FrozenModel):
    symbol: str
    period: str
    snapshot_time: datetime
    open_interest: Decimal
    open_interest_value: Decimal | None = None

    _normalize_snapshot_time = field_validator("snapshot_time", mode="after")(ensure_utc)
