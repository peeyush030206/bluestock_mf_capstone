# Mutual fund dashboard

Peeyush Kandale · Bluestock Fintech · Data Analyst Capstone

[View the four-page report](Dashboard.pdf) · [Colour theme](Bluestock.json) · [Build instructions](source/README.md)

[![Indian mutual fund industry overview](Page_1.png)](Dashboard.pdf)

## Reading the report

| Page | What to explore |
| --- | --- |
| [1 · Industry overview](Page_1.png) | Compare month-end industry assets from January 2022 through December 2025 and filter fund houses by snapshot. The cards stay on December 2025. |
| [2 · Fund performance](Page_2.png) | Filter 40 plans by house, category, segment and plan. Select a bubble or scorecard row to compare the fund and Nifty 100. In Power BI, right-click a Fund cell and choose **Drill through → NAV detail**. |
| [3 · Investor analytics](Page_3.png) | Filter the course transactions by state, age group and city tier. The donut counts transactions. Gross amount adds purchases and redemptions. Net investment subtracts redemptions from purchases. |
| [4 · SIP and market trends](Page_4.png) | Use the left axis for monthly SIP inflows and the right axis for the Nifty 50 close. The lower charts cover FY25 only, from April 2024 to March 2025. |

## What the figures mean

- **Industry size.** The brief gives a figure of ₹81 lakh crore. The saved December 2025 AMFI month-end series gives ₹80.23 lakh crore. The chart uses this series consistently over 48 months. The ten fund houses in the training dataset total ₹62.74 lakh crore, a subset of the industry. The [monthly source register](source/industry.csv) records the source and row used each month.
- **Course inputs.** The December 2025 SIP inflow is ₹31,002 crore. Active SIP accounts grew from 8.50 crore to 9.35 crore in twelve months, up 10.0%. The folio card uses the project's value of 26.12 crore. The scheme count is 1,908.
- **Fund comparison.** Both series start at 100 on 3 January 2022. The overview uses month-end observations. Daily data extend through 29 May 2026. The annualised volatility and score come from the Day 4 analysis. The score uses three-year return, Sharpe ratio, alpha, expense ratio and maximum drawdown with weights of 30%, 25%, 20%, 15% and 10%. Lower fees and less severe drawdowns improve the score.
- **Coverage.** Transactions run from 1 January 2024 through 30 May 2025. Monthly SIPs, folios, the industry aggregate and the ten-house comparison cover different populations. The project brief describes synthetic investor transactions and NAVs simulated from historical anchors. These figures are for training.

## Files and review

The Power BI deliverable is named **bluestock_mf_dashboard.pbix**. It contains a portable snapshot of the eight model tables and their Power Query data. The source CSVs and SQLite database stay outside this repository folder. The Power BI file is distributed separately with the assignment because its data can be extracted.

The four-page PDF and PNGs are companion exports from a separate browser rendering of the saved Power BI data. It has the same measures and views with a custom layout. In that version, **Detail →** opens a daily comparison and the year selector rebases to the selected period. The Power BI daily page preserves the original base date.

The model has been checked against all ten cleaned CSVs, the SQLite tables and the scorecard. The checks also cover the embedded data, relationships, report bindings and selected DAX measures. Microsoft Power BI Desktop rendering requires a Windows check. Before final submission, open the PBIX, verify the four visible tabs, use one slicer, test the Fund drill-through and inspect the FY25 heatmap. For exact Desktop captures, export the PDF and capture each page there.

Brand mark supplied by Bluestock Fintech with the project materials.
