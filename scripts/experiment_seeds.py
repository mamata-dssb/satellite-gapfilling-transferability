"""Repeat the same reconstruction over many random cross-validation masks.

Every result elsewhere in this project comes from a single mask, drawn with
seed 42. One mask could be unrepresentative, so nothing measured that way
carries an uncertainty. This script repeats the run over several seeds so the
spread can be reported.

The matrix is loaded once per region and reused for every seed, so only the
mask and the reconstruction are repeated.

    python scripts/experiment_seeds.py --seeds 10 --match-pixels
    python scripts/experiment_seeds.py --variable DIATO --days 180 --seeds 5
"""

import argparse
import time
from pathlib import Path

import numpy as np
import xarray as xr

from dineof import dineof, make_cloud_mask
from preprocess import choose_crop, load

CV_FRACTION = 0.03
REGIONS = {"german_bight": "data/pft_german_bight.nc",
           "atlantic_control": "data/pft_atlantic_control.nc",
           "atlantic_lat_matched": "data/pft_atlantic_lat_matched.nc"}

# The third region needs downloading before it can be used, so it is opt in
# with --regions rather than a silent change to what a bare run does.
DEFAULT_REGIONS = ["german_bight", "atlantic_control"]

COLUMNS = ["region", "variable", "days", "pixels", "crop", "seed",
           "observed_fraction", "cv_cells", "modes", "max_modes",
           "cv_rmsle", "seconds"]


def grid_shape(path):
    with xr.open_dataset(path) as ds:
        return ds.sizes["latitude"], ds.sizes["longitude"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variable", default="CHL")
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--seeds", type=int, default=10,
                        help="number of masks per region, seeds are 0 to n-1")
    parser.add_argument("--regions", nargs="+", default=DEFAULT_REGIONS)
    parser.add_argument("--match-pixels", action="store_true",
                        help="crop other regions to the reference pixel count")
    parser.add_argument("--reference", default="german_bight")
    parser.add_argument("--max-modes", type=int, default=80)
    parser.add_argument("--out", type=Path, default=Path("results/seeds.csv"))
    args = parser.parse_args()

    if args.match_pixels and args.reference not in args.regions:
        raise SystemExit(f"reference {args.reference} is not in --regions")

    ordered = sorted(args.regions, key=lambda r: r != args.reference)
    target = None

    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_header = not args.out.exists()

    with args.out.open("a") as handle:
        if write_header:
            handle.write(",".join(COLUMNS) + "\n")

        for region in ordered:
            path = REGIONS[region]
            crop = None
            if args.match_pixels and region != args.reference:
                crop = choose_crop(target, *grid_shape(path))

            matrix, _ = load(path, args.variable, crop=crop)
            matrix = matrix[:, :args.days]
            if region == args.reference:
                target = matrix.shape[0]

            label = "none" if crop is None else f"{crop[0]}x{crop[1]}"
            observed = round(float((~np.isnan(matrix)).mean()), 4)

            for seed in range(args.seeds):
                rng = np.random.default_rng(seed)
                cv_mask = make_cloud_mask(matrix, CV_FRACTION, rng, 3, 7)
                if not cv_mask.any():
                    print(f"{region} seed {seed}: nothing to hold out", flush=True)
                    continue

                started = time.perf_counter()
                result = dineof(matrix, cv_mask=cv_mask, max_modes=args.max_modes)
                elapsed = time.perf_counter() - started

                row = {
                    "region": region,
                    "variable": args.variable,
                    "days": matrix.shape[1],
                    "pixels": matrix.shape[0],
                    "crop": label,
                    "seed": seed,
                    "observed_fraction": observed,
                    "cv_cells": int(cv_mask.sum()),
                    "modes": result["n_modes"],
                    "max_modes": args.max_modes,
                    "cv_rmsle": round(float(result["cv_rmse"]), 5),
                    "seconds": round(elapsed, 1),
                }
                handle.write(",".join(str(row[c]) for c in COLUMNS) + "\n")
                handle.flush()

                ceiling = "  CEILING HIT, raise --max-modes" \
                    if row["modes"] == row["max_modes"] else ""
                print(f"{region:17s} seed {seed:2d}  {row['pixels']:6d} px  "
                      f"modes {row['modes']:3d}/{row['max_modes']:3d}  "
                      f"rmsle {row['cv_rmsle']:.4f}  "
                      f"{row['seconds']:6.1f} s{ceiling}", flush=True)

    print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()
