insert into assets (symbol, base_symbol, name, asset_type, category_primary, sector, chain, coingecko_id)
values
  ('BTC', 'BTC', 'Bitcoin', 'coin', 'store-of-value', 'Store of Value', 'Bitcoin', 'bitcoin'),
  ('ETH', 'ETH', 'Ethereum', 'coin', 'l1', 'L1', 'Ethereum', 'ethereum'),
  ('SOL', 'SOL', 'Solana', 'coin', 'l1', 'L1', 'Solana', 'solana'),
  ('AAVE', 'AAVE', 'Aave', 'token', 'defi', 'DeFi', 'Ethereum', 'aave'),
  ('ONDO', 'ONDO', 'Ondo Finance', 'token', 'rwa', 'RWA', 'Ethereum', 'ondo-finance'),
  ('FET', 'FET', 'Fetch.ai', 'token', 'ai', 'AI', 'Ethereum', 'fetch-ai'),
  ('PEPE', 'PEPE', 'Pepe', 'token', 'memecoin', 'Meme', 'Ethereum', 'pepe')
on conflict do nothing;

insert into exchanges (name, exchange_type, region)
values
  ('Binance', 'derivatives', 'global'),
  ('CoinGlass', 'derivatives', 'global'),
  ('CoinGecko', 'cex', 'global')
on conflict do nothing;

insert into chains (name, chain_slug, layer_type)
values
  ('Bitcoin', 'bitcoin', 'L1'),
  ('Ethereum', 'ethereum', 'L1'),
  ('Solana', 'solana', 'L1'),
  ('Base', 'base', 'L2'),
  ('Arbitrum', 'arbitrum', 'L2'),
  ('BNB Chain', 'bnb-chain', 'L1')
on conflict do nothing;

insert into sectors (name, description)
values
  ('AI', 'AI infrastructure and agent-related assets'),
  ('L1', 'Layer 1 smart contract networks'),
  ('DeFi', 'Decentralized finance infrastructure'),
  ('Meme', 'High-beta community-driven assets'),
  ('RWA', 'Real-world asset tokenization'),
  ('Store of Value', 'Macro reserve assets')
on conflict do nothing;

insert into users (id, email)
values ('00000000-0000-0000-0000-000000000001', 'demo@nexa.local')
on conflict do nothing;

insert into watchlists (id, user_id, name)
values (1, '00000000-0000-0000-0000-000000000001', 'Core Momentum')
on conflict do nothing;

insert into watchlist_items (watchlist_id, asset_id)
select 1, id from assets where symbol in ('BTC', 'ETH', 'SOL', 'ONDO')
on conflict do nothing;

insert into market_regimes (
  ts,
  regime,
  btc_trend_score,
  alt_strength_score,
  leverage_heat_score,
  stablecoin_liquidity_score,
  onchain_participation_score,
  confidence,
  reasons
)
values (
  now(),
  'risk_on',
  72.3000,
  69.4000,
  61.2000,
  74.1000,
  68.9000,
  71.5000,
  '["BTC above trend, alt breadth improving, stablecoin liquidity constructive"]'::jsonb
)
on conflict do nothing;

