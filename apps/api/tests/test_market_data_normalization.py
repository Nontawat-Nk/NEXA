from decimal import Decimal

from app.market_data.normalizers import (
    normalize_depth_event,
    normalize_kline_event,
    normalize_rest_kline_row,
    normalize_symbol_metadata,
    normalize_trade_event,
)


def test_normalize_symbol_metadata_extracts_tick_and_step_sizes():
    payload = {
        "symbol": "BTCUSDT",
        "status": "TRADING",
        "baseAsset": "BTC",
        "quoteAsset": "USDT",
        "contractType": "PERPETUAL",
        "pricePrecision": 2,
        "quantityPrecision": 3,
        "onboardDate": 1710000000000,
        "filters": [
            {"filterType": "PRICE_FILTER", "tickSize": "0.10"},
            {"filterType": "LOT_SIZE", "stepSize": "0.001"},
        ],
    }

    normalized = normalize_symbol_metadata("BINANCE_FUTURES", payload)

    assert normalized.symbol == "BTCUSDT"
    assert normalized.tick_size == Decimal("0.10")
    assert normalized.step_size == Decimal("0.001")
    assert normalized.onboard_at.isoformat().endswith("+00:00")


def test_normalize_rest_kline_row_produces_decimal_ohlcv_bar():
    row = [
        1710000000000,
        "62000.1",
        "62100.0",
        "61950.0",
        "62050.5",
        "123.45",
        1710000059999,
        "7654321.12",
        42,
        "55.5",
        "3445678.90",
        "0",
    ]

    normalized = normalize_rest_kline_row("BTCUSDT", "1m", row)

    assert normalized.symbol == "BTCUSDT"
    assert normalized.interval == "1m"
    assert normalized.open_price == Decimal("62000.1")
    assert normalized.quote_volume == Decimal("7654321.12")
    assert normalized.trade_count == 42


def test_normalize_trade_event_calculates_quote_quantity():
    payload = {
        "e": "trade",
        "E": 1710000001000,
        "s": "BTCUSDT",
        "t": 1001,
        "p": "62000.5",
        "q": "0.010",
        "T": 1710000000999,
        "m": True,
    }

    normalized = normalize_trade_event(payload)

    assert normalized.trade_id == 1001
    assert normalized.quote_quantity == Decimal("620.0050")
    assert normalized.is_buyer_maker is True


def test_normalize_kline_event_preserves_open_bar_updates():
    payload = {
        "e": "kline",
        "E": 1710000060000,
        "s": "BTCUSDT",
        "k": {
            "t": 1710000000000,
            "T": 1710000059999,
            "i": "1m",
            "o": "62000.1",
            "c": "62050.5",
            "h": "62100.0",
            "l": "61950.0",
            "v": "123.45",
            "n": 42,
            "x": False,
            "q": "7654321.12",
            "V": "55.5",
            "Q": "3445678.90",
        },
    }

    normalized = normalize_kline_event(payload)

    assert normalized.is_closed is False
    assert normalized.source_event_time.isoformat().endswith("+00:00")


def test_normalize_depth_event_builds_top_of_book_and_levels():
    payload = {
        "e": "depthUpdate",
        "E": 1710000002000,
        "T": 1710000001999,
        "s": "BTCUSDT",
        "U": 10,
        "u": 12,
        "pu": 9,
        "b": [["62000.0", "1.2"], ["61999.9", "0.8"]],
        "a": [["62000.5", "1.0"], ["62001.0", "2.0"]],
    }

    normalized = normalize_depth_event(payload)

    assert normalized.best_bid_price == Decimal("62000.0")
    assert normalized.best_ask_price == Decimal("62000.5")
    assert normalized.spread == Decimal("0.5")
    assert normalized.bids[0].notional == Decimal("74400.00")
    assert normalized.depth_levels == 2
