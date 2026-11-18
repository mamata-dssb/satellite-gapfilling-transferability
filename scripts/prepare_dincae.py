"""Convert a Copernicus NetCDF into the layout DINCAE.jl expects.

DINCAE.jl will not read the product as downloaded. Its documentation requires:

  dimensions        time (unlimited), lat, lon
  coordinates       lon(lon), lat(lat), time(time)
  time units        days since 1900-01-01 00:00:00
  mask(lat, lon)    integer, 0 for invalid points such as land, 1 for valid
  the data variable with a _FillValue attribute marking missing data

The Copernicus product uses latitude and longitude rather than lat and lon,
carries no mask, and stores time differently. This script rewrites one variable
into the expected form.

Values are log10 transformed, as everywhere else in this project, so DINCAE and
DINEOF results are in the same units and can be compared. DINCAE removes the
time mean itself and adds it back when saving, so no centring is done here.

    python scripts/prepare_dincae.py data/pft_german_bight.nc
    python scripts/prepare_dincae.py data/pft_german_bight.nc --variable DIATO --days 365
"""

import argparse
from pathlib import Path

import numpy as np
import xarray as xr

EPOCH = np.datetime64("1900-01-01T00:00:00")


def convert(path, variable, days, out):
    ds = xr.open_dataset(path)
    if variable not in ds.data_vars:
        ds.close()
        raise SystemExit(f"{variable} not in file. Available: {list(ds.data_vars)}")

    arr = ds[variable].transpose("time", "latitude", "longitude")
    if days is not None and days < arr.sizes["time"]:
        arr = arr.isel(time=slice(0, days))

    values = arr.values.astype("float64")

    positive = values > 0
    n_nonpositive = int((~positive & ~np.isnan(values)).sum())
    with np.errstate(invalid="ignore", divide="ignore"):
        values = np.log10(np.where(positive, values, np.nan))

    # 1 where the pixel was seen at least once, 0 where it never was, which in
    # the German Bight is land.
    mask = (~np.isnan(values)).any(axis=0).astype("int8")

    times = arr["time"].values.astype("datetime64[s]")
    days_since = (times - EPOCH) / np.timedelta64(1, "D")

    fill = np.float32(-9999.0)
    data = values.astype("float32")

    out_ds = xr.Dataset(
        {
            # NaN stays NaN here; xarray writes it out as _FillValue, set in
            # the encoding below. Setting it as an attribute too is a conflict.
            variable: (("time", "lat", "lon"), data,
                       {"long_name": f"log10 {variable}",
                        "units": "log10(mg m-3)"}),
            "mask": (("lat", "lon"), mask,
                     {"long_name": "0 invalid, 1 valid"}),
        },
        coords={
            "time": ("time", days_since.astype("float64"),
                     {"units": "days since 1900-01-01 00:00:00"}),
            "lat": ("lat", arr["latitude"].values.astype("float64")),
            "lon": ("lon", arr["longitude"].values.astype("float64")),
        },
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    # Coordinates must not carry a fill value; xarray adds one otherwise.
    encoding = {variable: {"_FillValue": fill},
                "mask": {"_FillValue": None},
                "time": {"_FillValue": None},
                "lat": {"_FillValue": None},
                "lon": {"_FillValue": None}}
    out_ds.to_netcdf(out, unlimited_dims=["time"], encoding=encoding)
    ds.close()

    valid = int(mask.sum())
    observed = float((~np.isnan(values)).mean())
    print(f"wrote {out}  ({out.stat().st_size / 1e6:.1f} MB)")
    print(f"  variable   {variable}, log10 transformed")
    print(f"  grid       {mask.shape[0]} lat x {mask.shape[1]} lon, "
          f"{data.shape[0]} days")
    print(f"  mask       {valid} valid of {mask.size} "
          f"({mask.size - valid} always missing)")
    print(f"  observed   {observed:.1%} of all cells")
    if n_nonpositive:
        print(f"  dropped    {n_nonpositive} non positive values, "
              f"log is undefined for these")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--variable", default="CHL")
    parser.add_argument("--days", type=int, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    out = args.out or Path("data/dincae") / f"dincae_{args.variable}.nc"
    convert(args.path, args.variable, args.days, out)


if __name__ == "__main__":
    main()
