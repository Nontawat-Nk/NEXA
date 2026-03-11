from app.services.adapters.interfaces import DerivativesSnapshot, FlowSnapshot
from app.services.signals.engine import SignalEngine


def test_signal_engine_computes_scores():
    engine = SignalEngine()
    signal = engine.compute_asset_signal(
        "BTC",
        DerivativesSnapshot(
            symbol="BTC",
            funding_rate=0.0008,
            open_interest=4200000000,
            open_interest_z=1.8,
            long_short_ratio=1.1,
            long_liq_1h=5000000,
            short_liq_1h=7800000,
            crowding_percentile=68,
            liquidation_proximity=72,
            taker_imbalance=0.18,
        ),
        FlowSnapshot(
            symbol="BTC",
            stablecoin_netflow=125000000,
            exchange_netflow=-42000000,
            bridge_inflow=58000000,
            whale_bias="accumulating",
            onchain_accumulation=65,
        ),
    )
    assert signal["composite_score"] > 0
    assert len(signal["reasons"]) == 3
