"""Clean the ten course files, build the Day 2 SQLite database and verify its outputs."""

import argparse
import re
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from query_report import write_report
from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[1]
# Original file stem, clean file stem, target table, natural key or presentation order.
FILES = [
    ("01_fund_master", "clean_fund_master", "dim_fund", "amfi_code"),
    ("02_nav_history", "clean_nav", "fact_nav", "amfi_code date"),
    ("03_aum_by_fund_house", "clean_aum", "fact_aum", "date fund_house"),
    ("04_monthly_sip_inflows", "clean_sip", "fact_sip_industry", "month"),
    ("05_category_inflows", "clean_category", "fact_category", "month category"),
    ("06_industry_folio_count", "clean_folios", "fact_folio", "month"),
    ("07_scheme_performance", "clean_performance", "fact_performance", "amfi_code"),
    ("08_investor_transactions", "clean_transactions", "fact_transactions", "tx_id"),
    (
        "09_portfolio_holdings",
        "clean_holdings",
        "fact_portfolio",
        "amfi_code portfolio_date stock_symbol",
    ),
    ("10_benchmark_indices", "clean_benchmarks", "fact_benchmark", "index_name date"),
]
DATE_COLS = ("date", "transaction_date", "portfolio_date", "launch_date", "month_start")
INT_COLS = {
    "min_sip_amount",
    "min_lumpsum_amount",
    "aum_crore",
    "num_schemes",
    "sip_inflow_crore",
    "morningstar_rating",
    "amount_inr",
}
REAL_COLS = {
    "expense_ratio_pct",
    "exit_load_pct",
    "nav",
    "aum_lakh_crore",
    "active_sip_accounts_crore",
    "new_sip_accounts_lakh",
    "sip_aum_lakh_crore",
    "yoy_growth_pct",
    "net_inflow_crore",
    "total_folios_crore",
    "equity_folios_crore",
    "debt_folios_crore",
    "hybrid_folios_crore",
    "others_folios_crore",
    "return_1yr_pct",
    "return_3yr_pct",
    "return_5yr_pct",
    "benchmark_3yr_pct",
    "alpha",
    "beta",
    "sharpe_ratio",
    "sortino_ratio",
    "std_dev_ann_pct",
    "max_drawdown_pct",
    "annual_income_lakh",
    "weight_pct",
    "market_value_cr",
    "current_price_inr",
    "close_value",
}
RETURNS = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse_date(series):
    """Read ISO dates and Indian day-first dates. Reject dates that cannot be interpreted."""
    parsed = pd.to_datetime(series, format="mixed", dayfirst=True, errors="raise")
    require(parsed.notna().all(), f"Missing date in {series.name}")
    return parsed.dt.normalize()


def read_source(path):
    frame = pd.read_csv(path, dtype="string", keep_default_na=False)
    require(not frame.empty, f"Empty data in {path.name}")
    for name in frame:
        values = frame[name].str.strip().replace("", pd.NA)
        if name not in ("nav", "yoy_growth_pct"):
            require(values.notna().all(), f"{path.name} has a missing {name}")
        if name in INT_COLS or name in REAL_COLS:
            if name.endswith("_pct"):
                values = values.str.removesuffix("%").str.strip()
            num = pd.to_numeric(values, errors="raise")
            require(np.isfinite(num.dropna().astype(float)).all(), f"Nonfinite {name}")
            if name in INT_COLS:
                require(num.mod(1).eq(0).all(), f"Expected whole numbers in {name}")
                values = num.astype("int64")
            else:
                values = num.astype("float64")
        elif name in DATE_COLS:
            values = parse_date(values)
        elif name == "month":
            values = pd.to_datetime(values, format="%Y-%m", errors="raise").dt.strftime(
                "%Y-%m"
            )
        frame[name] = values
    if "month" in frame:
        frame["month_start"] = pd.to_datetime(frame.month + "-01", format="%Y-%m-%d")
    if "amfi_code" in frame:
        require(
            frame.amfi_code.str.fullmatch(r"[0-9]{6}").all(),
            "Invalid course scheme code",
        )
    return frame


def clean_nav(frame):
    """Return input-date NAVs and the full, forward-filled calendar for comparison."""
    key = ["amfi_code", "date"]
    df = frame.drop_duplicates().sort_values(key, kind="stable").copy()
    require(
        not df.duplicated(key).any(),
        "Conflicting NAV values for the same plan and date",
    )
    require(df.nav.dropna().gt(0).all(), "NAV must be positive")
    calendars = []
    for code, group in df.groupby("amfi_code", sort=True):
        prices = group.set_index("date").nav
        days = pd.date_range(prices.index.min(), prices.index.max(), name="nav_date")
        observed = prices.reindex(days)
        filled = observed.ffill()
        require(
            filled.notna().all(),
            f"First NAV missing for {code}. No earlier price available",
        )
        calendar = pd.DataFrame(
            {
                "amfi_code": code,
                "nav": filled,
                "source_date": days.to_series().where(observed.notna()).ffill(),
                "is_filled": observed.isna().astype(int),
            }
        )
        calendars.append(calendar.reset_index())
        df.loc[group.index, "nav"] = filled.reindex(prices.index).to_numpy()
    df["is_filled"] = frame.loc[df.index, "nav"].isna().astype(int)
    # First return in a plan has no preceding observation. No weekend rows enter the calculation.
    df["daily_return"] = df.groupby("amfi_code").nav.pct_change(fill_method=None)
    return df[["amfi_code", "date", "nav", "daily_return", "is_filled"]], pd.concat(
        calendars, ignore_index=True
    )


def clean_transactions(frame):
    df = frame.copy()
    df.insert(0, "tx_id", np.arange(1, len(df) + 1))
    for column, allowed in (
        (
            "transaction_type",
            {"sip": "SIP", "lumpsum": "Lumpsum", "redemption": "Redemption"},
        ),
        ("kyc_status", {"verified": "Verified", "pending": "Pending"}),
    ):
        tokens = df[column].str.lower().str.replace(r"[\s_-]+", "", regex=True)
        require(tokens.isin(allowed).all(), f"Unexpected value in {column}")
        df[column] = tokens.map(allowed)
    require(df.amount_inr.gt(0).all(), "Transaction amounts must be positive")
    df["net_inr"] = df.amount_inr.where(
        df.transaction_type != "Redemption", -df.amount_inr
    )
    return df


def clean_performance(frame):
    df = frame.copy()
    for c in RETURNS:
        df[c] = pd.to_numeric(df[c], errors="raise")
        require(np.isfinite(df[c]).all(), f"Invalid return in {c}")
    # These are review signals, not instructions to remove observations.
    df["negative_sharpe"] = (df.sharpe_ratio < 0).astype(int)
    df["expense_flag"] = (~df.expense_ratio_pct.between(0.1, 2.5)).astype(int)
    q1, q3 = df[RETURNS].quantile(0.25), df[RETURNS].quantile(0.75)
    margin = 1.5 * (q3 - q1)
    unusual = (
        df[RETURNS].lt(q1 - margin) | df[RETURNS].gt(q3 + margin) | df[RETURNS].lt(-100)
    )
    df["return_flag"] = unusual.any(axis=1).astype(int)
    signals = unusual.assign(
        negative_sharpe=df.negative_sharpe.eq(1), expense_flag=df.expense_flag.eq(1)
    )
    df["review_reason"] = signals.apply(lambda r: ", ".join(r.index[r]) or "OK", axis=1)
    return df


def prepare(folder):
    frames, counts = {}, {}
    for source, _, table, key in FILES:
        df = read_source(folder / (source + ".csv"))
        counts[table] = len(df)
        if table == "fact_nav":
            df, calendar = clean_nav(df)
        elif table == "fact_transactions":
            # A repeated payment can be a valid transaction. Identify events by source position.
            df = clean_transactions(df)
        elif table == "fact_performance":
            df = clean_performance(df)
        require(not df.duplicated(key.split()).any(), f"{source} has duplicate keys")
        frames[table] = df.sort_values(key.split(), kind="stable").reset_index(
            drop=True
        )
    master = frames["dim_fund"].set_index("amfi_code")
    perf = frames["fact_performance"].set_index("amfi_code")
    require(master.index.equals(perf.index), "Performance codes differ from master")
    for label in ["scheme_name", "fund_house", "plan"]:
        require(
            master[label].eq(perf[label]).all(),
            f"Performance and master disagree on {label}",
        )
    require(
        master.sub_category.eq(perf.category).all(),
        "Performance category does not match subcategory",
    )
    require(
        np.allclose(
            master.expense_ratio_pct, perf.expense_ratio_pct, rtol=0, atol=1e-9
        ),
        "Expense ratios differ across sources",
    )
    require(
        set(frames["fact_nav"].amfi_code) == set(master.index),
        "Incomplete NAV coverage",
    )
    date_series = [
        df[k]
        for df in frames.values()
        for k in DATE_COLS
        if k in df and k != "launch_date"
    ]
    days = pd.date_range(
        min(s.min() for s in date_series), max(s.max() for s in date_series)
    )
    frames["dim_date"] = pd.DataFrame(
        {
            "date": days,
            "year": days.year,
            "month": days.month,
            "quarter": days.quarter,
            "is_weekday": (days.weekday < 5).astype(int),
        }
    )
    frames["dim_fund_house"] = pd.DataFrame(
        {"fund_house": sorted(master.fund_house.unique())}
    )
    for df in [*frames.values(), calendar]:
        for c in set(df).intersection((*DATE_COLS, "source_date", "nav_date")):
            df[c] = df[c].dt.strftime("%Y-%m-%d")
    return frames, counts, calendar


def query_list(sql):
    """Separate complete SQLite statements and preserve their short titles."""
    buf = ""
    for line in sql.splitlines():
        buf += line + "\n"
        if sqlite3.complete_statement(buf):
            title = re.match(r"-- Q(\d{2})\. (.+)", buf.strip())
            require(title, "Missing query heading")
            yield title.group(1), title.group(2), buf.strip()
            buf = ""
    require(not buf.strip(), "Incomplete SQL statement")


def build_db(path, frames, calendar):
    engine = create_engine(URL.create("sqlite", database=str(path)))

    @event.listens_for(engine, "connect")
    def enforce_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    try:
        with engine.begin() as conn:
            conn.connection.driver_connection.executescript(
                (ROOT / "sql/schema.sql").read_text(encoding="utf8")
            )
            require(
                conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1,
                "Key checks disabled",
            )
            order = ["dim_date", "dim_fund_house"] + [f[2] for f in FILES]
            counts = {}
            for name in order:
                df = frames[name]
                if name == "fact_nav":
                    df = df.rename(columns={"date": "nav_date"})
                df.to_sql(
                    name, con=conn, if_exists="append", index=False, chunksize=1500
                )
                counts[name] = conn.exec_driver_sql(
                    f'SELECT COUNT(*) FROM "{name}"'
                ).scalar_one()
                require(counts[name] == len(df), f"Load count mismatch in {name}")
            require(
                not conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall(),
                "Orphan keys",
            )
            require(
                conn.exec_driver_sql("PRAGMA integrity_check").scalar() == "ok",
                "SQLite integrity check failed",
            )
            actual = pd.read_sql_query(
                "SELECT * FROM v_nav_calendar ORDER BY amfi_code, nav_date", conn
            )
            pd.testing.assert_frame_equal(
                actual, calendar[actual.columns], check_dtype=False, check_exact=True
            )
            results = []
            for ident, title, sql in query_list(
                (ROOT / "sql/queries.sql").read_text(encoding="utf8")
            ):
                require(int(ident) == len(results) + 1, "Unexpected query number")
                answer = pd.read_sql_query(sql, conn)
                require(len(answer) > 0, f"Query {ident} returned no rows")
                results.append((ident, title, sql, answer))
            require(len(results) == 10, "Expected ten results")
            return counts, results
    finally:
        engine.dispose()


def run():
    frames, counts, calendar = prepare(ROOT / "data/raw")
    with TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)
        cleaned = stage / "data/processed"
        db = stage / "data/db/bluestock_mf.db"
        results_path = stage / "reports/local/query_results.html"
        for d in [cleaned, db.parent, results_path.parent]:
            d.mkdir(parents=True, exist_ok=True)
        sql_counts, answers = build_db(db, frames, calendar)
        audit = []
        for raw, clean, table, _ in FILES:
            target = cleaned / (clean + ".csv")
            df = frames[table]
            df.to_csv(target, index=False, lineterminator="\n")
            exported = len(pd.read_csv(target, dtype="string"))
            removed = counts[table] - len(df)
            require(
                removed == 0 or (table == "fact_nav" and removed > 0),
                "Unexpected change to row counts",
            )
            require(exported == sql_counts[table], f"Export mismatch for {table}")
            audit.append(
                (
                    raw + ".csv",
                    table,
                    counts[table],
                    removed,
                    exported,
                    sql_counts[table],
                )
            )
            print(
                f"{table:20s} source {counts[table]:6,}  removed {removed:3d}  CSV {exported:6,}  SQLite {sql_counts[table]:6,}"
            )
        write_report(results_path, audit, answers, calendar)
        # Only publish files after the full load and checks have succeeded.
        for f in [*cleaned.glob("*.csv"), db, results_path]:
            dest = ROOT / f.relative_to(stage)
            dest.parent.mkdir(parents=True, exist_ok=True)
            f.replace(dest)
    print(
        f"{len(answers)} queries passed. Open reports/local/query_results.html in a browser."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive", type=Path, help="Optional path to the original Datasets.zip"
    )
    args = parser.parse_args()
    if args.archive:
        from import_course import load

        load(args.archive)
    run()
