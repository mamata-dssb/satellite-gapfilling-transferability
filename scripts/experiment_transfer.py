"""Research question 2: does the reconstruction behave the same in both regions.

Runs every variable in both regions over the same record length and writes one
row per run to a CSV. The two regions are the same size, so a difference in
result points at the water rather than at the amount of data.

    python scripts/experiment_transfer.py
    python scripts/experiment_transfer.py --days 365
"""

import argparse
import time
from pathlib import Path

import numpy as np

from dineof import dineof, make_cloud_mask
from preprocess import load

CV_FRACTION = 0.03
VARIABLES = ["CHL", "DIATO", "DINO", "HAPTO", "GREEN", "PROKAR"]
REGIONS = {"german_bight": "data/pft_german_bight.nc",
           "atlantic_control": "data/pft_atlantic_control.nc"}

COLUMNS = ["region", "variable", "days", "pixels", "observed_fraction",
           "cv_cells", "modes", "cv_rmsle", "seconds"]


def run_one(path, region, variable, days, max_modes, seed):
    matrix, _ = load(path, variable)
    if days is not None:
        matrix = matrix[:, :days]

    rng = np.random.default_rng(seed)
    cv_mask = make_cloud_mask(matrix, CV_FRACTION, rng, 3, 7)
    if not cv_mask.any():
        return None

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
        "cv_rmsle": round(float(result["cv_rmse"]), 5),
        "seconds": round(elapsed, 1),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variables", nargs="+", default=VARIABLES)
    parser.add_argument("--regions", nargs="+", default=list(REGIONS))
    parser.add_argument("--days", type=int, default=None,
                        help="limit the record length, default is the whole record")
    parser.add_argument("--max-modes", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("results/transfer.csv"))
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_header = not args.out.exists()

    with args.out.open("a") as handle:
        if write_header:
            handle.write(",".join(COLUMNS) + "\n")

        for variable in args.variables:
            for region in args.regions:
                row = run_one(REGIONS[region], region, variable,
                              args.days, args.max_modes, args.seed)
                if row is None:
                    print(f"{region:17s} {variable:7s} skipped, nothing to hold out",
                          flush=True)
                    continue
                handle.write(",".join(str(row[c]) for c in COLUMNS) + "\n")
                handle.flush()
                print(f"{region:17s} {variable:7s} {row['days']:5d} d  "
                      f"observed {row['observed_fraction']:.1%}  "
                      f"modes {row['modes']:3d}  rmsle {row['cv_rmsle']:.4f}  "
                      f"{row['seconds']:6.1f} s", flush=True)

    print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()
