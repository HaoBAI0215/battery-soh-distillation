"""Recompute KIT paired errors and screening counts with the Python standard library."""
from collections import defaultdict
from pathlib import Path
from statistics import mean
from zipfile import ZipFile
import csv
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parent


def check(condition, message):
    if not condition:
        raise ValueError(message)


def by_cell(rows, score):
    cells = defaultdict(list)
    for row in rows:
        cells[row["cell"]].append(score(row))
    return {key: mean(values) for key, values in cells.items()}


def change(rows, baseline, augmented):
    return by_cell(rows, lambda r: abs(r[augmented] - r["soh"]) - abs(r[baseline] - r["soh"]))


def main():
    for line in (ROOT / "SHA256SUMS.txt").read_text("utf8").splitlines():
        digest, name = line.split("  ", 1)
        check(Path(name).name == name, "Unexpected file path")
        with (ROOT / name).open("rb") as f:
            check(hashlib.file_digest(f, "sha256").hexdigest() == digest, f"Changed file: {name}")
    with ZipFile(ROOT / "analysis.zip") as archive:
        check(archive.testzip() is None, "Archive is damaged")
        base = "V10/02_实验/results/"
        folds = json.loads(archive.read(base + "splits.json"))
        records = [json.loads(x) for x in archive.read(base + "predictions.jsonl").splitlines()]
    check(len(records) == len({(r["cell"], r["visit"]) for r in records}) == 2596, "Visit keys")
    check(sorted(f["temp"] for f in folds) == [0, 10, 25, 40], "Holdouts")
    reserved = {c for f in folds for c in f["labels"]}
    with (ROOT / "paired_mae.csv").open(encoding="utf8", newline="") as f:
        summary = {r["cohort"]: r for r in csv.DictReader(f)}
    for group, name in [("test", "cycle"), ("profile", "profile")]:
        ids = {c: f["temp"] for f in folds for c in f[group]}
        rows = [r for r in records if r["paired"] and r["cell"] in ids]
        check(len(reserved) == 48 and reserved.isdisjoint(ids), "Calibration overlap")
        check(all(r["temp"] == ids[r["cell"]] for r in rows), "Fold assignment")
        expected = summary[name]
        check(len(rows) == int(expected["paired_visits"]), name)
        check(len(ids) == int(expected["cells"]) == len({r["cell"] for r in rows}), name)
        for col, base, augmented in [("diagnostic_delta_pp", "PairET", "Fusion"),
                                     ("student_delta_pp", "PulseKD", "Uniform")]:
            delta = change(rows, base, augmented)
            value = mean(mean(v for c, v in delta.items() if ids[c] == f["temp"]) for f in folds)
            check(math.isclose(value, float(expected[col]), abs_tol=1e-9), col)
            print(f"KIT {name}: {col} = {value:+.6f}")
        if group == "profile":
            driving = rows
    for t in (10, 25):
        part = [r for r in driving if r["temp"] == t]
        d = change(part, "PairET", "Fusion")
        s = change(part, "PulseKD", "Uniform")
        reversals = sum(d[c] < 0 < s[c] for c in d)
        check(len(d) == 9 and reversals == {10: 9, 25: 2}[t], "Driving cell reversals")
        print(f"{t} C: {reversals}/9 reversals")
    with (ROOT / "alert_rates.csv").open(encoding="utf8", newline="") as f:
        rates = [r for r in csv.DictReader(f) if r["kind"] == "3" and r["temp"] == "all"
                 and r["model"] in ("PulseKD", "Uniform")]
    check(len(rates) == 8, "Missing driving rate rows")
    for row in rates:
        threshold, model = int(row["threshold"]), row["model"]
        miss = row["endpoint"] == "miss"
        eligible = [r for r in driving if (r["soh"] <= threshold) == miss]
        def wrong(r):
            return (r[model] > threshold) == miss
        errors = sum(map(wrong, eligible))
        per_cell = by_cell(eligible, wrong)
        check((len(eligible), len(per_cell), errors) ==
              tuple(int(row[key]) for key in ("n", "cells", "errors")), row)
        check(math.isclose(mean(per_cell.values()) * 100, float(row["rate"]), abs_tol=1e-8), row)
        print(f"{threshold}% {model} {row['endpoint']}: {errors}/{len(eligible)} visits")
    extra = [r for r in driving if r["soh"] <= 80 and r["PulseKD"] <= 80 < r["Uniform"]]
    check(len(extra) == 27 and sum(r["temp"] == 40 for r in extra) == 23, "Additional misses")
    print("Verified: 23 of 27 additional misses at 80% occurred in the 40 C group.")


if __name__ == "__main__":
    main()
