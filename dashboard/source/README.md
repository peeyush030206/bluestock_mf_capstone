# Rebuild the dashboard from the course inputs

The prebuilt PBIX opens from its embedded snapshot and does not need a local input folder. The following steps are for reproducing the model from the same training sources. The data checks target this specific release. Run the commands from this directory in an isolated Python 3.12 environment.

## Local inputs

1. From the Day 2 submission, copy the **data** directory here. It must contain **db/bluestock_mf.db** and all ten **processed/clean_*.csv** files.
2. Copy **fund_scorecard.csv** from the Day 4 submission here.
3. Keep **industry.csv** and **bluestock-icon.webp** beside the Python scripts. The industry file contains the 48 month-end observations and their AMFI workbook references. The logo comes from the [Bluestock site](https://bluestock.in/assets/img/brand/bluestock-icon.webp).
4. Install the packages and the browser for preview exports.

~~~shell
python -m pip install -r requirements.txt
python -m playwright install chromium
~~~

## Build and check

~~~shell
python native.py
python testmodel.py
python validate.py
python preview.py
python check_preview.py
python render.py
~~~

The Python build reads the cleaned CSVs and verifies their fields against SQLite in read-only mode. SQLite also supplies the date dimension. The eight model tables have embedded Power Query inputs. Refresh reads the snapshot. Run the build again to import changed files and update the source checks if the training release changes.

- **native/** holds the Power BI file and theme. Set the MF_FONT and MF_BOLD environment variables to local TrueType font paths if the system lacks Inter, Segoe UI or DejaVu Sans.
- **site/** holds a self-contained HTML dashboard, the PDF and four PNGs. Preview generation decodes the saved PBIX. Investor data in this view are grouped by month, state, age band, tier and transaction type. The HTML file also includes the daily NAV history and should be handled as a course data file.
- **check/** holds local previews for visual inspection. The render script uses the installed Playwright browser unless CHROMIUM_PATH points to another Chromium executable.

## Data model

| Table | Rows | Grain |
| --- | ---: | --- |
| Calendar | 1,610 | One day |
| Funds | 40 | One AMFI plan, with Day 4 scores and scheme assets |
| Prices | 46,000 | Plan and trading date, including benchmark close |
| Activity | 32,778 | One synthetic transaction, excluding investor and transaction IDs |
| Industry | 48 | One calendar month with SIP and index figures, plus available folios |
| Houses | 90 | Fund house and snapshot date |
| Flows | 144 | Category and FY25 month |
| Holdings | 322 | Plan, portfolio date and stock |

Calendar filters all six dated fact tables by Date. Funds filters Prices, Activity and Holdings by amfi_code. These nine active relationships use one-to-many cardinality from the dimensions to the facts. Native report pages use 44 DAX measures including tooltip and formatting measures.

The build verifies native structure and data with pbix-mcp and independently reads the binary columns with PBIXRay. The browser tests exercise filters, sort order, tooltips, detail selection, reset and layout at three widths. These tests do not run Power BI Desktop.
