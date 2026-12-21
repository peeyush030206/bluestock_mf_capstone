-- Q01. Which five scheme plans have the highest assets under management?
-- The performance file contains plan AUM. The house snapshots are aggregated separately.
SELECT p.amfi_code, f.scheme_name, p.aum_crore
FROM fact_performance AS p
JOIN dim_fund AS f ON f.amfi_code = p.amfi_code
ORDER BY p.aum_crore DESC, p.amfi_code
LIMIT 5;

-- Q02. What was each plan's average NAV per month?
-- Use observed prices only. Repeating Friday's NAV for weekends would change the weights.
SELECT n.amfi_code, substr(n.nav_date, 1, 7) AS month,
       COUNT(*) AS observations, ROUND(AVG(n.nav), 4) AS mean_nav_inr
FROM fact_nav AS n
WHERE n.is_filled = 0
GROUP BY n.amfi_code, substr(n.nav_date, 1, 7)
ORDER BY n.amfi_code, month;

-- Q03. How did monthly SIP inflows change from the same month a year earlier?
-- An exact calendar match also works for a series with gaps. Missing bases stay NULL.
SELECT s.month, s.sip_inflow_crore, p.sip_inflow_crore AS prior_year_crore,
       ROUND(100.0 * (s.sip_inflow_crore - p.sip_inflow_crore)
             / NULLIF(p.sip_inflow_crore, 0), 2) AS yoy_growth_pct
FROM fact_sip_industry AS s
LEFT JOIN fact_sip_industry AS p ON p.month_start = date(s.month_start, '-1 year')
ORDER BY s.month;

-- Q04. How many transactions and how much money did each state record?
SELECT state, COUNT(*) AS transactions, COUNT(DISTINCT investor_id) AS investors,
       SUM(amount_inr) AS gross_inr, SUM(net_inr) AS net_inr
FROM fact_transactions
GROUP BY state
ORDER BY transactions DESC, state;

-- Q05. Which funds have an expense ratio below 1 percent?
SELECT amfi_code, scheme_name, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1.0
ORDER BY expense_ratio_pct, amfi_code;

-- Q06. Which three categories received the highest net inflows in FY 2024-25?
SELECT category, ROUND(SUM(net_inflow_crore), 2) AS net_inflow_crore
FROM fact_category
WHERE month BETWEEN '2024-04' AND '2025-03'
GROUP BY category
ORDER BY net_inflow_crore DESC, category
LIMIT 3;

-- Q07. What is the average SIP instalment by age group and city tier?
SELECT age_group, city_tier, COUNT(*) AS instalments, ROUND(AVG(amount_inr), 2) AS avg_sip_inr
FROM fact_transactions
WHERE transaction_type = 'SIP'
GROUP BY age_group, city_tier
ORDER BY age_group, city_tier;

-- Q08. Which plan led each subcategory by three-year return?
-- Return all joint leaders. Use the supplied performance snapshot for both percentages.
WITH ranked AS (
    SELECT f.sub_category, f.amfi_code, f.scheme_name, p.return_3yr_pct,
           ROUND(p.return_3yr_pct - p.benchmark_3yr_pct, 2) AS excess_pp,
           RANK() OVER (PARTITION BY f.sub_category ORDER BY p.return_3yr_pct DESC) AS position
    FROM fact_performance AS p
    JOIN dim_fund AS f ON f.amfi_code = p.amfi_code
)
SELECT sub_category, amfi_code, scheme_name, return_3yr_pct, excess_pp
FROM ranked
WHERE position = 1
ORDER BY sub_category, amfi_code;

-- Q09. How much did each fund house manage at the latest common snapshot?
-- Select the latest date represented by every assigned house.
WITH complete_dates AS (
    SELECT date FROM fact_aum GROUP BY date
    HAVING COUNT(DISTINCT fund_house) = (SELECT COUNT(*) FROM dim_fund_house)
)
SELECT date, fund_house, aum_crore, num_schemes
FROM fact_aum
WHERE date = (SELECT MAX(date) FROM complete_dates)
ORDER BY aum_crore DESC, fund_house;

-- Q10. What were purchases, redemptions and net investment by broad category?
SELECT f.category,
       SUM(CASE WHEN t.transaction_type <> 'Redemption' THEN t.amount_inr ELSE 0 END) AS purchases_inr,
       SUM(CASE WHEN t.transaction_type = 'Redemption' THEN t.amount_inr ELSE 0 END) AS redemptions_inr,
       SUM(t.net_inr) AS net_inr
FROM fact_transactions AS t
JOIN dim_fund AS f ON f.amfi_code = t.amfi_code
GROUP BY f.category
ORDER BY f.category;
