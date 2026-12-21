-- Bluestock, Day 2. Run once in a fresh SQLite database.
-- SQLite uses ISO text for dates. Enable foreign keys on every writing connection.
PRAGMA foreign_keys = ON;

CREATE TABLE dim_date (
    date TEXT PRIMARY KEY NOT NULL CHECK (date(date) IS NOT NULL AND date(date) = date),
    year INTEGER NOT NULL,
    month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    quarter INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    is_weekday INTEGER NOT NULL CHECK (is_weekday IN (0, 1))
);

-- A house can run multiple schemes. Its reported assets belong to the house.
CREATE TABLE dim_fund_house (
    fund_house TEXT PRIMARY KEY NOT NULL
);

CREATE TABLE dim_fund (
    amfi_code TEXT PRIMARY KEY NOT NULL CHECK (length(amfi_code) = 6 AND amfi_code NOT GLOB '*[^0-9]*'),
    fund_house TEXT NOT NULL REFERENCES dim_fund_house(fund_house),
    scheme_name TEXT NOT NULL,
    category TEXT NOT NULL,
    sub_category TEXT NOT NULL,
    plan TEXT NOT NULL CHECK (plan IN ('Direct', 'Regular')),
    launch_date TEXT NOT NULL CHECK (date(launch_date) IS NOT NULL AND date(launch_date) = launch_date),
    benchmark TEXT NOT NULL,
    expense_ratio_pct REAL NOT NULL,
    exit_load_pct REAL NOT NULL CHECK (exit_load_pct >= 0),
    min_sip_amount INTEGER NOT NULL CHECK (min_sip_amount >= 0),
    min_lumpsum_amount INTEGER NOT NULL CHECK (min_lumpsum_amount >= 0),
    fund_manager TEXT NOT NULL,
    risk_category TEXT NOT NULL,
    sebi_category_code TEXT NOT NULL
);

CREATE TABLE fact_nav (
    amfi_code TEXT NOT NULL REFERENCES dim_fund(amfi_code),
    nav_date TEXT NOT NULL REFERENCES dim_date(date),
    nav REAL NOT NULL CHECK (typeof(nav) IN ('real','integer') AND nav > 0),
    daily_return REAL,
    is_filled INTEGER NOT NULL CHECK (is_filled IN (0, 1)),
    PRIMARY KEY (amfi_code, nav_date)
);

CREATE TABLE fact_transactions (
    tx_id INTEGER PRIMARY KEY,
    investor_id TEXT NOT NULL,
    transaction_date TEXT NOT NULL REFERENCES dim_date(date),
    amfi_code TEXT NOT NULL REFERENCES dim_fund(amfi_code),
    transaction_type TEXT NOT NULL CHECK (transaction_type IN ('SIP','Lumpsum','Redemption')),
    amount_inr INTEGER NOT NULL CHECK (typeof(amount_inr) = 'integer' AND amount_inr > 0),
    state TEXT NOT NULL,
    city TEXT NOT NULL,
    city_tier TEXT NOT NULL,
    age_group TEXT NOT NULL,
    gender TEXT NOT NULL,
    annual_income_lakh REAL NOT NULL CHECK (annual_income_lakh >= 0),
    payment_mode TEXT NOT NULL,
    kyc_status TEXT NOT NULL CHECK (kyc_status IN ('Verified','Pending')),
    net_inr INTEGER NOT NULL CHECK (net_inr = CASE WHEN transaction_type = 'Redemption'
                                                    THEN -amount_inr ELSE amount_inr END)
);

-- The exercise supplies one undated snapshot per scheme plan.
CREATE TABLE fact_performance (
    amfi_code TEXT PRIMARY KEY NOT NULL REFERENCES dim_fund(amfi_code),
    scheme_name TEXT NOT NULL,
    fund_house TEXT NOT NULL REFERENCES dim_fund_house(fund_house),
    category TEXT NOT NULL,
    plan TEXT NOT NULL CHECK (plan IN ('Direct','Regular')),
    return_1yr_pct REAL NOT NULL CHECK (typeof(return_1yr_pct) = 'real'),
    return_3yr_pct REAL NOT NULL CHECK (typeof(return_3yr_pct) = 'real'),
    return_5yr_pct REAL NOT NULL CHECK (typeof(return_5yr_pct) = 'real'),
    benchmark_3yr_pct REAL NOT NULL CHECK (typeof(benchmark_3yr_pct) = 'real'),
    alpha REAL NOT NULL,
    beta REAL NOT NULL,
    sharpe_ratio REAL NOT NULL,
    sortino_ratio REAL NOT NULL,
    std_dev_ann_pct REAL NOT NULL CHECK (std_dev_ann_pct >= 0),
    max_drawdown_pct REAL NOT NULL,
    aum_crore INTEGER NOT NULL CHECK (aum_crore >= 0),
    expense_ratio_pct REAL NOT NULL,
    morningstar_rating INTEGER NOT NULL CHECK (morningstar_rating BETWEEN 1 AND 5),
    risk_grade TEXT NOT NULL,
    negative_sharpe INTEGER NOT NULL CHECK (negative_sharpe = (sharpe_ratio < 0)),
    expense_flag INTEGER NOT NULL CHECK (expense_flag = (expense_ratio_pct NOT BETWEEN 0.1 AND 2.5)),
    return_flag INTEGER NOT NULL CHECK (return_flag IN (0, 1)),
    review_reason TEXT NOT NULL
);

CREATE TABLE fact_aum (
    date TEXT NOT NULL REFERENCES dim_date(date),
    fund_house TEXT NOT NULL REFERENCES dim_fund_house(fund_house),
    aum_lakh_crore REAL NOT NULL CHECK (aum_lakh_crore >= 0),
    aum_crore INTEGER NOT NULL CHECK (aum_crore >= 0),
    num_schemes INTEGER NOT NULL CHECK (num_schemes > 0),
    PRIMARY KEY (fund_house, date),
    CHECK (abs(aum_lakh_crore * 100000 - aum_crore) < 0.5)
);

CREATE TABLE fact_sip_industry (
    month TEXT PRIMARY KEY NOT NULL,
    sip_inflow_crore INTEGER NOT NULL CHECK (sip_inflow_crore >= 0),
    active_sip_accounts_crore REAL NOT NULL CHECK (active_sip_accounts_crore >= 0),
    new_sip_accounts_lakh REAL NOT NULL CHECK (new_sip_accounts_lakh >= 0),
    sip_aum_lakh_crore REAL NOT NULL CHECK (sip_aum_lakh_crore >= 0),
    yoy_growth_pct REAL,
    month_start TEXT NOT NULL REFERENCES dim_date(date) CHECK (month_start = month || '-01')
);

CREATE TABLE fact_category (
    month TEXT NOT NULL,
    category TEXT NOT NULL,
    net_inflow_crore REAL NOT NULL,
    month_start TEXT NOT NULL REFERENCES dim_date(date) CHECK (month_start = month || '-01'),
    PRIMARY KEY (month, category)
);

CREATE TABLE fact_folio (
    month TEXT PRIMARY KEY NOT NULL,
    total_folios_crore REAL NOT NULL CHECK (total_folios_crore >= 0),
    equity_folios_crore REAL NOT NULL CHECK (equity_folios_crore >= 0),
    debt_folios_crore REAL NOT NULL CHECK (debt_folios_crore >= 0),
    hybrid_folios_crore REAL NOT NULL CHECK (hybrid_folios_crore >= 0),
    others_folios_crore REAL NOT NULL CHECK (others_folios_crore >= 0),
    month_start TEXT NOT NULL REFERENCES dim_date(date) CHECK (month_start = month || '-01')
);

CREATE TABLE fact_portfolio (
    amfi_code TEXT NOT NULL REFERENCES dim_fund(amfi_code),
    stock_symbol TEXT NOT NULL,
    stock_name TEXT NOT NULL,
    sector TEXT NOT NULL,
    weight_pct REAL NOT NULL CHECK (weight_pct BETWEEN 0 AND 100),
    market_value_cr REAL NOT NULL CHECK (market_value_cr >= 0),
    current_price_inr REAL NOT NULL CHECK (current_price_inr > 0),
    portfolio_date TEXT NOT NULL REFERENCES dim_date(date),
    PRIMARY KEY (amfi_code, portfolio_date, stock_symbol)
);

CREATE TABLE fact_benchmark (
    date TEXT NOT NULL REFERENCES dim_date(date),
    index_name TEXT NOT NULL,
    close_value REAL NOT NULL CHECK (close_value > 0),
    PRIMARY KEY (index_name, date)
);

CREATE INDEX ix_nav_date ON fact_nav(nav_date);
CREATE INDEX ix_tx_fund_date ON fact_transactions(amfi_code, transaction_date);
CREATE INDEX ix_tx_state ON fact_transactions(state);
CREATE INDEX ix_tx_investor_date ON fact_transactions(investor_id, transaction_date);
CREATE INDEX ix_aum_date ON fact_aum(date);
CREATE INDEX ix_portfolio_date ON fact_portfolio(portfolio_date);
CREATE INDEX ix_benchmark_date ON fact_benchmark(date);

-- Repeat the last observed NAV within the same plan, through its last supplied date.
-- An as-of lookup cannot borrow a future price or a price from another plan.
CREATE VIEW v_nav_calendar AS
WITH spans AS (
    SELECT amfi_code, MIN(nav_date) AS first_day, MAX(nav_date) AS last_day
    FROM fact_nav GROUP BY amfi_code
)
SELECT s.amfi_code, d.date AS nav_date, n.nav, n.nav_date AS source_date,
       CASE WHEN n.nav_date = d.date THEN 0 ELSE 1 END AS is_filled
FROM spans AS s
JOIN dim_date AS d ON d.date BETWEEN s.first_day AND s.last_day
JOIN fact_nav AS n
  ON n.amfi_code = s.amfi_code
 AND n.nav_date = (
    SELECT MAX(p.nav_date) FROM fact_nav AS p
    WHERE p.amfi_code = s.amfi_code AND p.nav_date <= d.date AND p.is_filled = 0
 );
