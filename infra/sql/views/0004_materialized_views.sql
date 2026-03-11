create materialized view if not exists latest_asset_scores as
select distinct on (asset_id, timeframe)
  asset_id,
  timeframe,
  ts,
  composite_score,
  squeeze_risk_score,
  accumulation_score,
  crowding_score,
  relative_strength_score,
  reasons
from asset_scores
order by asset_id, timeframe, ts desc;

create unique index if not exists ux_latest_asset_scores on latest_asset_scores(asset_id, timeframe);

create materialized view if not exists latest_sector_scores as
select distinct on (sector_id, timeframe)
  sector_id,
  timeframe,
  ts,
  composite_score,
  relative_strength_vs_btc,
  reasons
from sector_scores
order by sector_id, timeframe, ts desc;

create unique index if not exists ux_latest_sector_scores on latest_sector_scores(sector_id, timeframe);

create materialized view if not exists latest_chain_scores as
select distinct on (chain_id, timeframe)
  chain_id,
  timeframe,
  ts,
  composite_score,
  flow_score,
  stablecoin_score,
  reasons
from chain_scores
order by chain_id, timeframe, ts desc;

create unique index if not exists ux_latest_chain_scores on latest_chain_scores(chain_id, timeframe);

create materialized view if not exists hourly_market_snapshot as
select
  time_bucket('1 hour', ts) as bucket,
  asset_id,
  avg(composite_score) as avg_score,
  max(squeeze_risk_score) as max_squeeze,
  max(crowding_score) as max_crowding
from asset_scores
group by 1, 2;

create unique index if not exists ux_hourly_market_snapshot on hourly_market_snapshot(bucket, asset_id);

