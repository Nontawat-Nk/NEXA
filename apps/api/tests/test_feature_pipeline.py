from datetime import datetime, timedelta, timezone

from app.features.pipeline import BatchFeaturePipeline
from app.features.types import CandleInput, FeatureInputBundle, FundingRateInput, OpenInterestInput, OrderBookLevelInput, OrderBookSnapshotInput, TradeInput


class FakeRepository:
    def __init__(self, bundle: FeatureInputBundle) -> None:
        self._bundle = bundle
        self.feature_snapshots = []
        self.regime_state = None

    def list_instruments(self, symbols=None):
        return [(self._bundle.instrument_id, self._bundle.symbol)]

    def load_feature_input_bundle(self, instrument_id, symbol, interval):
        return self._bundle

    def upsert_feature_snapshot(self, snapshot):
        self.feature_snapshots.append(snapshot)

    def upsert_regime_state(self, regime_state):
        self.regime_state = regime_state


def make_bundle() -> FeatureInputBundle:
    start = datetime(2026, 3, 12, 0, 0, tzinfo=timezone.utc)
    candles = []
    for index in range(60):
        close_price = 100.0 + index
        candles.append(
            CandleInput(
                open_time=start + timedelta(minutes=index),
                close_time=start + timedelta(minutes=index, seconds=59),
                open_price=close_price - 0.5,
                high_price=close_price + 1.0,
                low_price=close_price - 1.0,
                close_price=close_price,
                volume=10.0 + index,
                quote_volume=(10.0 + index) * close_price,
                taker_buy_quote_volume=((10.0 + index) * close_price) * 0.6,
                is_closed=True,
            )
        )

    candles.append(
        CandleInput(
            open_time=start + timedelta(minutes=60),
            close_time=start + timedelta(minutes=60, seconds=59),
            open_price=1_000.0,
            high_price=1_001.0,
            low_price=999.0,
            close_price=1_000.0,
            volume=999.0,
            quote_volume=999_000.0,
            taker_buy_quote_volume=999_000.0,
            is_closed=False,
        )
    )

    return FeatureInputBundle(
        instrument_id=1,
        symbol="BTCUSDT",
        interval="1m",
        candles=candles,
        trades=[
            TradeInput(
                trade_time=candles[59].close_time - timedelta(seconds=1),
                price=159.0,
                quantity=0.5,
                quote_quantity=79.5,
                is_buyer_maker=False,
            )
        ],
        order_book=OrderBookSnapshotInput(
            event_time=candles[59].close_time,
            best_bid_price=159.9,
            best_bid_quantity=2.0,
            best_ask_price=160.1,
            best_ask_quantity=1.5,
            levels=[
                OrderBookLevelInput(side="bid", level_index=0, price=159.9, quantity=2.0),
                OrderBookLevelInput(side="ask", level_index=0, price=160.1, quantity=1.5),
            ],
        ),
        funding_rate=FundingRateInput(
            funding_time=candles[59].close_time,
            funding_rate=0.0002,
            mark_price=160.0,
        ),
        open_interest=[
            OpenInterestInput(snapshot_time=candles[58].close_time, open_interest=1_000.0, open_interest_value=160_000.0),
            OpenInterestInput(snapshot_time=candles[59].close_time, open_interest=1_020.0, open_interest_value=163_000.0),
        ],
    )


def test_batch_feature_pipeline_ignores_future_unclosed_candle():
    repository = FakeRepository(make_bundle())
    pipeline = BatchFeaturePipeline(repository)

    result = pipeline.run(interval="1m", symbols=["BTCUSDT"])

    assert len(result.feature_snapshots) == 1
    snapshot = result.feature_snapshots[0]
    assert snapshot.close_price == 159.0
    assert snapshot.input_bar_count == 60
    assert snapshot.source_bar_close_time == repository._bundle.candles[59].close_time
    assert repository.regime_state is not None
    assert repository.regime_state.leader_symbol == "BTCUSDT"
