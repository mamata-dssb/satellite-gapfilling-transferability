"""Research question 2: does the reconstruction behave the same in both regions.

Runs every variable in both regions over the same record length and writes one
row per run to a CSV.

Both boxes are 4 by 3 degrees, but a third of the German Bight box is land and
the Atlantic has none, so the Atlantic yields far more usable pixels. Since
DINEOF works by finding shared patterns, more pixels is an advantage unrelated
to the water. --match-pixels crops the other regions to the reference region's
usable pixel count so the comparison isolates the water.

    python scripts/experiment_transfer.py --days 365 --match-pixels
    python scripts/experiment_transfer.py --days 365 --match-pixels --stacked

The 2 per cent day rule is off by default here. Each region loses a different
set of days to it, which would leave the two regions on different calendar
windows and reintroduce a difference that is not the water.
"""

import argparse
import time
from pathlib import Path

import numpy as np
import xarray as xr

from dineof import dineof, make_cloud_mask
from preprocess import choose_crop, load, load_stacked

CV_FRACTION = 0.03
VARIABLES = ["CHL", "DIATO", "DINO", "HAPTO", "GREEN", "PROKAR"]
REGIONS = {"german_bight": "data/pft_german_bight.nc",
           "atlantic_control": "data/pft_atlantic_control.nc",
           "atlantic_lat_matched": "data/pft_atlantic_lat_matched.nc"}

# The third region needs downloading before it can be used, so it is opt in
# with --regions rather than a silent change to what a bare run does.
DEFAULT_REGIONS = ["german_bight", "atlantic_control"]

COLUMNS = ["region", "mode", "variable", "days", "pixels", "crop",
           "observed_fraction", "cv_cells", "modes", "max_modes",
           "cv_rmsle", "seconds"]


def grid_shape(path):
    with xr.open_dataset(path) as ds:
        return ds.sizes["latitude"], ds.sizes["longitude"]


def crop_label(crop):
    return "none" if crop is None else f"{crop[0]}x{crop[1]}"


def run_single(path, region, variable, days, max_modes, seed, crop, coverage):
    matrix, _ = load(path, variable, min_day_coverage=coverage, crop=crop)
    if days is not None:
        matrix = matrix[:, :days]

    rng = np.random.default_rng(seed)
    cv_mask = make_cloud_mask(matrix, CV_FRACTION, rng, 3, 7)
    if not cv_mask.any():
        return []

    started = time.perf_counter()
    result = dineof(matrix, cv_mask=cv_mask, max_modes=max_modes)
    elapsed = time.perf_counter() - started

    return [{
        "region": region,
        "mode": "single",
        "variable": variable,
        "days": matrix.shape[1],
        "pixels": matrix.shape[0],
        "crop": crop_label(crop),
        "observed_fraction": round(float((~np.isnan(matrix)).mean()), 4),
        "cv_cells": int(cv_mask.sum()),
        "modes": result["n_modes"],
        "max_modes": max_modes,
        "cv_rmsle": round(float(result["cv_rmse"]), 5),
        "seconds": round(elapsed, 1),
    }]


def run_stacked(path, region, variables, days, max_modes, seed, crop, coverage,
                normalise=False):
    """Reconstruct all variables together and score each one separately.

    Without normalise, each variable is only centred, so whichever varies most
    dominates the leading patterns. With normalise, each is divided by its own
    standard deviation first. Errors are multiplied back by that scale before
    being reported, so both variants stay in the same log units as the single
    variable runs and all three can be compared directly.
    """
    stacked, meta = load_stacked(path, variables, min_day_coverage=coverage,
                                 normalise=normalise, crop=crop)
    if days is not None:
        stacked = stacked[:, :days]

    rng = np.random.default_rng(seed)
    cv_mask = np.zeros(stacked.shape, dtype=bool)
    start = 0
    for size in meta["sizes"]:
        block = stacked[start:start + size]
        cv_mask[start:start + size] = make_cloud_mask(block, CV_FRACTION, rng, 3, 7)
        start += size

    if not cv_mask.any():
        return []

    started = time.perf_counter()
    result = dineof(stacked, cv_mask=cv_mask, max_modes=max_modes)
    elapsed = time.perf_counter() - started
    filled = result["filled"]

    rows = []
    start = 0
    label = "stacked_norm" if normalise else "stacked"
    for variable, size, scale in zip(meta["variables"], meta["sizes"],
                                     meta["scales"]):
        sl = slice(start, start + size)
        block_cv = cv_mask[sl]
        start += size
        if not block_cv.any():
            continue
        error = np.sqrt(np.mean((filled[sl][block_cv] - stacked[sl][block_cv]) ** 2))
        error *= scale
        rows.append({
            "region": region,
            "mode": label,
            "variable": variable,
            "days": stacked.shape[1],
            "pixels": size,
            "crop": crop_label(crop),
            "observed_fraction": round(float((~np.isnan(stacked[sl])).mean()), 4),
            "cv_cells": int(block_cv.sum()),
            "modes": result["n_modes"],
            "max_modes": max_modes,
            "cv_rmsle": round(float(error), 5),
            "seconds": round(elapsed, 1),
        })
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variables", nargs="+", default=VARIABLES)
    parser.add_argument("--regions", nargs="+", default=DEFAULT_REGIONS)
    parser.add_argument("--days", type=int, default=None,
                        help="limit the record length, default is the whole record")
    parser.add_argument("--stacked", action="store_true",
                        help="reconstruct all variables together in one matrix")
    parser.add_argument("--normalise", action="store_true",
                        help="with --stacked, divide each variable by its own "
                             "standard deviation before stacking")
    parser.add_argument("--match-pixels", action="store_true",
                        help="crop other regions to the reference region's pixel count")
    parser.add_argument("--reference", default="german_bight",
                        help="region whose pixel count the others are matched to")
    parser.add_argument("--min-day-coverage", type=float, default=0.0,
                        help="drop days below this coverage, see the note above")
    parser.add_argument("--max-modes", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("results/transfer.csv"))
    args = parser.parse_args()

    if args.match_pixels and args.reference not in args.regions:
        raise SystemExit(f"reference {args.reference} is not in --regions")

    ordered = sorted(args.regions, key=lambda r: r != args.reference)
    targets = {}

    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_header = not args.out.exists()

    with args.out.open("a") as handle:
        if write_header:
            handle.write(",".join(COLUMNS) + "\n")

        for region in ordered:
            path = REGIONS[region]
            is_reference = region == args.reference

            if args.stacked:
                crop = None
                if args.match_pixels and not is_reference:
                    crop = choose_crop(targets["__block__"], *grid_shape(path))
                batches = [run_stacked(path, region, args.variables, args.days,
                                       args.max_modes, args.seed, crop,
                                       args.min_day_coverage, args.normalise)]
                if is_reference and batches[0]:
                    # One grid crop covers every variable, so the target is a
                    # single block rather than the whole stacked matrix.
                    targets["__block__"] = batches[0][0]["pixels"]
            else:
                batches = []
                for variable in args.variables:
                    crop = None
                    if args.match_pixels and not is_reference:
                        crop = choose_crop(targets[variable], *grid_shape(path))
                    rows = run_single(path, region, variable, args.days,
                                      args.max_modes, args.seed, crop,
                                      args.min_day_coverage)
                    if is_reference and rows:
                        targets[variable] = rows[0]["pixels"]
                    batches.append(rows)

            for rows in batches:
                if not rows:
                    print(f"{region:17s} skipped, nothing to hold out", flush=True)
                    continue
                for row in rows:
                    handle.write(",".join(str(row[c]) for c in COLUMNS) + "\n")
                    handle.flush()
                    ceiling = "  CEILING HIT, raise --max-modes" \
                        if row["modes"] == row["max_modes"] else ""
                    print(f"{region:17s} {row['mode']:7s} {row['variable']:7s} "
                          f"{row['days']:5d} d  {row['pixels']:6d} px  "
                          f"crop {row['crop']:>7s}  "
                          f"observed {row['observed_fraction']:.1%}  "
                          f"modes {row['modes']:3d}/{row['max_modes']:3d}  "
                          f"rmsle {row['cv_rmsle']:.4f}  "
                          f"{row['seconds']:6.1f} s{ceiling}", flush=True)

    print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()
