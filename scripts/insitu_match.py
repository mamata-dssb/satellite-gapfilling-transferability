"""Compare the reconstruction against in-situ chlorophyll at Helgoland.

Every other error figure in this project is cross-validation, where the method
scores itself on satellite data it hid from itself. This is the only comparison
against an independent measurement.

Results are reported in two groups:

  observed  days the satellite saw the station. This measures the satellite
            product against the water, not the gap filling.
  filled    days the satellite saw nothing, so the value is entirely
            reconstructed. This is the only test of the gap filling itself.

    python scripts/insitu_match.py
    python scripts/insitu_match.py --days 365 --window 1

Read docs/claims.md C18 before quoting any number from this. The in-situ
sensor depth is undocumented, the measurement is fluorescence rather than
extraction, and the published values are partly imputed by the data provider.
This is a consistency check, not a validation.
"""

import argparse
import csv
import glob
from collections import defaultdict
from pathlib import Path

import numpy as np

from dineof import dineof, make_cloud_mask
from preprocess import load

CV_FRACTION = 0.03
# N 54 11.594 / E 007 52.762 from the MarGate metadata PDF.
STATION_LAT = 54 + 11.594 / 60
STATION_LON = 7 + 52.762 / 60
CHL_COLUMN = "Chl a [µg/l]"
CONF_COLUMN = "Chl a conf [±]"


def read_insitu(folder, max_relative_conf=None):
    """Daily mean in-situ chlorophyll, keyed by date string.

    max_relative_conf drops hourly values whose stated confidence exceeds that
    fraction of the value. Values with a confidence of exactly zero are dropped
    with it, because zero means the provider had only one sensor and computed
    no confidence, not that the value is exact.
    """
    daily = defaultdict(list)
    kept = dropped = 0

    for path in sorted(glob.glob(str(Path(folder) / "*.tab"))):
        with open(path, encoding="utf-8", errors="replace") as handle:
            lines = handle.read().splitlines()
        start = next(i for i, line in enumerate(lines)
                     if line.strip() == "*/") + 1
        header = lines[start].split("\t")
        if CHL_COLUMN not in header:
            continue
        ci = header.index(CHL_COLUMN)
        ki = header.index(CONF_COLUMN) if CONF_COLUMN in header else None

        for line in lines[start + 1:]:
            parts = line.split("\t")
            if len(parts) <= ci or not parts[ci].strip():
                continue
            try:
                value = float(parts[ci])
            except ValueError:
                continue
            if value <= 0:
                continue

            if max_relative_conf is not None:
                if ki is None or len(parts) <= ki or not parts[ki].strip():
                    dropped += 1
                    continue
                try:
                    conf = float(parts[ki])
                except ValueError:
                    dropped += 1
                    continue
                if conf <= 0 or conf / value > max_relative_conf:
                    dropped += 1
                    continue

            kept += 1
            daily[parts[0][:10]].append(value)

    print(f"in-situ hourly values kept {kept}, dropped {dropped}")
    return {day: float(np.mean(values)) for day, values in daily.items()}


def station_rows(meta, window):
    """Row indices of the kept pixels within `window` cells of the station."""
    lat_name, lon_name = meta["space_dims"]
    lat = np.asarray(meta["coords"][lat_name], dtype=float)
    lon = np.asarray(meta["coords"][lon_name], dtype=float)
    i = int(np.argmin(np.abs(lat - STATION_LAT)))
    j = int(np.argmin(np.abs(lon - STATION_LON)))
    print(f"station {STATION_LAT:.4f} N {STATION_LON:.4f} E "
          f"falls on grid cell {lat[i]:.4f} N {lon[j]:.4f} E")

    n_lon = len(lon)
    row_of = {flat: r for r, flat in enumerate(np.where(meta["kept"])[0])}

    rows, skipped = [], 0
    for di in range(-window, window + 1):
        for dj in range(-window, window + 1):
            a, b = i + di, j + dj
            if not (0 <= a < len(lat) and 0 <= b < n_lon):
                continue
            flat = a * n_lon + b
            if flat in row_of:
                rows.append(row_of[flat])
            else:
                skipped += 1

    if skipped:
        print(f"{skipped} of {(2 * window + 1) ** 2} cells in the window are "
              f"always missing, which near Helgoland is the island itself")
    if not rows:
        raise SystemExit("every cell at the station is always missing, "
                         "try a larger --window")
    print(f"using {len(rows)} grid cells")
    return rows


def compare(label, satellite, insitu):
    """Both arrays are log10 chlorophyll."""
    if len(satellite) < 3:
        print(f"  {label:9s} only {len(satellite)} days, too few to report")
        return None
    difference = satellite - insitu
    if satellite.std() == 0 or insitu.std() == 0:
        print(f"  {label:9s} n={len(satellite):4d}  one series is constant, "
              f"correlation undefined")
        return None
    r = float(np.corrcoef(satellite, insitu)[0, 1])
    print(f"  {label:9s} n={len(satellite):4d}  "
          f"r={r:+.3f}  "
          f"bias={np.median(difference):+.3f}  "
          f"rms={np.sqrt(np.mean(difference ** 2)):.3f} log10 units")
    return {"group": label, "days": len(satellite), "r": round(r, 4),
            "median_bias_log10": round(float(np.median(difference)), 4),
            "rms_log10": round(float(np.sqrt(np.mean(difference ** 2))), 4)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--satellite", type=Path,
                        default=Path("data/pft_german_bight.nc"))
    parser.add_argument("--insitu", type=Path, default=Path("data/insitu"))
    parser.add_argument("--variable", default="CHL")
    parser.add_argument("--days", type=int, default=None)
    parser.add_argument("--window", type=int, default=0,
                        help="half width in grid cells around the station")
    parser.add_argument("--max-relative-conf", type=float, default=None,
                        help="drop in-situ values whose confidence exceeds "
                             "this fraction of the value, e.g. 0.2")
    parser.add_argument("--max-modes", type=int, default=80)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path,
                        default=Path("results/insitu_match.csv"))
    args = parser.parse_args()

    insitu = read_insitu(args.insitu, args.max_relative_conf)
    print(f"in-situ days available {len(insitu)}")

    matrix, meta = load(args.satellite, args.variable)
    times = np.asarray(meta["time"])
    if args.days is not None and args.days < matrix.shape[1]:
        matrix = matrix[:, :args.days]
        times = times[:args.days]

    rows = station_rows(meta, args.window)

    rng = np.random.default_rng(args.seed)
    cv_mask = make_cloud_mask(matrix, CV_FRACTION, rng, 3, 7)
    result = dineof(matrix, cv_mask=cv_mask, max_modes=args.max_modes)
    if result["n_modes"] == args.max_modes:
        print("WARNING: the mode ceiling was reached, raise --max-modes")
    print(f"reconstruction used {result['n_modes']} patterns, "
          f"cross-validation rmsle {result['cv_rmse']:.4f}")

    observed = ~np.isnan(matrix[rows])
    filled_log = result["filled"][rows]
    dates = [str(t)[:10] for t in times]

    groups = {"observed": ([], []), "filled": ([], []), "all": ([], [])}
    for k, date in enumerate(dates):
        if date not in insitu:
            continue
        seen = observed[:, k]
        if seen.any():
            # Average only the cells the satellite actually saw. On a filled
            # day there are none, so the reconstruction is used instead.
            satellite_value = float(np.mean(matrix[rows, k][seen]))
            group = "observed"
        else:
            satellite_value = float(np.mean(filled_log[:, k]))
            group = "filled"
        reference = float(np.log10(insitu[date]))
        groups[group][0].append(satellite_value)
        groups[group][1].append(reference)
        groups["all"][0].append(satellite_value)
        groups["all"][1].append(reference)

    print("\nagreement with in-situ, log10 chlorophyll")
    out = []
    for name in ("observed", "filled", "all"):
        sat, ref = groups[name]
        row = compare(name, np.asarray(sat), np.asarray(ref))
        if row:
            row["variable"] = args.variable
            row["window"] = args.window
            row["record_days"] = matrix.shape[1]
            out.append(row)

    print("\n'filled' is the only group that tests the gap filling. "
          "'observed' measures the satellite product itself.")
    print("Read docs/claims.md C18 before quoting any of this.")

    if out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        columns = ["variable", "record_days", "window", "group", "days",
                   "r", "median_bias_log10", "rms_log10"]
        write_header = not args.out.exists()
        with args.out.open("a", newline="") as handle:
            writer = csv.DictWriter(handle, columns)
            if write_header:
                writer.writeheader()
            writer.writerows(out)
        print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()
