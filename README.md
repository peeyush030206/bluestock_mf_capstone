# Mutual fund analytics • Day 1

The first step inspects ten course CSV files and checks whether every scheme in the fund master appears in the NAV history. A separate script saves the six requested MFAPI responses as CSV files. See [the data quality summary](reports/Day1_Quality.md) for the findings.

## Run the checks

Use Python 3.11 or 3.12. From the repository root on Windows, run these commands with your authorised course download. Substitute its actual location for the example path.

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/import_course.py "C:\path\to\Datasets.zip"
.venv\Scripts\python.exe scripts/data_ingestion.py
```

On macOS or Linux, use python3 for the first command and .venv/bin/python thereafter. The importer verifies the ten original file hashes before copying them. The script prints dimensions, types and the first five records for every table, then reports unique master values and checks code coverage. Its local outputs go in reports/local. The notebook in notebooks runs the same inspection.

## Retrieve NAV histories

Run `python scripts/live_nav_fetch.py` in the active environment with internet access. This refreshes the local files. Five histories are in data/raw/live_by_code. The separate example for 125497 is in practice/source_demo. The local nav_manifest.csv records the actual response names, dates, URLs, checksums and row counts. Use `python scripts/data_ingestion.py` again to check the downloaded snapshots.

The training master and real-world codes differ. The analysis treats course codes as identifiers within the exercise. No external prices are substituted for the course histories.

This source copy excludes course data, investor-level logs, the database, credentials and raw downloads. The supplied analysis and code were prepared with AI assistance for review. The snapshot describes an educational exercise.
