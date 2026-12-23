# Fund performance analytics

Peeyush Kandale · Bluestock Fintech · Mutual Fund Analytics · Day 4

The highest three-year compound growth rate belongs to the Axis Midcap regular growth plan at 36.24%. The Mirae Asset Large Cap regular growth plan earns the highest overall score at 84.36 out of 100. Its Sharpe ratio of 1.448 ranks first. Its worst peak-to-trough loss is 11.27%, compared with 20.96% for the Axis plan.

![The top five plans by score and two Nifty benchmarks, each starting at 100](charts/benchmark_chart.png)

## Five highest scores

All five are regular growth plans. Returns and tracking errors below use the 756 daily changes ending 29 May 2026. Each tracking error is the annualised sample standard deviation of the plan's daily return minus the corresponding index return.

| Rank | Plan | Score | 3Y CAGR | Sharpe | TE vs Nifty 50 | TE vs Nifty 100 |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Mirae Asset Large Cap | 84.36 | 31.50% | 1.448 | 19.30% | 18.89% |
| 2 | HDFC Mid-Cap Opportunities | 81.79 | 33.76% | 1.094 | 22.90% | 22.58% |
| 2 | ICICI Pru Midcap | 81.79 | 29.65% | 1.180 | 22.72% | 23.21% |
| 4 | Kotak Flexicap | 79.23 | 25.41% | 1.307 | 20.53% | 20.66% |
| 5 | Axis Midcap | 76.41 | 36.24% | 0.998 | 23.96% | 24.16% |

## How to reproduce the results

Use the repository's Python environment and the verified Day 2 files in data/processed. Alternatively place the original course Datasets.zip or the Day 2 submission archive at the repository root.

1. Run [Performance_Analytics.ipynb](../notebooks/Performance_Analytics.ipynb) from top to bottom. The publicly shared source has its cell outputs cleared.
2. For a command-line run, execute the commands below from the project root. The validation script reads the cleaned Day 2 inputs.

       python scripts/compute_metrics.py
       python tests/verify_performance.py

3. Open reports/local/performance for fund_scorecard.csv, alpha_beta.csv and benchmark_chart.png. Its supporting folder contains the comparison tables and daily series. The separate submission includes the executed notebook.

## Reading the scorecard

- The input contains 46,000 NAVs covering 40 plans, from 3 January 2022 to 29 May 2026. Before compounding, the analysis aligns the Nifty 50 and Nifty 100 levels on the same dates.
- One year uses 252 recorded changes. The three-year window starts on 6 July 2023. A five-year result would need 1,260 changes. Each plan has 1,149. The calculated five-year field stays blank, while the separate supplied field preserves the course snapshot for reference.
- For full-history Sharpe and Sortino, the daily excess mean deducts 0.065 divided by 252. The denominators are the sample standard deviation of all days and of negative days respectively. Both ratios are annualised by the square root of 252.
- Beta is the slope of fund returns on Nifty 100 daily returns. Annual alpha equals 252 times the daily intercept. The largest R² is 0.002793, so even the strongest linear fit explains less than 0.28% of daily variation in this exercise.
- The maximum drawdown is the lowest NAV relative to its running peak, minus one. The largest loss was 52.57% for SBI Small Cap Direct from 17 January 2023 to 28 October 2025. That peak had not been regained by 29 May 2026.
- Each component rank earns a linear share of its possible points. Growth receives 30 points, Sharpe 25, annual alpha 20, lower costs 15 and smaller drawdown losses 10. Component ties receive their average rank. Equal total scores share a rank and appear in order of scheme code.

The course uses simulated price paths. The calculations describe this dataset only. The work was prepared with AI assistance for review.

**Source** · Bluestock Mutual Fund Analytics Capstone, pages 13 and 19. Inputs 01, 02, 07 and 10.
