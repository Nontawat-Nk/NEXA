from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class BinancePayloadModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore", frozen=True)


class BinanceStreamEnvelope(BinancePayloadModel):
    stream: str
    data: dict[str, Any]


class BinanceFilterPayload(BinancePayloadModel):
    filter_type: str = Field(alias="filterType")
    tick_size: str | None = Field(default=None, alias="tickSize")
    step_size: str | None = Field(default=None, alias="stepSize")


class BinanceSymbolPayload(BinancePayloadModel):
    symbol: str
    status: str
    base_asset: str = Field(alias="baseAsset")
    quote_asset: str = Field(alias="quoteAsset")
    contract_type: str | None = Field(default=None, alias="contractType")
    price_precision: int = Field(alias="pricePrecision")
    quantity_precision: int = Field(alias="quantityPrecision")
    onboard_date: int | None = Field(default=None, alias="onboardDate")
    filters: list[BinanceFilterPayload]


class BinanceExchangeInfoPayload(BinancePayloadModel):
    symbols: list[BinanceSymbolPayload]


class BinanceTradeEvent(BinancePayloadModel):
    event_type: Literal["trade"] = Field(alias="e")
    event_time_ms: int = Field(alias="E")
    symbol: str = Field(alias="s")
    trade_id: int = Field(alias="t")
    price: str = Field(alias="p")
    quantity: str = Field(alias="q")
    trade_time_ms: int = Field(alias="T")
    is_buyer_maker: bool = Field(alias="m")


class BinanceKlinePayload(BinancePayloadModel):
    open_time_ms: int = Field(alias="t")
    close_time_ms: int = Field(alias="T")
    interval: str = Field(alias="i")
    open_price: str = Field(alias="o")
    close_price: str = Field(alias="c")
    high_price: str = Field(alias="h")
    low_price: str = Field(alias="l")
    volume: str = Field(alias="v")
    trade_count: int = Field(alias="n")
    is_closed: bool = Field(alias="x")
    quote_volume: str = Field(alias="q")
    taker_buy_base_volume: str = Field(alias="V")
    taker_buy_quote_volume: str = Field(alias="Q")


class BinanceKlineEvent(BinancePayloadModel):
    event_type: Literal["kline"] = Field(alias="e")
    event_time_ms: int = Field(alias="E")
    symbol: str = Field(alias="s")
    kline: BinanceKlinePayload = Field(alias="k")


class BinanceDepthEvent(BinancePayloadModel):
    event_type: Literal["depthUpdate"] = Field(alias="e")
    event_time_ms: int = Field(alias="E")
    transaction_time_ms: int | None = Field(default=None, alias="T")
    symbol: str = Field(alias="s")
    first_update_id: int = Field(alias="U")
    final_update_id: int = Field(alias="u")
    previous_final_update_id: int | None = Field(default=None, alias="pu")
    bids: list[tuple[str, str]] = Field(alias="b")
    asks: list[tuple[str, str]] = Field(alias="a")


class BinanceFundingRatePayload(BinancePayloadModel):
    symbol: str
    funding_rate: str = Field(alias="fundingRate")
    funding_time_ms: int = Field(alias="fundingTime")
    mark_price: str | None = Field(default=None, alias="markPrice")


class BinanceOpenInterestPayload(BinancePayloadModel):
    symbol: str
    sum_open_interest: str = Field(alias="sumOpenInterest")
    sum_open_interest_value: str | None = Field(default=None, alias="sumOpenInterestValue")
    timestamp_ms: int = Field(alias="timestamp")
