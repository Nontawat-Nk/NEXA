# Signal Scoring

## Core rules

- Scores are bounded to `0..100`.
- Inputs are normalized with explicit ranges instead of opaque black-box models.
- Every asset score returns human-readable reasons.

## Implemented now

- `squeeze_risk_score`
- `accumulation_score`
- `distribution_score`
- `momentum_score`
- `relative_strength_score`
- `crowding_score`
- `onchain_score`
- `market regime`

## Next

- Add rolling percentile windows from persisted history.
- Replace static mock ranges with learned per-asset calibration.
- Add backtest attribution and hit-rate storage.

