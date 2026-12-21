# Mutual fund analytics | Data dictionary

**Day 2 · Bluestock Fintech · Capstone Project I**

The ten inputs come from the assigned Datasets.zip. Names omit download prefixes. Each source column below refers to the input file named just above its table. Public API histories stay separate from the exercise identifiers.

## How to read the data

- Dates use YYYY-MM-DD. Reporting months use YYYY-MM. SQLite stores both as TEXT. The NAV CSV column `date` loads into `fact_nav.nav_date`.
- Money is in Indian rupees. One lakh is 100,000 and one crore is 10,000,000. One lakh crore equals 100,000 crore.
- Values ending in `_pct` are percentages, so 1.25 means 1.25%. A `daily_return` of 0.0125 also means 1.25%.
- PK denotes a primary key. PK1 to PK3 are ordered parts of a composite key. FK points to a referenced column. Every stored field is required unless marked nullable.

## File and row reconciliation

| Source CSV | Clean CSV in data/processed/ | SQLite table | Source | Clean | Loaded |
|---|---|---|---:|---:|---:|
| 01_fund_master.csv | clean_fund_master.csv | [dim_fund](#dim_fund) | 40 | 40 | 40 |
| 02_nav_history.csv | clean_nav.csv | [fact_nav](#fact_nav) | 46,000 | 46,000 | 46,000 |
| 03_aum_by_fund_house.csv | clean_aum.csv | [fact_aum](#fact_aum) | 90 | 90 | 90 |
| 04_monthly_sip_inflows.csv | clean_sip.csv | [fact_sip_industry](#fact_sip_industry) | 48 | 48 | 48 |
| 05_category_inflows.csv | clean_category.csv | [fact_category](#fact_category) | 144 | 144 | 144 |
| 06_industry_folio_count.csv | clean_folios.csv | [fact_folio](#fact_folio) | 21 | 21 | 21 |
| 07_scheme_performance.csv | clean_performance.csv | [fact_performance](#fact_performance) | 40 | 40 | 40 |
| 08_investor_transactions.csv | clean_transactions.csv | [fact_transactions](#fact_transactions) | 32,778 | 32,778 | 32,778 |
| 09_portfolio_holdings.csv | clean_holdings.csv | [fact_portfolio](#fact_portfolio) | 322 | 322 | 322 |
| 10_benchmark_indices.csv | clean_benchmarks.csv | [fact_benchmark](#fact_benchmark) | 8,050 | 8,050 | 8,050 |
| **Total** | | | **87,533** | **87,533** | **87,533** |

## How the tables connect

Join scheme facts to `dim_fund` by `amfi_code`. Use `dim_date` for time comparisons and `month_start` for monthly figures. House assets link to `dim_fund_house` by name. Summing those assets after joining a house to all its plans would count the same amount repeatedly. Query 01 ranks plans from performance and query 09 compares houses from AUM snapshots.

The course file supplies no as-of date for performance. This table remains undated. The calendar covers dates in the facts. Earlier launch dates describe individual funds. The 87,533 input rows exclude the two generated dimensions and the calendar view.

## Cleaning decisions

1. Sort NAVs by plan and date, collapse exact duplicates and reject conflicting observations. Reindex each plan onto daily dates and fill gaps from the latest earlier price. Keep the 46,000 input records in the CSV. The view adds 18,320 calendar gaps. A later price can never fill the first day.
2. Standardise transaction types and KYC labels. Retain Pending records and reject unknown labels or amounts at or below zero. Use `net_inr` for the flow direction.
3. Parse plan and benchmark returns as finite numbers. For each of the four fields separately, flag readings below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR across the snapshot. IQR is the 75th percentile minus the 25th percentile. Also flag values below −100%. Different fund categories can trigger this screen. Retain all flagged rows for review.
4. Leave the first return within each plan and missing year-on-year comparisons for 2022 blank. A zero would indicate no change.

## dim_fund

One row per scheme plan. The saved result contains 40 rows.

`01_fund_master.csv` → `clean_fund_master.csv` → `dim_fund`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `amfi_code` | TEXT | PK | Six-digit scheme plan identifier within the assigned data. Read it as text to preserve leading zeros. | amfi_code |
| `fund_house` | TEXT | FK → dim_fund_house.fund_house | Name of the asset management company that runs the scheme or reports assets. | fund_house |
| `scheme_name` | TEXT | Required | Full scheme name including its distribution plan and investment option. | scheme_name |
| `category` | TEXT | Required | Broad investment class, such as Equity or Debt. | category |
| `sub_category` | TEXT | Required | More specific investment style or segment, such as Large Cap or Gilt. | sub_category |
| `plan` | TEXT | Required | Distribution route of the plan, either Direct or Regular. | plan |
| `launch_date` | TEXT | Required | Date the plan began. This historical attribute can predate the analytics calendar. | launch_date |
| `benchmark` | TEXT | Required | Reference index label in the master. Verify the mapping before joining it to the benchmark history. | benchmark |
| `expense_ratio_pct` | REAL | Required | Annual plan costs as a percentage of assets. The review band is 0.10% to 2.50%, inclusive. | expense_ratio_pct |
| `exit_load_pct` | REAL | Required | Percentage charge on a qualifying redemption. Zero indicates no charge in this dataset. | exit_load_pct |
| `min_sip_amount` | INTEGER | Required | Minimum systematic investment plan (SIP) instalment in rupees. | min_sip_amount |
| `min_lumpsum_amount` | INTEGER | Required | Minimum one-time purchase in rupees. | min_lumpsum_amount |
| `fund_manager` | TEXT | Required | Primary manager named in the course file. | fund_manager |
| `risk_category` | TEXT | Required | Risk classification in the fund master. | risk_category |
| `sebi_category_code` | TEXT | Required | Category identifier used in the exercise, for example EC01 for Large Cap. | sebi_category_code |

## fact_nav

One row per scheme plan and input date. The saved result contains 46,000 rows.

`02_nav_history.csv` → `clean_nav.csv` → `fact_nav`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `amfi_code` | TEXT | PK1, FK → dim_fund.amfi_code | Six-digit scheme plan identifier within the assigned data. Read it as text to preserve leading zeros. | amfi_code |
| `nav_date` | TEXT | PK2, FK → dim_date.date | Date associated with the end-of-day net asset value. | date |
| `nav` | REAL | Required | Net asset value per unit, in rupees. Must be positive. | nav |
| `daily_return` | REAL | Nullable | Fractional change since the previous input date for that plan. Current NAV divided by prior NAV minus one. Null on each plan’s first date. | Current and previous NAV by plan |
| `is_filled` | INTEGER | Required | 1 if a price was carried forward from the same plan and 0 for an observed price. | Original NAV availability |

## fact_aum

One row per fund house and snapshot date. The saved result contains 90 rows.

`03_aum_by_fund_house.csv` → `clean_aum.csv` → `fact_aum`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `date` | TEXT | PK2, FK → dim_date.date | Reporting date of the fund house snapshot. | date |
| `fund_house` | TEXT | PK1, FK → dim_fund_house.fund_house | Name of the asset management company that runs the scheme or reports assets. | fund_house |
| `aum_lakh_crore` | REAL | Required | Total assets managed by the house, measured in lakh crore rupees. | aum_lakh_crore |
| `aum_crore` | INTEGER | Required | Assets under management (AUM) of this house in crore rupees on the reporting date. | aum_crore |
| `num_schemes` | INTEGER | Required | Number of schemes managed by the house, including schemes outside the 40-plan sample. | num_schemes |

## fact_sip_industry

One row per industry reporting month. The saved result contains 48 rows.

`04_monthly_sip_inflows.csv` → `clean_sip.csv` → `fact_sip_industry`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `month` | TEXT | PK | Reporting month in YYYY-MM format. | month |
| `sip_inflow_crore` | INTEGER | Required | Total industry SIP contributions in the month, in crore rupees. | sip_inflow_crore |
| `active_sip_accounts_crore` | REAL | Required | Actively contributing SIP accounts, in crore accounts. | active_sip_accounts_crore |
| `new_sip_accounts_lakh` | REAL | Required | New SIP registrations in the month, in lakh accounts. | new_sip_accounts_lakh |
| `sip_aum_lakh_crore` | REAL | Required | Total assets attributed to SIPs, in lakh crore rupees. | sip_aum_lakh_crore |
| `yoy_growth_pct` | REAL | Nullable | Supplied percentage change from the same month one year earlier. Null for 2022 because the file has no 2021 observations. | yoy_growth_pct |
| `month_start` | TEXT | FK → dim_date.date | First day of the reporting month. Connects monthly figures to the date dimension. | month plus day 01 |

## fact_category

One row per reported category and month. The saved result contains 144 rows.

`05_category_inflows.csv` → `clean_category.csv` → `fact_category`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `month` | TEXT | PK1 | Reporting month in YYYY-MM format. | month |
| `category` | TEXT | PK2 | Industry category receiving the monthly flow. Its labels can differ from master classifications. | category |
| `net_inflow_crore` | REAL | Required | Monthly subscriptions less withdrawals in crore rupees. Negative values represent net outflows. | net_inflow_crore |
| `month_start` | TEXT | FK → dim_date.date | First day of the reporting month. Connects monthly figures to the date dimension. | month plus day 01 |

## fact_folio

One row per available folio reporting month. The saved result contains 21 rows.

`06_industry_folio_count.csv` → `clean_folios.csv` → `fact_folio`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `month` | TEXT | PK | Reporting month in YYYY-MM format. | month |
| `total_folios_crore` | REAL | Required | Total investor folios across asset classes, in crore accounts. One investor can hold multiple folios. | total_folios_crore |
| `equity_folios_crore` | REAL | Required | Equity folios at the reporting month, in crore accounts. | equity_folios_crore |
| `debt_folios_crore` | REAL | Required | Debt folios at the reporting month, in crore accounts. | debt_folios_crore |
| `hybrid_folios_crore` | REAL | Required | Hybrid fund folios at the reporting month, in crore accounts. | hybrid_folios_crore |
| `others_folios_crore` | REAL | Required | Remaining asset classes at the reporting month, in crore folios. | others_folios_crore |
| `month_start` | TEXT | FK → dim_date.date | First day of the reporting month. Connects monthly figures to the date dimension. | month plus day 01 |

## fact_performance

One row per scheme plan in an undated snapshot. The saved result contains 40 rows.

`07_scheme_performance.csv` → `clean_performance.csv` → `fact_performance`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `amfi_code` | TEXT | PK, FK → dim_fund.amfi_code | Six-digit scheme plan identifier within the assigned data. Read it as text to preserve leading zeros. | amfi_code |
| `scheme_name` | TEXT | Required | Full scheme name including its distribution plan and investment option. | scheme_name |
| `fund_house` | TEXT | FK → dim_fund_house.fund_house | Name of the asset management company that runs the scheme or reports assets. | fund_house |
| `category` | TEXT | Required | Detailed classification of the plan in this snapshot. It matches dim_fund.sub_category. | category |
| `plan` | TEXT | Required | Distribution route of the plan, either Direct or Regular. | plan |
| `return_1yr_pct` | REAL | Required | Supplied one-year plan return as a percentage. | return_1yr_pct |
| `return_3yr_pct` | REAL | Required | Supplied three-year plan return as a percentage. | return_3yr_pct |
| `return_5yr_pct` | REAL | Required | Supplied five-year plan return as a percentage. The shorter NAV history cannot independently reproduce five years. | return_5yr_pct |
| `benchmark_3yr_pct` | REAL | Required | Supplied three-year return of the reference benchmark, in percent. | benchmark_3yr_pct |
| `alpha` | REAL | Required | Reported excess performance measure. The file does not specify the regression model. | alpha |
| `beta` | REAL | Required | Reported sensitivity to changes in the benchmark, expressed as a unitless coefficient. | beta |
| `sharpe_ratio` | REAL | Required | Reported excess return per unit of total volatility. | sharpe_ratio |
| `sortino_ratio` | REAL | Required | Reported excess return per unit of downside variability. | sortino_ratio |
| `std_dev_ann_pct` | REAL | Required | Annualised standard deviation of returns in percent, a measure of volatility. | std_dev_ann_pct |
| `max_drawdown_pct` | REAL | Required | Reported largest peak-to-trough fall in percent. A loss has a negative sign. | max_drawdown_pct |
| `aum_crore` | INTEGER | Required | Assets of the scheme plan in the undated snapshot, in crore rupees. Used for the plan ranking. | aum_crore |
| `expense_ratio_pct` | REAL | Required | Annual plan costs as a percentage of assets. The review band is 0.10% to 2.50%, inclusive. | expense_ratio_pct |
| `morningstar_rating` | INTEGER | Required | Rating in the supplied snapshot on a scale of one to five. | morningstar_rating |
| `risk_grade` | TEXT | Required | Risk label recorded in the performance snapshot. | risk_grade |
| `negative_sharpe` | INTEGER | Required | Review flag equal to 1 when the reported Sharpe ratio falls below zero. | sharpe_ratio < 0 |
| `expense_flag` | INTEGER | Required | Review flag equal to 1 when annual costs are below 0.10% or above 2.50%. | expense_ratio_pct range |
| `return_flag` | INTEGER | Required | Review flag equal to 1 when any of the four return fields falls outside its screening limits. | Four return fields |
| `review_reason` | TEXT | Required | Comma-separated list of fields and flags triggering review. OK means no rule triggered. | Field and flag names |

## fact_transactions

One row per individual payment or redemption. The saved result contains 32,778 rows.

`08_investor_transactions.csv` → `clean_transactions.csv` → `fact_transactions`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `tx_id` | INTEGER | PK | One-based source record number, excluding the header. Identifies one transaction in this version. | Input row order |
| `investor_id` | TEXT | Required | Pseudonymous course investor code. The same code can occur on many transactions. | investor_id |
| `transaction_date` | TEXT | FK → dim_date.date | Date of the investment or withdrawal, normalised to an ISO date. | transaction_date |
| `amfi_code` | TEXT | FK → dim_fund.amfi_code | Six-digit scheme plan identifier within the assigned data. Read it as text to preserve leading zeros. | amfi_code |
| `transaction_type` | TEXT | Required | SIP for a recurring contribution, Lumpsum for a one-time purchase, or Redemption for a withdrawal. | transaction_type |
| `amount_inr` | INTEGER | Required | Positive amount of the event in whole rupees, including for withdrawals. | amount_inr |
| `state` | TEXT | Required | Investor state associated with the event. | state |
| `city` | TEXT | Required | Investor city associated with the event. | city |
| `city_tier` | TEXT | Required | City group in the course file. T30 denotes the top 30 cities and B30 the other cities. | city_tier |
| `age_group` | TEXT | Required | Age band of the investor as recorded on the event. | age_group |
| `gender` | TEXT | Required | Gender label in the course file. | gender |
| `annual_income_lakh` | REAL | Required | Reported yearly income in lakh rupees. | annual_income_lakh |
| `payment_mode` | TEXT | Required | Payment channel recorded for this transaction. | payment_mode |
| `kyc_status` | TEXT | Required | Know Your Customer status. Verified and Pending are the two accepted labels for the assigned data. | kyc_status |
| `net_inr` | INTEGER | Required | Signed amount in rupees from the fund’s perspective. Purchases are positive and redemptions are negative. | amount_inr and transaction_type |

## fact_portfolio

One row per plan, reporting date and security. The saved result contains 322 rows.

`09_portfolio_holdings.csv` → `clean_holdings.csv` → `fact_portfolio`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `amfi_code` | TEXT | PK1, FK → dim_fund.amfi_code | Six-digit scheme plan identifier within the assigned data. Read it as text to preserve leading zeros. | amfi_code |
| `stock_symbol` | TEXT | PK3 | Security identifier in the reported holdings. | stock_symbol |
| `stock_name` | TEXT | Required | Name of the security or issuer. | stock_name |
| `sector` | TEXT | Required | Industry group assigned to the security. | sector |
| `weight_pct` | REAL | Required | Percentage of the portfolio allocated to this security. | weight_pct |
| `market_value_cr` | REAL | Required | Market value of the holding at the snapshot, in crore rupees. | market_value_cr |
| `current_price_inr` | REAL | Required | Price per security at the reporting date, in rupees. | current_price_inr |
| `portfolio_date` | TEXT | PK2, FK → dim_date.date | Date of the portfolio snapshot. | portfolio_date |

## fact_benchmark

One row per index and trading date. The saved result contains 8,050 rows.

`10_benchmark_indices.csv` → `clean_benchmarks.csv` → `fact_benchmark`

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `date` | TEXT | PK2, FK → dim_date.date | Trading date for the index closing value. | date |
| `index_name` | TEXT | PK1 | Benchmark identifier in the price history, for example NIFTY50. | index_name |
| `close_value` | REAL | Required | End-of-day index level in points. | close_value |

## dim_date

One row per calendar day in the combined reporting period. The saved result contains 1,610 rows.

This dimension is generated during loading and has no separate source CSV.

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `date` | TEXT | PK | Unique calendar day covering all dated facts, including monthly anchors and weekends. | Fact date range |
| `year` | INTEGER | Required | Four-digit calendar year. | dim_date.date |
| `month` | INTEGER | Required | Calendar month number from 1 to 12. | dim_date.date |
| `quarter` | INTEGER | Required | Calendar quarter from 1 to 4. January to March is quarter 1. | dim_date.date |
| `is_weekday` | INTEGER | Required | 1 for Monday through Friday and 0 on weekends. A weekday need not be a trading day. | dim_date.date |

## dim_fund_house

One row per asset management company. The saved result contains 10 rows.

This dimension is generated during loading and has no separate source CSV.

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `fund_house` | TEXT | PK | Unique company name from the fund master. This key links company assets without multiplying them by the number of schemes. | Distinct 01_fund_master.fund_house |

## v_nav_calendar

One row per scheme plan and calendar day in its NAV history. The saved result contains 64,320 rows.

The view derives its values from the NAV and calendar tables.

| Column | SQLite type | Key or constraint | Business meaning | Source or calculation |
|---|---|---|---|---|
| `amfi_code` | TEXT | View key | Six-digit scheme plan identifier within the assigned data. Read it as text to preserve leading zeros. | fact_nav.amfi_code |
| `nav_date` | TEXT | View key | Calendar day from the first through last supplied NAV date of this plan. | dim_date.date |
| `nav` | REAL | Derived view | Last known NAV of the plan on that date, in rupees per unit. | fact_nav.nav |
| `source_date` | TEXT | Derived view | Most recent observed price date for this plan on or before the calendar day. | Most recent fact_nav.nav_date |
| `is_filled` | INTEGER | Derived view | 1 if a price was carried forward from the same plan and 0 for an observed price. | nav_date differs from source_date |

## Query output fields

Unchanged columns keep their table definitions. These result fields use additional calculations.

| Query | Field and type | Definition | Source |
|---|---|---|---|
| 02 | month · TEXT | Year and month of the NAV observation. | fact_nav.nav_date |
| 02 | observations · INTEGER | Observed plan prices in this month. | fact_nav.is_filled = 0 |
| 02 | mean_nav_inr · REAL | Arithmetic mean NAV in rupees per unit, rounded to four decimals. | fact_nav.nav |
| 03 | prior_year_crore · INTEGER | SIP inflow in the same month one year before. Null if unavailable. | fact_sip_industry.sip_inflow_crore |
| 03 | yoy_growth_pct · REAL | 100 times the change divided by the prior year’s inflow. Null for missing or zero bases. | fact_sip_industry, current and previous year |
| 04 | transactions · INTEGER | Payment and redemption count per state. | fact_transactions |
| 04 | investors · INTEGER | Distinct investors in each state. | fact_transactions.investor_id |
| 04 | gross_inr · INTEGER | Sum of unsigned transaction values in rupees. | fact_transactions.amount_inr |
| 04, 10 | net_inr · INTEGER | Sum of signed transaction values by state or broad category. | fact_transactions.net_inr |
| 06 | net_inflow_crore · REAL | Net category inflow in crore rupees, summed from April 2024 to March 2025. | fact_category.net_inflow_crore |
| 07 | instalments · INTEGER | SIP events per age group and city tier. | fact_transactions.transaction_type |
| 07 | avg_sip_inr · REAL | Mean SIP amount in rupees, rounded to two decimals. | fact_transactions.amount_inr |
| 08 | excess_pp · REAL | Three-year plan return less its benchmark in percentage points. | fact_performance.return_3yr_pct and benchmark_3yr_pct |
| 10 | purchases_inr · INTEGER | SIP and lump sum purchases in rupees. | fact_transactions.amount_inr |
| 10 | redemptions_inr · INTEGER | Positive value of withdrawals in rupees. | fact_transactions.amount_inr |
