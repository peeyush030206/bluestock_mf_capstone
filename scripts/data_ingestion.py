"""Profile the ten course tables and validate local identifier coverage for Day 1."""

import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "reports" / "local"
FILES = [
    "fund_master",
    "nav_history",
    "aum_by_fund_house",
    "monthly_sip_inflows",
    "category_inflows",
    "industry_folio_count",
    "scheme_performance",
    "investor_transactions",
    "portfolio_holdings",
    "benchmark_indices",
]


def validate_downloads():
    """Validate an existing set of six local snapshots without making a network request."""
    manifest = ROOT / "nav_manifest.csv"
    if not manifest.is_file():
        print(
            "NAV snapshots not present. Run scripts/live_nav_fetch.py for the online step."
        )
        return
    log = pd.read_csv(manifest, dtype={"code": "string"})
    codes = {"125497", "119551", "120503", "118632", "119092", "120841"}
    if len(log) != 6 or set(log.code) != codes:
        raise ValueError(
            "The NAV manifest must list the six requested codes once each."
        )
    print("\nExternal histories • saved separately from the course files")
    for row in log.itertuples():
        folder = (
            "practice/source_demo" if row.code == "125497" else "data/raw/live_by_code"
        )
        file = ROOT / folder / f"nav_{row.code}.csv"
        if hashlib.sha256(file.read_bytes()).hexdigest() != row.sha256:
            raise ValueError(
                f"Downloaded file differs from the manifest for {row.code}."
            )
        d = pd.read_csv(file, dtype={"amfi_code": "string"})
        if (
            len(d) != row.observations
            or set(d.amfi_code) != {row.code}
            or set(d.scheme_name) != {row.source_name}
        ):
            raise ValueError(f"Incorrect downloaded history for {row.code}.")
        invalid = pd.to_numeric(d.nav, errors="coerce").fillna(0).le(0).sum()
        print(
            row.code,
            row.source_name,
            f"({len(d):,} rows, {invalid} invalid or nonpositive)",
        )
    print(
        "Verified 6/6 downloaded files. Review source names before using a code outside the exercise."
    )


def read_all(verbose=True):
    """Print the requested file previews and the fund master profile."""
    OUT.mkdir(parents=True, exist_ok=True)
    catalog = json.loads((RAW / "manifest.json").read_text(encoding="utf8"))
    frames, profile = [], []
    for number, label in enumerate(FILES, 1):
        f = RAW / f"{number:02d}_{label}.csv"
        if not f.is_file():
            raise FileNotFoundError(
                f"{f.name} is missing. First run scripts/import_course.py on the original course ZIP."
            )
        frame = pd.read_csv(f, dtype={"amfi_code": "string"}, encoding="utf-8-sig")
        if frame.empty:
            raise ValueError(f"{f.name} is empty.")
        rows, fields = frame.shape
        profile.append(
            dict(
                file=f.name,
                rows=rows,
                fields=fields,
                missing_cells=int(frame.isna().sum().sum()),
                duplicates=int(frame.duplicated().sum()),
                matches_original=hashlib.sha256(f.read_bytes()).hexdigest()
                == catalog[f.name]["sha256"],
            )
        )
        if verbose:
            print("\n", f.name, " | shape", frame.shape)
            print("Column types\n", frame.dtypes.to_string())
            print("First five rows\n", frame.head().to_string(index=False))
        frames.append(frame)
    summary = pd.DataFrame(profile)
    summary.to_csv(OUT / "input_profile.csv", index=False)
    if not summary.matches_original.all():
        print(
            "Input version changed. Inspect input_profile.csv before using the earlier report."
        )
    master, history = frames[:2]
    print("\nFund master")
    for key in ["fund_house", "category", "sub_category", "risk_category"]:
        entries = sorted(master[key].dropna().unique())
        print(f"{key} ({len(entries)})", " | ".join(entries))
    if master.amfi_code.isna().any() or not master.amfi_code.is_unique:
        raise ValueError("The master needs one nonblank code per plan.")
    codes = set(master.amfi_code)
    nav_codes = set(history.amfi_code.dropna())
    if codes != nav_codes or history.amfi_code.isna().any():
        raise ValueError(
            f"Missing NAV codes {codes - nav_codes}. Extra NAV codes {nav_codes - codes}."
        )
    for ix in [6, 7, 8]:
        if not frames[ix].amfi_code.isin(codes).all():
            raise ValueError(f"Unmatched codes in {FILES[ix]}.")
    counts = history.groupby("amfi_code").size()
    missing = frames[3].loc[frames[3].yoy_growth_pct.isna(), "month"].tolist()
    note = [
        f"{len(frames)} CSVs, {summary.rows.sum():,} total rows, {summary.duplicates.sum()} exact duplicate rows.",
        f"{len(codes)} of {len(codes)} master codes appear in NAV history. No extra codes.",
        f"{len(history):,} NAV observations. Per plan, minimum {counts.min()} and maximum {counts.max()}.",
        f"Repeated scheme-date keys: {history.duplicated(['amfi_code', 'date']).sum()}.",
        f"Missing cells across all inputs: {summary.missing_cells.sum()}.",
        f"Missing SIP annual growth months: {', '.join(missing) or 'none'}.",
        "Annual growth needs the same month in the previous year. Leave unavailable comparisons blank.",
        "Match identifiers inside the course data only. Review the separate MFAPI names in nav_manifest.csv.",
    ]
    print("\nData quality\n" + "\n".join(note))
    (OUT / "quality.txt").write_text("\n".join(note) + "\n", encoding="utf8")
    return frames


if __name__ == "__main__":
    import sys

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    read_all()
    validate_downloads()
