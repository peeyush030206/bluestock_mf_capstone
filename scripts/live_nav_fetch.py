"""Download by number, preserving the source identity. Never join by a name in the PDF."""

from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import math
import tempfile

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = Path(__file__).resolve().parents[1]
# The labels are from page 9 of the capstone. They are unverified instructions, not metadata.
TASK = {
    "119551": "SBI Bluechip",
    "120503": "ICICI Bluechip",
    "118632": "Nippon Large Cap",
    "119092": "Axis Bluechip",
    "120841": "Kotak Bluechip",
}
DEMO = {"125497": "HDFC Top 100"}
CHECKED = {
    "119551": ("aditya birla", "banking"),
    "120503": ("axis", "elss"),
    "118632": ("nippon", "large cap"),
    "119092": ("hdfc", "money market"),
    "120841": ("quant", "mid cap"),
    "125497": ("sbi", "small cap"),
}


def parse(code, result):
    """Reject wrong IDs or missing names. Keep all source rows, including anomalies."""
    meta = result.get("meta", {})
    if str(meta.get("scheme_code")) != code or not meta.get("scheme_name"):
        raise ValueError(f"Wrong or missing scheme metadata for {code}.")
    name = meta["scheme_name"]
    observations = []
    for record in result.get("data", []):
        day = datetime.strptime(record["date"], "%d-%m-%Y").date().isoformat()
        observations.append((day, str(record.get("nav", ""))))
    if not observations:
        raise ValueError(f"No history for {code}")
    return name, sorted(observations)


def fetch_all(root=BASE):
    """Save five task CSVs and one separate walkthrough. The manifest is written last."""
    client = requests.Session()
    client.mount(
        "https://",
        HTTPAdapter(
            max_retries=Retry(
                total=3,
                backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["GET"],
            )
        ),
    )
    rows = []
    with tempfile.TemporaryDirectory(dir=root) as folder:
        staging = Path(folder)
        paths = []
        for code, label in {**TASK, **DEMO}.items():
            url = "https://api.mfapi.in/mf/" + code
            response = client.get(url, timeout=(8, 35))
            response.raise_for_status()
            name, items = parse(code, response.json())
            agrees = all(word in name.lower() for word in CHECKED[code])
            review = (
                "REVIEW: metadata changed"
                if not agrees
                else (
                    "REVIEW: same family, different plan"
                    if code == "118632"
                    else "REVIEW: PDF name differs"
                )
            )
            relative = (
                "data/raw/live_by_code/" if code in TASK else "practice/source_demo/"
            ) + f"nav_{code}.csv"
            temp_file = staging / f"nav_{code}.csv"
            with temp_file.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["amfi_code", "date", "nav", "scheme_name"])
                writer.writerows((code, day, nav, name) for day, nav in items)
            paths.append((temp_file, root / relative))
            days = [d for d, v in items]
            bad = 0
            for _, v in items:
                try:
                    bad += int(not math.isfinite(float(v)) or float(v) <= 0)
                except ValueError:
                    bad += 1
            rows.append(
                dict(
                    code=code,
                    task="five" if code in TASK else "example",
                    brief_label=label,
                    source_name=name,
                    status=review,
                    source=url,
                    fetched_utc=datetime.now(timezone.utc).isoformat(
                        timespec="seconds"
                    ),
                    observations=len(items),
                    nonpositive_or_invalid=bad,
                    extra_dates=len(days) - len(set(days)),
                    first=items[0][0],
                    last=items[-1][0],
                    file=relative,
                    sha256=hashlib.sha256(temp_file.read_bytes()).hexdigest(),
                )
            )
            print(code, name, len(items), items[-1][0], review)
        manifest = staging / "nav_manifest.csv"
        with manifest.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        for source, dest in paths + [(manifest, root / "nav_manifest.csv")]:
            dest.parent.mkdir(parents=True, exist_ok=True)
            source.replace(dest)


if __name__ == "__main__":
    fetch_all()
