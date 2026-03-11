create table if not exists assets (
  id bigserial primary key,
  symbol text not null,
  base_symbol text,
  name text,
  asset_type text not null,
  category_primary text,
  sector text,
  chain text,
  coingecko_id text unique,
  is_active boolean default true,
  created_at timestamptz default now()
);

create unique index if not exists ux_assets_symbol_coingecko on assets(symbol, coingecko_id);

create table if not exists exchanges (
  id bigserial primary key,
  name text not null unique,
  exchange_type text not null,
  region text,
  active boolean default true
);

create table if not exists chains (
  id bigserial primary key,
  name text not null unique,
  chain_slug text unique,
  layer_type text,
  is_active boolean default true
);

create table if not exists sectors (
  id bigserial primary key,
  name text not null unique,
  description text
);

create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  email text unique,
  created_at timestamptz default now()
);

create table if not exists watchlists (
  id bigserial primary key,
  user_id uuid not null references users(id),
  name text not null,
  created_at timestamptz default now()
);

create table if not exists watchlist_items (
  watchlist_id bigint not null references watchlists(id),
  asset_id bigint not null references assets(id),
  primary key (watchlist_id, asset_id)
);

create table if not exists prices_ohlcv (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  venue text not null,
  timeframe text not null,
  open numeric(24,10) not null,
  high numeric(24,10) not null,
  low numeric(24,10) not null,
  close numeric(24,10) not null,
  volume numeric(32,10),
  quote_volume numeric(32,10),
  trades_count bigint,
  primary key (ts, asset_id, venue, timeframe)
);

create table if not exists trade_ticks (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  venue text not null,
  price numeric(24,10) not null,
  qty numeric(32,10) not null,
  side text,
  trade_id text,
  primary key (ts, asset_id, venue, trade_id)
);

create table if not exists futures_open_interest (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  exchange_id bigint references exchanges(id),
  oi_usd numeric(32,10),
  oi_native numeric(32,10),
  source text not null,
  primary key (ts, asset_id, exchange_id, source)
);

create table if not exists funding_rates (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  exchange_id bigint references exchanges(id),
  funding_rate numeric(18,10),
  annualized_rate numeric(18,10),
  source text not null,
  primary key (ts, asset_id, exchange_id, source)
);

create table if not exists long_short_ratios (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  exchange_id bigint references exchanges(id),
  ratio_type text not null,
  long_ratio numeric(18,10),
  short_ratio numeric(18,10),
  ls_ratio numeric(18,10),
  source text not null,
  primary key (ts, asset_id, exchange_id, ratio_type, source)
);

create table if not exists liquidations (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  exchange_id bigint references exchanges(id),
  side text not null,
  liquidation_usd numeric(32,10) not null,
  source text not null,
  primary key (ts, asset_id, exchange_id, side, source)
);

create table if not exists orderbook_snapshots (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  venue text not null,
  bid_1 numeric(24,10),
  ask_1 numeric(24,10),
  spread_bps numeric(18,10),
  bid_depth_1pct numeric(32,10),
  ask_depth_1pct numeric(32,10),
  imbalance_1pct numeric(18,10),
  primary key (ts, asset_id, venue)
);

create table if not exists exchange_flows (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  exchange_id bigint references exchanges(id),
  flow_type text not null,
  amount_native numeric(32,10),
  amount_usd numeric(32,10),
  source text not null,
  primary key (ts, asset_id, exchange_id, flow_type, source)
);

create table if not exists stablecoin_metrics (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  chain_id bigint references chains(id),
  metric_name text not null,
  metric_value numeric(32,10),
  source text not null,
  primary key (ts, asset_id, chain_id, metric_name, source)
);

create table if not exists whale_transfers (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  from_entity text,
  to_entity text,
  amount_native numeric(32,10),
  amount_usd numeric(32,10),
  transfer_type text,
  source text not null,
  tx_ref text,
  primary key (ts, asset_id, source, tx_ref)
);

create table if not exists bridge_flows (
  ts timestamptz not null,
  asset_id bigint references assets(id),
  from_chain_id bigint references chains(id),
  to_chain_id bigint references chains(id),
  amount_usd numeric(32,10),
  bridge_name text,
  source text not null,
  primary key (ts, from_chain_id, to_chain_id, bridge_name, source, asset_id)
);

create table if not exists chain_metrics (
  ts timestamptz not null,
  chain_id bigint not null references chains(id),
  metric_name text not null,
  metric_value numeric(32,10) not null,
  source text not null,
  primary key (ts, chain_id, metric_name, source)
);

create table if not exists protocol_fundamentals (
  ts timestamptz not null,
  protocol_name text not null,
  chain_id bigint references chains(id),
  sector_id bigint references sectors(id),
  metric_name text not null,
  metric_value numeric(32,10),
  source text not null,
  primary key (ts, protocol_name, chain_id, sector_id, metric_name, source)
);

create table if not exists token_unlocks (
  unlock_ts timestamptz not null,
  asset_id bigint not null references assets(id),
  unlock_amount_native numeric(32,10),
  unlock_amount_usd numeric(32,10),
  unlock_pct_circulating numeric(18,10),
  source text not null,
  note text,
  primary key (unlock_ts, asset_id, source)
);

create table if not exists asset_scores (
  ts timestamptz not null,
  asset_id bigint not null references assets(id),
  timeframe text not null,
  squeeze_risk_score numeric(8,4),
  accumulation_score numeric(8,4),
  distribution_score numeric(8,4),
  momentum_score numeric(8,4),
  relative_strength_score numeric(8,4),
  crowding_score numeric(8,4),
  onchain_score numeric(8,4),
  composite_score numeric(8,4),
  reasons jsonb,
  primary key (ts, asset_id, timeframe)
);

create table if not exists sector_scores (
  ts timestamptz not null,
  sector_id bigint not null references sectors(id),
  timeframe text not null,
  price_momentum_score numeric(8,4),
  volume_acceleration_score numeric(8,4),
  tvl_growth_score numeric(8,4),
  fees_growth_score numeric(8,4),
  perp_activity_score numeric(8,4),
  relative_strength_vs_btc numeric(8,4),
  composite_score numeric(8,4),
  reasons jsonb,
  primary key (ts, sector_id, timeframe)
);

create table if not exists chain_scores (
  ts timestamptz not null,
  chain_id bigint not null references chains(id),
  timeframe text not null,
  tvl_score numeric(8,4),
  flow_score numeric(8,4),
  volume_score numeric(8,4),
  fees_score numeric(8,4),
  stablecoin_score numeric(8,4),
  composite_score numeric(8,4),
  reasons jsonb,
  primary key (ts, chain_id, timeframe)
);

create table if not exists market_regimes (
  ts timestamptz not null primary key,
  regime text not null,
  btc_trend_score numeric(8,4),
  alt_strength_score numeric(8,4),
  leverage_heat_score numeric(8,4),
  stablecoin_liquidity_score numeric(8,4),
  onchain_participation_score numeric(8,4),
  confidence numeric(8,4),
  reasons jsonb
);

create table if not exists alert_rules (
  id bigserial primary key,
  user_id uuid not null references users(id),
  rule_name text not null,
  scope_type text not null,
  scope_ref text not null,
  condition_json jsonb not null,
  channel text not null,
  is_enabled boolean default true,
  created_at timestamptz default now()
);

create table if not exists alert_events (
  id bigserial primary key,
  alert_rule_id bigint references alert_rules(id),
  fired_at timestamptz not null,
  severity text not null,
  title text not null,
  body text not null,
  payload jsonb
);

