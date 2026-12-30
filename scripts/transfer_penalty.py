"""Measure what it costs to use another region's pattern count.

Research question 2 asks whether settings tuned for one sea hold in another.
`experiment_transfer.py` answers a nearby but different question: it lets each
region find its own optimum and compares the results. That shows the optima
differ. It does not show what transferring one costs.

This script measures the cost. For each region it computes the cross-validation
error at every pattern count from 1 to --max-modes, with early stopping turned
off so the whole curve exists. The penalty for using region A's setting in
region B is then read straight off region B's curve:

    penalty = error_B(k_A) / error_B(k_B) - 1

where k_A is region A's own optimum.

    python scripts/transfer_penalty.py
    python scripts/transfer_penalty.py --max-modes 50 --days 365
"""

import argparse
import csv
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
DEFAULT_REGIONS = ["german_bight", "atlantic_control", "atlantic_lat_matched"]


def grid_shape(path):
    with xr.open_dataset(path) as ds:
        return ds.sizes["latitude"], ds.sizes["longitude"]


def curve_for(path, variable, days, max_modes, seed, crop):
    matrix, _ = load(path, variable, crop=crop)
    if days is not None:
        matrix = matrix[:, :days]

    rng = np.random.default_rng(seed)
    cv_mask = make_cloud_mask(matrix, CV_FRACTION, rng, 3, 7)

    started = time.perf_counter()
    # patience high enough that the search never stops early, so the curve
    # covers every pattern count and any region's optimum can be read off it.
    result = dineof(matrix, cv_mask=cv_mask, max_modes=max_modes,
                    patience=max_modes + 1)
    elapsed = time.perf_counter() - started
    return matrix.shape[0], result["cv_errors"], elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variable", default="CHL")
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--regions", nargs="+", default=DEFAULT_REGIONS)
    parser.add_argument("--reference", default="german_bight",
                        help="region whose pixel count the others match")
    parser.add_argument("--max-modes", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path,
                        default=Path("results/transfer_penalty.csv"))
    args = parser.parse_args()

    ordered = sorted(args.regions, key=lambda r: r != args.reference)
    target, curves, pixels = None, {}, {}

    for region in ordered:
        path = REGIONS[region]
        crop = None
        if region != args.reference:
            crop = choose_crop(target, *grid_shape(path))
        n_px, errors, elapsed = curve_for(path, args.variable, args.days,
                                          args.max_modes, args.seed, crop)
        if region == args.reference:
            target = n_px
        curves[region] = errors
        pixels[region] = n_px
        best = int(np.argmin(errors)) + 1
        print(f"{region:22s} {n_px:5d} px  optimum {best:3d} patterns  "
              f"error {min(errors):.5f}  {elapsed:6.1f} s", flush=True)

    optimum = {r: int(np.argmin(c)) + 1 for r, c in curves.items()}

    print("\nCost of using another region's pattern count")
    print(f"  {'applied to':22s} {'its own':>9s} {'borrowed':>9s} "
          f"{'penalty':>9s}  setting borrowed from")
    rows = []
    for target_region, errors in curves.items():
        own_k = optimum[target_region]
        own_err = errors[own_k - 1]
        for source_region, source_k in optimum.items():
            if source_region == target_region:
                continue
            if source_k > len(errors):
                print(f"  {target_region:22s} curve stops at {len(errors)}, "
                      f"cannot evaluate {source_k}. Raise --max-modes")
                continue
            borrowed = errors[source_k - 1]
            penalty = borrowed / own_err - 1
            print(f"  {target_region:22s} {own_err:9.5f} {borrowed:9.5f} "
                  f"{penalty:+8.1%}  {source_region} (k={source_k})")
            rows.append({"applied_to": target_region,
                         "borrowed_from": source_region,
                         "variable": args.variable, "days": args.days,
                         "own_k": own_k, "borrowed_k": source_k,
                         "own_error": round(own_err, 5),
                         "borrowed_error": round(borrowed, 5),
                         "penalty_fraction": round(penalty, 5)})

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, ["applied_to", "borrowed_from",
                                         "variable", "days", "own_k",
                                         "borrowed_k", "own_error",
                                         "borrowed_error", "penalty_fraction"])
        writer.writeheader()
        writer.writerows(rows)

    curve_path = args.out.with_name(args.out.stem + "_curves.csv")
    with curve_path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["region", "variable", "days", "pixels", "modes",
                         "cv_rmsle"])
        for region, errors in curves.items():
            for k, err in enumerate(errors, start=1):
                writer.writerow([region, args.variable, args.days,
                                 pixels[region], k, round(err, 6)])

    print(f"\nwritten to {args.out} and {curve_path}")


if __name__ == "__main__":
    main()
