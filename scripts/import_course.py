"""Import only the ten assigned CSVs after matching their exact SHA-256 checksums."""

import argparse, hashlib, json
from pathlib import Path
from zipfile import ZipFile


def load(path):
    target = Path(__file__).resolve().parents[1] / "data/raw"
    expected = json.loads((target / "manifest.json").read_text(encoding="utf8"))
    files = {}
    with ZipFile(path) as z:
        for name, entry in expected.items():
            good = [
                m
                for m in z.infolist()
                if m.filename.endswith(name) and m.file_size <= 10_000_000
            ]
            if len(good) != 1:
                raise ValueError(f"Expected exactly one match for {name}")
            raw = z.read(good[0])
            if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                raise ValueError(
                    f"This is a different assignment version for {name}. Check it before importing."
                )
            dest = target / name
            if dest.exists() and dest.read_bytes() != raw:
                raise ValueError(f"File already changed: {dest.name}")
            files[dest] = raw
    for dest, raw in files.items():
        if not dest.exists():
            dest.write_bytes(raw)
    print(f"{len(files)} assigned files verified.")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("archive")
    load(args.parse_args().archive)
