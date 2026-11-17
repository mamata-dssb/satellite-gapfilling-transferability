"""Turn a Copernicus NetCDF file into the space by time matrix DINEOF needs.

    python scripts/preprocess.py data/test_german_bight.nc --inspect
    python scripts/preprocess.py data/test_german_bight.nc --variable CHL
"""

import argparse
from pathlib import Path

import numpy as np
import xarray as xr


def inspect(path):
    ds = xr.open_dataset(path)
    print(f"file     {path}")
    print(f"size     {Path(path).stat().st_size / 1e6:.1f} MB")
    print("\ndimensions")
    for name, size in ds.sizes.items():
        print(f"  {name:12s} {size}")

    print("\ncoordinates")
    for name in ds.coords:
        values = ds[name].values
        print(f"  {name:12s} {values.min()} to {values.max()}")

    print("\nvariables")
    for name in ds.data_vars:
        arr = ds[name]
        missing = float(np.isnan(arr.values).mean()) if arr.dtype.kind == "f" else float("nan")
        print(f"  {name:22s} {str(arr.dims):42s} missing {missing:6.1%}")

    ds.close()


def choose_crop(target, n_lat, n_lon):
    """Pick a centred sub grid whose pixel count is closest to target.

    Used to match one region's usable pixel count to another's. Ties are broken
    towards the shape of the full grid.
    """
    best_score, best = None, None
    for a in range(1, n_lat + 1):
        b = min(n_lon, max(1, int(round(target / a))))
        score = (abs(a * b - target), abs(b / a - n_lon / n_lat))
        if best_score is None or score < best_score:
            best_score, best = score, (a, b)
    return best


def load(path, variable="CHL", log_transform=True, min_day_coverage=0.0,
         crop=None):
    """Return a space by time matrix and the information needed to undo it.

    Rows are pixels, columns are days. Pixels that are missing on every day,
    which is land, are dropped. Values are log transformed by default because
    chlorophyll is log normally distributed.

    min_day_coverage drops days holding less than that fraction of observations,
    as the original study does at 0.02. Default 0.0 keeps every day.

    crop takes (n_lat, n_lon) and keeps only that centred block of the grid,
    which is how two regions are brought to the same pixel count.
    """
    ds = xr.open_dataset(path)
    if variable not in ds.data_vars:
        ds.close()
        raise KeyError(f"{variable} not in file. Available: {list(ds.data_vars)}")

    arr = ds[variable]
    dims = arr.dims
    if "time" not in dims:
        ds.close()
        raise ValueError(f"{variable} has no time dimension, dims are {dims}")

    space_dims = [d for d in dims if d != "time"]
    stacked = arr.transpose("time", *space_dims).values

    coords = {d: ds[d].values for d in space_dims}
    if crop is not None:
        if len(space_dims) != 2:
            ds.close()
            raise ValueError(f"crop needs two space dimensions, got {space_dims}")
        rows, cols = crop
        full_rows, full_cols = stacked.shape[1], stacked.shape[2]
        if rows > full_rows or cols > full_cols:
            ds.close()
            raise ValueError(f"crop {crop} is larger than the grid "
                             f"({full_rows}, {full_cols})")
        r0, c0 = (full_rows - rows) // 2, (full_cols - cols) // 2
        stacked = stacked[:, r0:r0 + rows, c0:c0 + cols]
        coords[space_dims[0]] = coords[space_dims[0]][r0:r0 + rows]
        coords[space_dims[1]] = coords[space_dims[1]][c0:c0 + cols]

    n_time = stacked.shape[0]
    space_shape = stacked.shape[1:]

    matrix = stacked.reshape(n_time, -1).T.astype(float)

    n_nonpositive = 0
    if log_transform:
        positive = matrix > 0
        n_nonpositive = int((~positive & ~np.isnan(matrix)).sum())
        with np.errstate(invalid="ignore", divide="ignore"):
            matrix = np.log10(np.where(positive, matrix, np.nan))

    always_missing = np.isnan(matrix).all(axis=1)
    kept = ~always_missing
    matrix = matrix[kept]

    day_coverage = (~np.isnan(matrix)).mean(axis=0)
    days_kept = day_coverage >= min_day_coverage
    n_days_dropped = int((~days_kept).sum())
    matrix = matrix[:, days_kept]

    meta = {
        "variable": variable,
        "days_kept": days_kept,
        "n_days_dropped": n_days_dropped,
        "log_transform": log_transform,
        "space_dims": space_dims,
        "space_shape": space_shape,
        "kept": kept,
        "time": ds["time"].values,
        "coords": coords,
        "crop": crop,
        "n_nonpositive": n_nonpositive,
    }
    meta["time"] = meta["time"][days_kept]
    ds.close()
    return matrix, meta


def restore(matrix, meta):
    """Put a space by time matrix back into a time by latitude by longitude array."""
    n_space = int(np.prod(meta["space_shape"]))
    days_kept = meta["days_kept"]
    n_time = len(days_kept)

    full = np.full((n_space, n_time), np.nan)
    rows = np.where(meta["kept"])[0]
    cols = np.where(days_kept)[0]
    full[np.ix_(rows, cols)] = matrix

    if meta["log_transform"]:
        full = 10.0 ** full

    return full.T.reshape((n_time,) + meta["space_shape"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    p.add_argument("--inspect", action="store_true")
    p.add_argument("--variable", default="CHL")
    p.add_argument("--no-log", action="store_true")
    p.add_argument("--min-day-coverage", type=float, default=0.0)
    p.add_argument("--crop", type=int, nargs=2, default=None,
                   metavar=("N_LAT", "N_LON"),
                   help="keep only this centred block of the grid")
    a = p.parse_args()

    if a.inspect:
        inspect(a.path)
        return

    matrix, meta = load(a.path, a.variable, log_transform=not a.no_log,
                        min_day_coverage=a.min_day_coverage,
                        crop=tuple(a.crop) if a.crop else None)
    missing = float(np.isnan(matrix).mean())
    print(f"variable      {meta['variable']}")
    print(f"matrix        {matrix.shape[0]} pixels x {matrix.shape[1]} days")
    print(f"land dropped  {int((~meta['kept']).sum())} pixels")
    print(f"missing       {missing:.1%}")
    if meta["n_nonpositive"]:
        print(f"dropped       {meta['n_nonpositive']} non positive values, log is undefined for these")
    if meta["n_days_dropped"]:
        print(f"days dropped  {meta['n_days_dropped']} below the coverage threshold")


def load_stacked(path, variables=None, log_transform=True, min_day_coverage=0.0,
                 normalise=False, crop=None):
    """Load several variables and stack them into one tall matrix.

    Each variable is centred on its own mean first, otherwise the offset
    between variables dominates the leading pattern. normalise additionally
    divides each by its own standard deviation.
    """
    if variables is None:
        variables = ["CHL", "DIATO", "DINO", "HAPTO", "GREEN", "PROKAR"]

    blocks, metas = [], []
    for variable in variables:
        matrix, meta = load(path, variable, log_transform=log_transform, crop=crop)
        blocks.append(matrix)
        metas.append(meta)

    lengths = {m.shape[1] for m in blocks}
    if len(lengths) != 1:
        raise ValueError(f"variables have different lengths: {lengths}")

    centres, scales = [], []
    for i, matrix in enumerate(blocks):
        centre = np.nanmean(matrix)
        scale = np.nanstd(matrix) if normalise else 1.0
        if not np.isfinite(scale) or scale == 0:
            scale = 1.0
        blocks[i] = (matrix - centre) / scale
        centres.append(float(centre))
        scales.append(float(scale))

    stacked = np.vstack(blocks)

    day_coverage = (~np.isnan(stacked)).mean(axis=0)
    days_kept = day_coverage >= min_day_coverage
    stacked = stacked[:, days_kept]

    meta = {
        "variables": list(variables),
        "sizes": [m.shape[0] for m in blocks],
        "centres": centres,
        "scales": scales,
        "per_variable": metas,
        "days_kept": days_kept,
        "n_days_dropped": int((~days_kept).sum()),
        "log_transform": log_transform,
    }
    return stacked, meta


def split_stacked(matrix, meta):
    """Split a stacked matrix back into one array per variable, undoing the centring."""
    out, start = {}, 0
    for name, size, centre, scale in zip(meta["variables"], meta["sizes"],
                                         meta["centres"], meta["scales"]):
        out[name] = matrix[start:start + size] * scale + centre
        start += size
    return out


if __name__ == "__main__":
    main()
