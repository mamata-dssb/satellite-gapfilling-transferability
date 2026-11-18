"""Break the reconstruction error down by month and by distance from the coast.

Both are proposal items. A single error number says the reconstruction is good
or bad on average. These say where and when it fails, which is what turns a
number into an explanation.

Distance from the coast is measured from the pixels that are missing on every
day, which in the German Bight is land. The open ocean regions have no such
pixels, so for them only the monthly breakdown is produced.

    python scripts/error_breakdown.py
    python scripts/error_breakdown.py --variable DIATO --days 1096
"""

import argparse
import time as timer
from collections import defaultdict
from pathlib import Path

import numpy as np

try:
    from scipy.ndimage import distance_transform_edt
except ImportError:
    raise SystemExit("scipy is needed for this script. Install it with:\n"
                     "    pip install scipy")

from dineof import dineof, make_cloud_mask
from preprocess import load

CV_FRACTION = 0.03
REGIONS = {"german_bight": "data/pft_german_bight.nc",
           "atlantic_control": "data/pft_atlantic_control.nc",
           "atlantic_lat_matched": "data/pft_atlantic_lat_matched.nc"}
DEFAULT_REGIONS = ["german_bight"]

COLUMNS = ["region", "variable", "days", "dimension", "bucket", "cells",
           "rmsle", "median_abs_error"]

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def cell_size_km(meta):
    """Grid spacing in km, accounting for longitude lines converging."""
    lat = np.asarray(meta["coords"][meta["space_dims"][0]], dtype=float)
    lon = np.asarray(meta["coords"][meta["space_dims"][1]], dtype=float)
    dlat = float(np.abs(np.diff(lat)).mean())
    dlon = float(np.abs(np.diff(lon)).mean())
    mean_lat = float(np.mean(lat))
    return dlat * 111.195, dlon * 111.195 * np.cos(np.radians(mean_lat))


def coast_distance_km(meta):
    """Distance from each kept pixel to the nearest always-missing pixel.

    Returns None when the region has no always-missing pixels, which means
    there is no coast inside the box to measure from.
    """
    kept_2d = meta["kept"].reshape(meta["space_shape"])
    if kept_2d.all():
        return None

    dy, dx = cell_size_km(meta)
    distance = distance_transform_edt(kept_2d, sampling=(dy, dx))
    return distance.reshape(-1)[meta["kept"]]


def summarise(errors, labels, order=None):
    """RMSLE and median absolute error per label."""
    grouped = defaultdict(list)
    for error, label in zip(errors, labels):
        grouped[label].append(error)

    keys = order if order is not None else sorted(grouped)
    out = []
    for key in keys:
        values = np.asarray(grouped.get(key, []), dtype=float)
        if values.size == 0:
            continue
        out.append((key, values.size,
                    float(np.sqrt(np.mean(values ** 2))),
                    float(np.median(np.abs(values)))))
    return out


def run(path, region, variable, days, max_modes, seed, edges):
    matrix, meta = load(path, variable)
    times = np.asarray(meta["time"])
    if days is not None and days < matrix.shape[1]:
        matrix = matrix[:, :days]
        times = times[:days]

    rng = np.random.default_rng(seed)
    cv_mask = make_cloud_mask(matrix, CV_FRACTION, rng, 3, 7)
    if not cv_mask.any():
        print(f"{region}: nothing could be held out, skipping")
        return []

    started = timer.perf_counter()
    result = dineof(matrix, cv_mask=cv_mask, max_modes=max_modes)
    elapsed = timer.perf_counter() - started

    rows_idx, cols_idx = np.where(cv_mask)
    errors = result["filled"][cv_mask] - matrix[cv_mask]

    ceiling = "  CEILING HIT" if result["n_modes"] == max_modes else ""
    print(f"{region} {variable} {matrix.shape[1]}d  "
          f"modes {result['n_modes']}/{max_modes}  "
          f"overall rmsle {result['cv_rmse']:.4f}  "
          f"{elapsed:.0f} s{ceiling}")

    out = []

    months = times[cols_idx].astype("datetime64[M]").astype(int) % 12 + 1
    print("\n  by month")
    print(f"  {'month':>6} {'cells':>8} {'rmsle':>9} {'median |err|':>13}")
    for month, cells, rmsle, median in summarise(errors, months,
                                                 order=range(1, 13)):
        print(f"  {MONTH_NAMES[month - 1]:>6} {cells:8d} {rmsle:9.4f} {median:13.4f}")
        out.append({"region": region, "variable": variable,
                    "days": matrix.shape[1], "dimension": "month",
                    "bucket": MONTH_NAMES[month - 1], "cells": cells,
                    "rmsle": round(rmsle, 5),
                    "median_abs_error": round(median, 5)})

    distance = coast_distance_km(meta)
    if distance is None:
        print("\n  no always-missing pixels in this region, "
              "so there is no coast to measure from")
        return out

    per_cell = distance[rows_idx]
    if edges is None:
        # Quantiles of the real distances, so every bin holds a comparable
        # number of cells. Fixed edges guessed in advance put most of the
        # region in one bucket and tell you nothing.
        cuts = np.quantile(per_cell, [0.0, 0.2, 0.4, 0.6, 0.8])
        edges = sorted({float(round(c)) for c in cuts})
    bounds = list(edges) + [np.inf]
    labels, order = [], []
    for low, high in zip(bounds[:-1], bounds[1:]):
        order.append(f"{low:g}+" if np.isinf(high) else f"{low:g}-{high:g}")
    for value in per_cell:
        for i, (low, high) in enumerate(zip(bounds[:-1], bounds[1:])):
            if low <= value < high:
                labels.append(order[i])
                break

    print("\n  by distance from the coast, km")
    print(f"  {'km':>9} {'cells':>8} {'rmsle':>9} {'median |err|':>13}")
    for bucket, cells, rmsle, median in summarise(errors, labels, order=order):
        print(f"  {bucket:>9} {cells:8d} {rmsle:9.4f} {median:13.4f}")
        out.append({"region": region, "variable": variable,
                    "days": matrix.shape[1], "dimension": "coast_km",
                    "bucket": bucket, "cells": cells,
                    "rmsle": round(rmsle, 5),
                    "median_abs_error": round(median, 5)})

    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regions", nargs="+", default=DEFAULT_REGIONS)
    parser.add_argument("--variable", default="CHL")
    parser.add_argument("--days", type=int, default=None)
    parser.add_argument("--max-modes", type=int, default=80)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--edges", type=float, nargs="+", default=None,
                        help="distance bin lower bounds in km, default is "
                             "quantiles of the actual distances")
    parser.add_argument("--out", type=Path,
                        default=Path("results/error_breakdown.csv"))
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_header = not args.out.exists()

    with args.out.open("a") as handle:
        if write_header:
            handle.write(",".join(COLUMNS) + "\n")
        for region in args.regions:
            rows = run(REGIONS[region], region, args.variable, args.days,
                       args.max_modes, args.seed, args.edges)
            for row in rows:
                handle.write(",".join(str(row[c]) for c in COLUMNS) + "\n")
            handle.flush()
            print()

    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
