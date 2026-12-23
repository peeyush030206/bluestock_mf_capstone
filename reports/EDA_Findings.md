# Exploratory data analysis

Peeyush Kandale · Bluestock Fintech · Mutual Fund Analytics · Day 3

The [analysis notebook](../notebooks/EDA_Analysis.ipynb) uses ten training files. Industry totals and the investor sample cover different dates. The figures describe this exercise only. Select any figure below to open the full image.

![Monthly industry SIP inflows from January 2022 to December 2025](charts/eda/04_monthly_sip_inflows.png)

## Ten findings

**01 · Market movement**  
In 2023, 34 of 40 plans gained value and the Nifty 100 rose 7.66%, before the index fell 25.95% from its February 2024 peak to its October low. [Figure 01](charts/eda/01_daily_nav_40_plans.png) · [Figure 02](charts/eda/02_market_context.png)

**02 · Fund houses**  
SBI led the ten fund houses in December 2025 with ₹12.50 lakh crore in assets, ahead of ICICI Prudential at ₹10.74 lakh crore. [Figure 03](charts/eda/03_aum_by_house.png)

**03 · SIP contributions**  
Monthly SIP inflows rose 169.2% from January 2022 to a series high of ₹31,002 crore in December 2025, even as year-on-year growth slowed to 17.17%. [Figure 04](charts/eda/04_monthly_sip_inflows.png) · [Figure 05](charts/eda/05_sip_growth_yoy.png)

**04 · Category inflows**  
Liquid funds led net inflows in each month from April 2024 through March 2025 and accounted for 48.41% of the total across 12 categories. [Figure 07](charts/eda/07_category_inflows.png)

**05 · Investor ages**  
Investors aged 26–35 made up the largest group at 2,033 of 5,000 people, with a median SIP payment of ₹5,070 compared with ₹5,420.50 for those aged 56 and over. [Figure 08](charts/eda/08_investor_age.png) · [Figure 09](charts/eda/09_sip_size_by_age.png)

**06 · Geography**  
Madhya Pradesh led the sample with ₹206.82 lakh in SIP payments, while T30 cities across all states accounted for 66.7% of SIP value. [Figure 11](charts/eda/11_sip_by_state.png) · [Figure 12](charts/eda/12_t30_b30.png)

**07 · Payment frequency**  
SIPs made up 60.2% of transactions but only 6.2% of gross value, while lump sums accounted for 58.5% of gross value. [Figure 13](charts/eda/13_transaction_mix.png)

**08 · Folio growth**  
Industry folios rose from 13.26 crore in January 2022 to 26.12 crore in December 2025, with equity contributing 9.00 crore of the 12.86 crore increase. [Figure 14](charts/eda/14_folio_growth.png) · [Figure 15](charts/eda/15_folios_by_class.png)

**09 · Daily returns**  
All 45 pairs among the ten selected funds showed little linear association in daily returns, with correlations ranging from −0.051 to +0.049. [Figure 16](charts/eda/16_return_correlation.png)

**10 · Equity holdings**  
Banking had the highest average weight at 19.18% and appeared in 30 of the 34 equity plans on 31 December 2025. [Figure 17](charts/eda/17_sector_allocation.png) · [Figure 18](charts/eda/18_sector_breadth.png)

## All 18 charts

| Topic | Report figures |
| --- | --- |
| NAV and market | [01 All 40 plans](charts/eda/01_daily_nav_40_plans.png) · [02 Nifty 100](charts/eda/02_market_context.png) |
| Industry assets | [03 AUM by house](charts/eda/03_aum_by_house.png) |
| SIP trends | [04 Inflows](charts/eda/04_monthly_sip_inflows.png) · [05 Growth](charts/eda/05_sip_growth_yoy.png) · [06 New accounts](charts/eda/06_new_sip_accounts.png) |
| Categories | [07 Net inflow heatmap](charts/eda/07_category_inflows.png) |
| Demographics | [08 Age](charts/eda/08_investor_age.png) · [09 SIP payments](charts/eda/09_sip_size_by_age.png) · [10 Gender](charts/eda/10_gender_split.png) |
| Geography | [11 States](charts/eda/11_sip_by_state.png) · [12 City tiers](charts/eda/12_t30_b30.png) |
| Transactions | [13 Count and value](charts/eda/13_transaction_mix.png) |
| Folios | [14 Milestones](charts/eda/14_folio_growth.png) · [15 Asset classes](charts/eda/15_folios_by_class.png) |
| Co-movement | [16 Return correlations](charts/eda/16_return_correlation.png) |
| Equity portfolios | [17 Sector weights](charts/eda/17_sector_allocation.png) · [18 Plans per sector](charts/eda/18_sector_breadth.png) |

## Reproducing the results

Use the Python environment from the project requirements. Run all cells in order with the ten authorised Day 2 CSVs under data/processed, or keep an authorised copy of Datasets.zip or Bluestock_Day2_Submission.zip in the project root. The notebook writes 18 PNGs to reports/local/eda/charts and two offline Plotly views to reports/local/eda/interactive. The public notebook omits saved outputs.

Daily NAV history covers 3 January 2022 to 29 May 2026. AUM uses the latest available snapshot in each year. The investor sample covers 1 January 2024 to 30 May 2025. Each investor counts once for demographics, each SIP instalment counts once for payment sizes, and all 34 equity plans receive equal weight for sector allocation.
