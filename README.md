# Mutual fund analytics | Bluestock capstone

Peeyush Kandale · Data analyst internship

## Day 2 · Data cleaning and SQL database design

Python cleans ten course files and loads 87,533 source rows into SQLite. The database keeps scheme and fund-house figures separate. It preserves reported NAV dates and provides an additional daily view for dates without a published price.

| Review | What it contains |
|---|---|
| [Quality checks](reports/Day2_Quality.md) | Reconciled row totals, exceptions and query findings |
| [Data dictionary](data_dictionary.md) | Column definitions, units, keys and sources |
| [Schema](sql/schema.sql) | Dimensions, fact tables, constraints, indexes and a daily NAV view |
| [Queries](sql/queries.sql) | Ten analytical questions, including SIP growth and plan-level AUM |
| [ETL script](scripts/etl_pipeline.py) | Cleaning, SQLAlchemy load and validation |
| [Tests](tests/test_day2.py) | Checks against raw inputs and small examples with invalid values |

### Reproduce Day 2

Use Python 3.11 or 3.12, SQLite 3.25 or newer, and an authorised copy of the original training archive. On Windows open PowerShell in the repository folder. Skip the environment setup if you have the Day 1 environment.

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/etl_pipeline.py --archive "C:\path\to\Datasets.zip"
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS or Linux, use `python3` to create the environment and `.venv/bin/python` for the remaining commands. If the ten verified files are already under `data/raw/`, omit `--archive` and its path. Close any open copy of the SQLite file before a rerun. The script replaces the local Day 2 outputs following successful validation.

1. Open `reports/local/query_results.html` in a browser to review the ten results and each SQL statement.
2. Inspect `data/processed/` for the ten clean CSVs and `data/db/bluestock_mf.db` for the loaded database.
3. Use the [SQL instructions](sql/README.md) to rerun the queries. The public repository contains code and aggregate checks. The datasets, database and full local results stay with the authorised reviewer.

## Day 1 · Project setup and data ingestion

The first step inspects ten course CSV files and checks whether every scheme in the fund master appears in the NAV history. A separate script saves the six requested MFAPI responses as CSV files. See [the data quality summary](reports/Day1_Quality.md) for the findings.

### Run the checks

Use Python 3.11 or 3.12. From the repository root on Windows, run these commands with your authorised course download. Substitute its actual location for the example path.

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/import_course.py "C:\path\to\Datasets.zip"
.venv\Scripts\python.exe scripts/data_ingestion.py
```

On macOS or Linux, use python3 for the first command and .venv/bin/python thereafter. The importer verifies the ten original file hashes before copying them. The script prints dimensions, types and the first five records for every table, then reports unique master values and checks code coverage. Its local outputs go in reports/local. The notebook in notebooks runs the same inspection.

### Retrieve NAV histories

Run `python scripts/live_nav_fetch.py` in the active environment with internet access. This refreshes the local files. Five histories are in data/raw/live_by_code. The separate example for 125497 is in practice/source_demo. The local nav_manifest.csv records the actual response names, dates, URLs, checksums and row counts. Use `python scripts/data_ingestion.py` again to check the downloaded snapshots.

The training master and real-world codes differ. The analysis treats course codes as identifiers within the exercise. No external prices are substituted for the course histories.

This source copy excludes course data, investor-level logs, the database, credentials and raw downloads. The supplied analysis and code were prepared with AI assistance for review. The snapshot describes an educational exercise.
