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


def load(path, variable="CHL", log_transform=True):
    """Return a space by time matrix and the information needed to undo it.

    Rows are pixels, columns are days. Pixels that are missing on every day,
    which is land, are dropped. Values are log transformed by default because
    chlorophyll is log normally distributed.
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

    meta = {
        "variable": variable,
        "log_transform": log_transform,
        "space_dims": space_dims,
        "space_shape": space_shape,
        "kept": kept,
        "time": ds["time"].values,
        "coords": {d: ds[d].values for d in space_dims},
        "n_nonpositive": n_nonpositive,
    }
    ds.close()
    return matrix[kept], meta


def restore(matrix, meta):
    """Put a space by time matrix back into a time by latitude by longitude array."""
    n_space = int(np.prod(meta["space_shape"]))
    n_time = matrix.shape[1]

    full = np.full((n_space, n_time), np.nan)
    full[meta["kept"]] = matrix

    if meta["log_transform"]:
        full = 10.0 ** full

    return full.T.reshape((n_time,) + meta["space_shape"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    p.add_argument("--inspect", action="store_true")
    p.add_argument("--variable", default="CHL")
    p.add_argument("--no-log", action="store_true")
    a = p.parse_args()

    if a.inspect:
        inspect(a.path)
        return

    matrix, meta = load(a.path, a.variable, log_transform=not a.no_log)
    missing = float(np.isnan(matrix).mean())
    print(f"variable      {meta['variable']}")
    print(f"matrix        {matrix.shape[0]} pixels x {matrix.shape[1]} days")
    print(f"land dropped  {int((~meta['kept']).sum())} pixels")
    print(f"missing       {missing:.1%}")
    if meta["n_nonpositive"]:
        print(f"dropped       {meta['n_nonpositive']} non positive values, log is undefined for these")


if __name__ == "__main__":
    main()
