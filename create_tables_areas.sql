-- ============================
-- TABELAS CONSULTORIA
-- ============================

-- 1. Portfolios Consultoria
CREATE TABLE IF NOT EXISTS gorila_consultoria_portfolios (
  id UUID PRIMARY KEY,
  name TEXT,
  owner JSONB,
  state TEXT,
  id_registro_crm TEXT,
  created_date TIMESTAMPTZ,
  updated_date TIMESTAMPTZ,
  extracted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_consultoria_portfolios_state ON gorila_consultoria_portfolios(state);

-- 2. Positions Consultoria
CREATE TABLE IF NOT EXISTS gorila_consultoria_positions (
  id BIGSERIAL PRIMARY KEY,
  portfolio_id UUID NOT NULL,
  reference_date DATE NOT NULL,
  broker JSONB NOT NULL,
  security JSONB NOT NULL,
  quantity NUMERIC,
  state TEXT,
  average_price NUMERIC,
  dividend_yield NUMERIC,
  invested_amount NUMERIC,
  irr NUMERIC,
  market_value NUMERIC,
  pnl NUMERIC,
  price_close NUMERIC,
  twr NUMERIC,
  currency TEXT,
  extracted_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(portfolio_id, reference_date, (broker->>'id'), (security->>'id'))
);

CREATE INDEX IF NOT EXISTS idx_consultoria_positions_portfolio ON gorila_consultoria_positions(portfolio_id);
CREATE INDEX IF NOT EXISTS idx_consultoria_positions_date ON gorila_consultoria_positions(reference_date);
CREATE INDEX IF NOT EXISTS idx_consultoria_positions_portfolio_date ON gorila_consultoria_positions(portfolio_id, reference_date);
CREATE INDEX IF NOT EXISTS idx_consultoria_positions_broker_id ON gorila_consultoria_positions((broker->>'id'));
CREATE INDEX IF NOT EXISTS idx_consultoria_positions_security_id ON gorila_consultoria_positions((security->>'id'));

-- 3. Portfolio Metrics Consultoria
CREATE TABLE IF NOT EXISTS gorila_consultoria_portfolio_metrics (
  id BIGSERIAL PRIMARY KEY,
  portfolio_id UUID NOT NULL,
  reference_date DATE NOT NULL,
  nav NUMERIC,
  invested_amount NUMERIC,
  pnl NUMERIC,
  twr NUMERIC,
  currency TEXT,
  extracted_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(portfolio_id, reference_date)
);

CREATE INDEX IF NOT EXISTS idx_consultoria_metrics_portfolio ON gorila_consultoria_portfolio_metrics(portfolio_id);
CREATE INDEX IF NOT EXISTS idx_consultoria_metrics_date ON gorila_consultoria_portfolio_metrics(reference_date);
CREATE INDEX IF NOT EXISTS idx_consultoria_metrics_portfolio_date ON gorila_consultoria_portfolio_metrics(portfolio_id, reference_date);

-- 4. Transactions Consultoria
CREATE TABLE IF NOT EXISTS gorila_consultoria_transactions (
  id UUID PRIMARY KEY,
  portfolio_id UUID NOT NULL,
  type TEXT,
  status TEXT,
  quantity NUMERIC,
  transact_date DATE NOT NULL,
  security JSONB NOT NULL,
  broker JSONB NOT NULL,
  price NUMERIC,
  side TEXT,
  fees JSONB,
  exchange_rate NUMERIC,
  source_broker JSONB,
  target_broker JSONB,
  created_date TIMESTAMPTZ,
  updated_date TIMESTAMPTZ,
  extracted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_consultoria_transactions_portfolio ON gorila_consultoria_transactions(portfolio_id);
CREATE INDEX IF NOT EXISTS idx_consultoria_transactions_date ON gorila_consultoria_transactions(transact_date);
CREATE INDEX IF NOT EXISTS idx_consultoria_transactions_type ON gorila_consultoria_transactions(type);
CREATE INDEX IF NOT EXISTS idx_consultoria_transactions_status ON gorila_consultoria_transactions(status);

-- 5. Security Events Consultoria
CREATE TABLE IF NOT EXISTS gorila_consultoria_security_events (
  id BIGSERIAL PRIMARY KEY,
  portfolio_id UUID NOT NULL,
  event_date DATE NOT NULL,
  payment_date DATE,
  event_type TEXT NOT NULL,
  source_quantity NUMERIC,
  currency TEXT,
  security JSONB NOT NULL,
  broker JSONB NOT NULL,
  unit_value NUMERIC,
  received_value NUMERIC,
  received_security JSONB,
  received_quantity NUMERIC,
  event_factor NUMERIC,
  extracted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_consultoria_events_portfolio ON gorila_consultoria_security_events(portfolio_id);
CREATE INDEX IF NOT EXISTS idx_consultoria_events_event_date ON gorila_consultoria_security_events(event_date);
CREATE INDEX IF NOT EXISTS idx_consultoria_events_payment_date ON gorila_consultoria_security_events(payment_date);
CREATE INDEX IF NOT EXISTS idx_consultoria_events_type ON gorila_consultoria_security_events(event_type);

-- ============================
-- TABELAS WEALTH
-- ============================

-- 1. Portfolios Wealth
CREATE TABLE IF NOT EXISTS gorila_wealth_portfolios (
  id UUID PRIMARY KEY,
  name TEXT,
  owner JSONB,
  state TEXT,
  id_registro_crm TEXT,
  created_date TIMESTAMPTZ,
  updated_date TIMESTAMPTZ,
  extracted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_wealth_portfolios_state ON gorila_wealth_portfolios(state);

-- 2. Positions Wealth
CREATE TABLE IF NOT EXISTS gorila_wealth_positions (
  id BIGSERIAL PRIMARY KEY,
  portfolio_id UUID NOT NULL,
  reference_date DATE NOT NULL,
  broker JSONB NOT NULL,
  security JSONB NOT NULL,
  quantity NUMERIC,
  state TEXT,
  average_price NUMERIC,
  dividend_yield NUMERIC,
  invested_amount NUMERIC,
  irr NUMERIC,
  market_value NUMERIC,
  pnl NUMERIC,
  price_close NUMERIC,
  twr NUMERIC,
  currency TEXT,
  extracted_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(portfolio_id, reference_date, (broker->>'id'), (security->>'id'))
);

CREATE INDEX IF NOT EXISTS idx_wealth_positions_portfolio ON gorila_wealth_positions(portfolio_id);
CREATE INDEX IF NOT EXISTS idx_wealth_positions_date ON gorila_wealth_positions(reference_date);
CREATE INDEX IF NOT EXISTS idx_wealth_positions_portfolio_date ON gorila_wealth_positions(portfolio_id, reference_date);
CREATE INDEX IF NOT EXISTS idx_wealth_positions_broker_id ON gorila_wealth_positions((broker->>'id'));
CREATE INDEX IF NOT EXISTS idx_wealth_positions_security_id ON gorila_wealth_positions((security->>'id'));

-- 3. Portfolio Metrics Wealth
CREATE TABLE IF NOT EXISTS gorila_wealth_portfolio_metrics (
  id BIGSERIAL PRIMARY KEY,
  portfolio_id UUID NOT NULL,
  reference_date DATE NOT NULL,
  nav NUMERIC,
  invested_amount NUMERIC,
  pnl NUMERIC,
  twr NUMERIC,
  currency TEXT,
  extracted_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(portfolio_id, reference_date)
);

CREATE INDEX IF NOT EXISTS idx_wealth_metrics_portfolio ON gorila_wealth_portfolio_metrics(portfolio_id);
CREATE INDEX IF NOT EXISTS idx_wealth_metrics_date ON gorila_wealth_portfolio_metrics(reference_date);
CREATE INDEX IF NOT EXISTS idx_wealth_metrics_portfolio_date ON gorila_wealth_portfolio_metrics(portfolio_id, reference_date);

-- 4. Transactions Wealth
CREATE TABLE IF NOT EXISTS gorila_wealth_transactions (
  id UUID PRIMARY KEY,
  portfolio_id UUID NOT NULL,
  type TEXT,
  status TEXT,
  quantity NUMERIC,
  transact_date DATE NOT NULL,
  security JSONB NOT NULL,
  broker JSONB NOT NULL,
  price NUMERIC,
  side TEXT,
  fees JSONB,
  exchange_rate NUMERIC,
  source_broker JSONB,
  target_broker JSONB,
  created_date TIMESTAMPTZ,
  updated_date TIMESTAMPTZ,
  extracted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_wealth_transactions_portfolio ON gorila_wealth_transactions(portfolio_id);
CREATE INDEX IF NOT EXISTS idx_wealth_transactions_date ON gorila_wealth_transactions(transact_date);
CREATE INDEX IF NOT EXISTS idx_wealth_transactions_type ON gorila_wealth_transactions(type);
CREATE INDEX IF NOT EXISTS idx_wealth_transactions_status ON gorila_wealth_transactions(status);

-- 5. Security Events Wealth
CREATE TABLE IF NOT EXISTS gorila_wealth_security_events (
  id BIGSERIAL PRIMARY KEY,
  portfolio_id UUID NOT NULL,
  event_date DATE NOT NULL,
  payment_date DATE,
  event_type TEXT NOT NULL,
  source_quantity NUMERIC,
  currency TEXT,
  security JSONB NOT NULL,
  broker JSONB NOT NULL,
  unit_value NUMERIC,
  received_value NUMERIC,
  received_security JSONB,
  received_quantity NUMERIC,
  event_factor NUMERIC,
  extracted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_wealth_events_portfolio ON gorila_wealth_security_events(portfolio_id);
CREATE INDEX IF NOT EXISTS idx_wealth_events_event_date ON gorila_wealth_security_events(event_date);
CREATE INDEX IF NOT EXISTS idx_wealth_events_payment_date ON gorila_wealth_security_events(payment_date);
CREATE INDEX IF NOT EXISTS idx_wealth_events_type ON gorila_wealth_security_events(event_type);
