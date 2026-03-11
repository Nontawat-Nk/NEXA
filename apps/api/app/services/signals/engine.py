from __future__ import annotations

from typing import Dict, List

from app.services.adapters.interfaces import ChainMetric, DerivativesSnapshot, FlowSnapshot, SectorMetric
from app.services.signals.normalization import average, clamp, normalize_ratio


class SignalEngine:
    def compute_asset_signal(self, symbol: str, derivatives: DerivativesSnapshot, flows: FlowSnapshot) -> Dict[str, object]:
        funding_z = normalize_ratio(derivatives.funding_rate, -0.002, 0.0035)
        oi_z = normalize_ratio(derivatives.open_interest_z, -2.0, 4.0)
        price_extension = normalize_ratio(abs(derivatives.taker_imbalance), 0.0, 0.65)
        squeeze = clamp(
            (0.25 * funding_z)
            + (0.25 * oi_z)
            + (0.20 * derivatives.crowding_percentile)
            + (0.15 * price_extension)
            + (0.15 * derivatives.liquidation_proximity)
        )

        exchange_outflow_score = normalize_ratio(-flows.exchange_netflow, -350_000_000, 350_000_000)
        stablecoin_inflow_score = normalize_ratio(flows.stablecoin_netflow, -250_000_000, 350_000_000)
        low_crowding_bonus = 100.0 - derivatives.crowding_percentile
        accumulation = clamp(
            (0.30 * exchange_outflow_score)
            + (0.20 * stablecoin_inflow_score)
            + (0.20 * normalize_ratio(derivatives.taker_imbalance, -0.4, 0.4))
            + (0.15 * low_crowding_bonus)
            + (0.15 * flows.onchain_accumulation)
        )

        distribution = clamp(
            (0.35 * normalize_ratio(flows.exchange_netflow, -350_000_000, 350_000_000))
            + (0.25 * derivatives.crowding_percentile)
            + (0.20 * funding_z)
            + (0.20 * normalize_ratio(derivatives.long_liq_1h, 0.0, 25_000_000))
        )

        momentum = clamp(
            average(
                [
                    normalize_ratio(derivatives.taker_imbalance, -0.55, 0.55),
                    normalize_ratio(derivatives.open_interest_z, -2.0, 4.0),
                    normalize_ratio(derivatives.short_liq_1h - derivatives.long_liq_1h, -20_000_000, 20_000_000),
                ]
            )
        )

        relative_strength = clamp(
            average(
                [
                    normalize_ratio(stablecoin_inflow_score, 0.0, 100.0),
                    normalize_ratio(flows.bridge_inflow, 0.0, 160_000_000),
                    normalize_ratio(derivatives.short_liq_1h, 0.0, 20_000_000),
                ]
            )
        )

        crowding = clamp(
            average(
                [
                    derivatives.crowding_percentile,
                    funding_z,
                    oi_z,
                    normalize_ratio(derivatives.long_short_ratio, 0.75, 1.45),
                ]
            )
        )

        onchain = clamp(average([flows.onchain_accumulation, stablecoin_inflow_score, exchange_outflow_score]))
        composite = clamp(
            (0.22 * accumulation)
            + (0.18 * momentum)
            + (0.18 * relative_strength)
            + (0.12 * onchain)
            + (0.15 * (100.0 - crowding))
            + (0.15 * (100.0 - distribution))
        )

        reasons = [
            f"{symbol} funding at {derivatives.funding_rate * 100:.3f}% with OI z-score {derivatives.open_interest_z:.2f}",
            f"Stablecoin netflow {flows.stablecoin_netflow / 1_000_000:.1f}M USD and exchange netflow {flows.exchange_netflow / 1_000_000:.1f}M USD",
            f"Crowding percentile {derivatives.crowding_percentile:.1f} and liquidation proximity {derivatives.liquidation_proximity:.1f}",
        ]
        return {
            "squeeze_risk_score": round(squeeze, 2),
            "accumulation_score": round(accumulation, 2),
            "distribution_score": round(distribution, 2),
            "momentum_score": round(momentum, 2),
            "relative_strength_score": round(relative_strength, 2),
            "crowding_score": round(crowding, 2),
            "onchain_score": round(onchain, 2),
            "composite_score": round(composite, 2),
            "reasons": reasons,
        }

    def compute_market_regime(
        self,
        btc_signal: Dict[str, object],
        chain_metrics: List[ChainMetric],
        sector_metrics: List[SectorMetric],
    ) -> Dict[str, object]:
        btc_trend = float(btc_signal["momentum_score"])
        alt_strength = average(metric.rs_vs_btc for metric in sector_metrics)
        leverage_heat = float(btc_signal["crowding_score"])
        stablecoin_liquidity = average(metric.stablecoin_score for metric in chain_metrics)
        onchain_participation = average(metric.flow_score for metric in chain_metrics)
        confidence = clamp(average([btc_trend, alt_strength, stablecoin_liquidity, onchain_participation]))

        regime = "neutral"
        if btc_trend >= 72 and alt_strength >= 70 and leverage_heat < 75:
            regime = "risk_on"
        if btc_trend >= 80 and alt_strength >= 75 and leverage_heat >= 75:
            regime = "euphoric"
        if btc_trend < 45 and onchain_participation < 50 and stablecoin_liquidity < 55:
            regime = "risk_off"
        if leverage_heat >= 82 and btc_trend < 55:
            regime = "flush"

        reasons = [
            f"BTC trend score {btc_trend:.1f}",
            f"Alt strength score {alt_strength:.1f}",
            f"Leverage heat {leverage_heat:.1f} versus stablecoin liquidity {stablecoin_liquidity:.1f}",
        ]
        return {
            "regime": regime,
            "confidence": round(confidence, 2),
            "btc_trend_score": round(btc_trend, 2),
            "alt_strength_score": round(alt_strength, 2),
            "leverage_heat_score": round(leverage_heat, 2),
            "stablecoin_liquidity_score": round(stablecoin_liquidity, 2),
            "onchain_participation_score": round(onchain_participation, 2),
            "reasons": reasons,
        }

    def compute_sector_score(self, sector: SectorMetric) -> float:
        return round(
            clamp(
                (0.25 * sector.rs_vs_btc)
                + (0.20 * sector.volume_acceleration)
                + (0.20 * sector.tvl_growth)
                + (0.20 * sector.fees_growth)
                + (0.15 * sector.perp_participation)
            ),
            2,
        )

    def compute_chain_score(self, chain: ChainMetric) -> float:
        return round(
            clamp(
                average(
                    [
                        chain.tvl_score,
                        chain.flow_score,
                        chain.volume_score,
                        chain.fees_score,
                        chain.stablecoin_score,
                    ]
                )
            ),
            2,
        )
