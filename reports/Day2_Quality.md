# Day 2 | Data quality and SQL results

All 10 files match the Day 1 manifest. The 87,533 records in the assigned CSVs reconcile to 87,533 cleaned records and 87,533 loaded rows across the ten corresponding SQLite tables. The [data dictionary](../data_dictionary.md) shows all ten counts and the source for each field.

## Checks and findings

| Check | Result | Treatment |
|---|---|---|
| NAV keys | 40 plans with 1,150 observed dates each. No duplicate keys, missing observations within input rows or nonpositive prices. | Keep 46,000 rows sorted by plan and date. The first return for each plan remains null. |
| Calendar | 64,320 plan dates from 3 January 2022 to 29 May 2026, including 18,320 weekend gaps. | Carry the earlier price forward only within its plan. The SQLite view agrees with the daily pandas series on every row. |
| Transactions | 19,716 SIP, 8,095 Lumpsum and 4,967 Redemption events across 5,000 investor identifiers. All 32,778 amounts are positive. | Keep signed net flows in a separate column. |
| KYC | 30,146 Verified and 2,632 Pending events. No unexpected statuses. | Preserve both labels. Each event contributes one count. |
| Performance | All 160 plan and benchmark return values are numeric. Seven of the 40 plans trigger the return screen. | Keep the original values and the names of the flagged fields. A large difference across categories can explain an outlier. |
| Expense and risk | Costs range from 0.55% to 1.64%. All are within the 0.10% to 2.50% limits. No negative Sharpe ratios. | The two flags remain zero throughout the snapshot. |
| Industry SIP | January through December 2022 have no prior-year base. | Leave 12 growth values blank. All 36 comparable months agree with the supplied growth to two decimal places. |
| Portfolio coverage | 322 holdings for 34 of the 40 plans on 31 December 2025. | The other six plans have no supplied holdings. Do not infer zero exposure. |
| Database | SQLite integrity check passed with zero foreign-key violations. | The two additional dimensions contain 10 houses and 1,610 calendar dates. The NAV view adds no stored fact rows. |

## Ten query results

| Query | Result rows | Reading the output |
|---|---:|---|
| 01 · Largest plans | 5 | The Mirae Asset Emerging Bluechip regular growth plan leads the supplied snapshot at ₹49,046 crore. |
| 02 · Monthly NAV | 2,120 | Plan 100016 averaged ₹512.5353 over 21 observations in January 2022. |
| 03 · SIP growth | 48 | December 2025 inflows grew 17.17% year over year, from ₹26,459 crore to ₹31,002 crore. |
| 04 · State activity | 12 | Punjab recorded the most transactions, with 2,965 events. |
| 05 · Low costs | 14 | Fourteen plans had annual expense ratios below 1%. |
| 06 · Category inflows | 3 | Liquid funds led FY 2024–25 with ₹451,275 crore of net inflows in the course data. |
| 07 · SIP amount | 10 | For ages 18–25, the average B30 payment was ₹11,231.95 across 1,145 instalments. |
| 08 · Return leaders | 12 | The leading ELSS plan returned 13.58% over the supplied three-year measure, 0.54 percentage points above its benchmark. |
| 09 · Fund houses | 10 | SBI Mutual Fund reported the largest house total on 31 December 2025 at ₹1,250,000 crore. |
| 10 · Net investment | 2 | The recorded equity purchases exceeded redemptions by ₹860,134,016. |

The [SQL statements](../sql/queries.sql) produce 2,236 rows in total. The generated offline report contains every result with its SQL. Tests recompute these results independently from the ten original files using pandas. The figures describe this training dataset.
