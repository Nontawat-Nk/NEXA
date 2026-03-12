import pytest

from app.core.config import Settings
from app.market_data.adapters.binance import BinanceFuturesAdapter


@pytest.mark.asyncio
async def test_fetch_symbol_metadata_filters_requested_symbols(monkeypatch):
    settings = Settings()
    adapter = BinanceFuturesAdapter(settings)

    async def fake_get_json(path, params=None):
        assert path == "/fapi/v1/exchangeInfo"
        return {
            "symbols": [
                {
                    "symbol": "BTCUSDT",
                    "status": "TRADING",
                    "baseAsset": "BTC",
                    "quoteAsset": "USDT",
                    "contractType": "PERPETUAL",
                    "pricePrecision": 2,
                    "quantityPrecision": 3,
                    "filters": [
                        {"filterType": "PRICE_FILTER", "tickSize": "0.10"},
                        {"filterType": "LOT_SIZE", "stepSize": "0.001"},
                    ],
                },
                {
                    "symbol": "ETHUSDT",
                    "status": "TRADING",
                    "baseAsset": "ETH",
                    "quoteAsset": "USDT",
                    "contractType": "PERPETUAL",
                    "pricePrecision": 2,
                    "quantityPrecision": 3,
                    "filters": [
                        {"filterType": "PRICE_FILTER", "tickSize": "0.01"},
                        {"filterType": "LOT_SIZE", "stepSize": "0.001"},
                    ],
                },
            ]
        }

    monkeypatch.setattr(adapter, "_get_json", fake_get_json)

    rows = await adapter.fetch_symbol_metadata(["ETHUSDT"])

    assert [row.symbol for row in rows] == ["ETHUSDT"]


@pytest.mark.asyncio
async def test_fetch_historical_ohlcv_normalizes_rows(monkeypatch):
    settings = Settings()
    adapter = BinanceFuturesAdapter(settings)

    async def fake_get_json(path, params=None):
        assert path == "/fapi/v1/klines"
        assert params["symbol"] == "BTCUSDT"
        return [
            [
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
        ]

    monkeypatch.setattr(adapter, "_get_json", fake_get_json)

    rows = await adapter.fetch_historical_ohlcv("BTCUSDT", "1m", limit=1)

    assert len(rows) == 1
    assert rows[0].interval == "1m"
    assert rows[0].symbol == "BTCUSDT"


def test_build_combined_stream_url_includes_trade_kline_and_depth():
    settings = Settings()
    adapter = BinanceFuturesAdapter(settings)

    url = adapter.build_combined_stream_url(
        symbols=["BTCUSDT"],
        intervals=["1m", "5m"],
        depth_levels=20,
        depth_speed_ms=100,
    )

    assert "btcusdt@trade" in url
    assert "btcusdt@kline_1m" in url
    assert "btcusdt@kline_5m" in url
    assert "btcusdt@depth20@100ms" in url
