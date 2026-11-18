"""Research question 3: how does reconstruction quality respond as the record shortens.

Runs the same reconstruction on increasing lengths of the record and writes one
row per run to a CSV.

    python scripts/experiment_record_length.py
    python scripts/experiment_record_length.py --variable DIATO --days 90 365
"""

import argparse
import time
from pathlib import Path

import numpy as np

from dineof import dineof, make_cloud_mask
from preprocess import load

CV_FRACTION = 0.03
DEFAULT_DAYS = [90, 180, 365, 730, 1096]
REGIONS = {"german_bight": "data/pft_german_bight.nc",
           "atlantic_control": "data/pft_atlantic_control.nc",
           "atlantic_lat_matched": "data/pft_atlantic_lat_matched.nc"}

# The third region needs downloading before it can be used, so it is opt in
# with --regions rather than a silent change to what a bare run does.
DEFAULT_REGIONS = ["german_bight", "atlantic_control"]

COLUMNS = ["region", "variable", "days", "pixels", "observed_fraction",
           "cv_cells", "modes", "max_modes", "cv_rmsle", "seconds"]


def run_one(path, region, variable, days, max_modes, seed):
    matrix, _ = load(path, variable)
    matrix = matrix[:, :days]

    rng = np.random.default_rng(seed)
    cv_mask = make_cloud_mask(matrix, CV_FRACTION, rng, 3, 7)
    if not cv_mask.any():
        raise ValueError(f"{region} {variable} {days}d: nothing could be held out")

    started = time.perf_counter()
    result = dineof(matrix, cv_mask=cv_mask, max_modes=max_modes)
    elapsed = time.perf_counter() - started

    return {
        "region": region,
        "variable": variable,
        "days": matrix.shape[1],
        "pixels": matrix.shape[0],
        "observed_fraction": round(float((~np.isnan(matrix)).mean()), 4),
        "cv_cells": int(cv_mask.sum()),
        "modes": result["n_modes"],
        "max_modes": max_modes,
        "cv_rmsle": round(float(result["cv_rmse"]), 5),
        "seconds": round(elapsed, 1),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variable", default="CHL")
    parser.add_argument("--days", type=int, nargs="+", default=DEFAULT_DAYS)
    parser.add_argument("--regions", nargs="+", default=DEFAULT_REGIONS)
    parser.add_argument("--max-modes", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("results/record_length.csv"))
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_header = not args.out.exists()

    with args.out.open("a") as handle:
        if write_header:
            handle.write(",".join(COLUMNS) + "\n")

        for region in args.regions:
            for days in args.days:
                row = run_one(REGIONS[region], region, args.variable,
                              days, args.max_modes, args.seed)
                handle.write(",".join(str(row[c]) for c in COLUMNS) + "\n")
                handle.flush()
                ceiling = " CEILING HIT, rerun with a higher --max-modes" \
                    if row["modes"] == row["max_modes"] else ""
                print(f"{region:17s} {args.variable:7s} {row['days']:5d} d  "
                      f"modes {row['modes']:3d}/{row['max_modes']:3d}  "
                      f"rmsle {row['cv_rmsle']:.4f}  "
                      f"{row['seconds']:6.1f} s{ceiling}", flush=True)

    print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()
