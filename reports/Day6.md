# Day 6 · Advanced analytics and risk metrics

Peeyush Kandale · Bluestock mutual fund capstone

[Executed notebook](../notebooks/Advanced_Analytics.ipynb) · [Risk report](var_cvar_report.csv) · [Fund recommender](../scripts/recommender.py) · [Rolling Sharpe chart](charts/rolling_sharpe_chart.png)

## Results

1. SBI Small Cap Direct had the lowest 95% return cutoff at −2.686%. ABSL Small Cap Regular had the most negative conditional average at −3.246%.
2. SBI Bluechip had a positive rolling Sharpe in 83.0% of the 1,060 windows. Its last ratio was 2.97.
3. The 2024 cohort invested ₹225.81 crore. The smaller 2025 cohort had a higher average SIP of ₹13,505. Newer investors had less time to accumulate purchases.
4. Of 1,362 investors with at least six SIP payments, 1,361 had at least one interval longer than 35 days. The average interval exceeded 35 days for 1,332. These flags measure payment timing. They cannot establish cancellations.
5. Axis Bluechip Regular had the highest sector HHI at 0.2968, with IT accounting for 48.69% of its portfolio.

![Five rolling Sharpe paths](charts/rolling_sharpe_chart.png)

## Data and interpretation

Course NAVs span 3 January 2022 to 29 May 2026. Each scheme has 1,149 daily returns. Historical VaR uses the linearly interpolated fifth percentile. CVaR averages the returns strictly below it. The risk report includes signed rates, signed percentages and positive loss equivalents.

The rolling formula uses the sample standard deviation, 90 trading returns and a zero risk-free rate. The recommender ranks exact risk grades using the paired Sharpe ratios from the course performance table. It orders tied ratios by AMFI code. The optional Day 4 mode uses recalculated Sharpe ratios.

[Investor cohorts](cohort_analysis.csv) · [SIP summary](sip_summary.csv) · [HHI by equity scheme](sector_hhi.csv) · [Sector chart](charts/sector_hhi_chart.png) · [Rankings](recommendations.csv)

The course includes simulated NAV paths and synthetic transactions. These historical rankings are an educational exercise. The six debt schemes have no equity holdings in the supplied breakdown.

## Reproduce locally

1. Use Python 3.11 or 3.12 with pandas, NumPy, Matplotlib, Jupyter and IPython.
2. Keep the authorised Day 2 ZIP named Bluestock_Day2_Submission.zip in the project root or extract its data/processed folder there.
3. Open the notebook and choose **Run All**. It writes the reports to **day6_outputs** in the project directory. Keep this generated directory and the source data private.
4. From the repository root, try the examples below. The third command takes the Day 4 scorecard path. The optional final check needs the Day 2 database and cleaned CSVs in their original locations after extraction.

~~~shell
python scripts/recommender.py Moderate
python scripts/recommender.py --all
python scripts/recommender.py High --scorecard fund_scorecard.csv
python tests/verify_day6.py
~~~

The repository version uses local inputs. It omits the performance snapshot, source records, investor IDs and individual gap histories.
