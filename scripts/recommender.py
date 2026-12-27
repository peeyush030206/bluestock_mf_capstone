"""Bluestock capstone | Day 6 | Peeyush Kandale

Rank the three highest Sharpe ratios within an exact course risk grade.
Run python recommender.py Moderate or python recommender.py --all.
Use --data for a Day 2 CSV/ZIP and --scorecard for optional Day 4 ratios.
All results describe supplied training data. They are unsuitable for investment decisions.
"""

import argparse
import csv
import io
import math
import sys
import zipfile
from pathlib import Path

GRADES = ("Low", "Moderate", "High")
CLEAN_NAME = "clean_performance.csv"


def _read(path, member):
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            matches = [k for k in archive.namelist() if k.split("/")[-1] == member]
            if len(matches) != 1:
                raise ValueError(f"Expected one {member} in {path.name}.")
            text = archive.read(matches[0]).decode("utf-8-sig")
    else:
        text = path.read_text(encoding="utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))


def find_data():
    """Find the cleaned performance input beside the script or in a project."""
    here = Path(__file__).resolve().parent
    for root in dict.fromkeys([here, Path.cwd(), here.parent, Path.cwd().parent]):
        for rel in (Path("data/processed") / CLEAN_NAME, Path(CLEAN_NAME),
                    Path("Bluestock_Day2_Submission.zip")):
            if (root / rel).is_file():
                return root / rel
    return None


def _ratio(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Every Sharpe ratio must be finite.")
    return number


def load_funds(data=None, scorecard=None):
    """Keep grade and Sharpe from one source unless Day 4 is explicitly chosen."""
    path = Path(data) if data is not None else find_data()
    if path is not None:
        rows = _read(path, CLEAN_NAME)
        source = path.name
    else:
        raise FileNotFoundError("Provide --data clean_performance.csv or the Day 2 ZIP.")
    if not rows:
        raise ValueError("No performance rows were found.")
    if scorecard is not None:
        alternate = _read(scorecard, "fund_scorecard.csv")
        scores = {str(r["amfi_code"]).strip(): _ratio(r["sharpe_ratio"]) for r in alternate}
        if len(scores) != len(alternate):
            raise ValueError("Duplicate AMFI code in the Day 4 scorecard.")
        if set(scores) != {str(r["amfi_code"]).strip() for r in rows}:
            raise ValueError("Day 2 and Day 4 AMFI codes do not match.")
        rows = [dict(r, sharpe_ratio=scores[str(r["amfi_code"]).strip()]) for r in rows]
        source += " with Day 4 scorecard ratios"
    return rows, source


def recommend(risk_appetite, funds=None):
    """Return up to three matching plans, sorted by Sharpe then AMFI code."""
    lookup = {g.casefold(): g for g in GRADES}
    grade = lookup.get(str(risk_appetite).strip().casefold())
    if not grade:
        raise ValueError("Choose Low, Moderate or High.")
    if funds is None:
        funds, _ = load_funds()
    if hasattr(funds, "to_dict"):
        funds = funds.to_dict(orient="records")
    seen, matches = set(), []
    for r in funds:
        code = str(r["amfi_code"]).strip()
        if not code.isdigit() or code in seen:
            raise ValueError("AMFI codes must be unique numeric identifiers.")
        seen.add(code)
        if str(r["risk_grade"]).strip().casefold() != grade.casefold():
            continue
        matches.append(dict(amfi_code=code, scheme_name=str(r["scheme_name"]).strip(),
                            risk_grade=grade, sharpe_ratio=_ratio(r["sharpe_ratio"])))
    matches.sort(key=lambda r: (-r["sharpe_ratio"], int(r["amfi_code"])))
    return [dict(rank=i, **row) for i, row in enumerate(matches[:3], start=1)]


def print_table(rows):
    if not rows:
        print("No exact matches.")
        return
    width = max(len(r["scheme_name"]) for r in rows)
    print(f"{'Rank':>4}  {'AMFI':<7}  {'Scheme':<{width}}  {'Grade':<9}  {'Sharpe':>7}")
    print("-" * (width + 37))
    for r in rows:
        print(f"{r['rank']:>4}  {r['amfi_code']:<7}  {r['scheme_name']:<{width}}  "
              f"{r['risk_grade']:<9}  {r['sharpe_ratio']:>7.3f}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Top three funds by course Sharpe ratio.")
    parser.add_argument("grade", nargs="?", help="Low, Moderate or High")
    parser.add_argument("--all", action="store_true", help="Print all three groups")
    parser.add_argument("--data", type=Path, help="Cleaned performance CSV or Day 2 ZIP")
    parser.add_argument("--scorecard", type=Path, help="Optional Day 4 scorecard CSV or ZIP")
    args = parser.parse_args(argv)
    if args.grade and args.all:
        parser.error("Choose one grade or --all.")
    try:
        funds, source = load_funds(args.data, args.scorecard)
        grade = args.grade
        if not grade and not args.all:
            grade = input("Enter Low, Moderate or High (press Enter for all three) > ").strip() if sys.stdin.isatty() else ""
        print("Bluestock | Course rankings |", source)
        for g in ([grade] if grade else GRADES):
            print()
            print_table(recommend(g, funds))
        print("\nEducational exercise using historical course figures. No investment advice.")
    except (OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
