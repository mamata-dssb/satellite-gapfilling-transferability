"""Create a synthetic NetCDF matching the structure of the Copernicus plankton
product, so the processing code can be tested before the real download works.

    python scripts/make_test_data.py --out data/test_german_bight.nc
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

PFT = ["CHL", "DIATO", "DINO", "HAPTO", "GREEN", "PROKAR"]
RESOLUTION = 4.0 / 111.0


def build(lon_range, lat_range, start, n_days, missing_fraction, seed):
    rng = np.random.default_rng(seed)

    lon = np.arange(lon_range[0], lon_range[1], RESOLUTION)
    lat = np.arange(lat_range[0], lat_range[1], RESOLUTION)
    time = pd.date_range(start, periods=n_days, freq="D")

    n_lat, n_lon, n_time = len(lat), len(lon), len(time)

    # A few shared spatial and temporal patterns, which is the structure DINEOF
    # relies on, plus noise.
    n_modes = 5
    spatial = rng.normal(size=(n_lat * n_lon, n_modes))
    temporal = rng.normal(size=(n_modes, n_time))
    base = (spatial * np.array([4.0, 2.5, 1.5, 1.0, 0.6])) @ temporal
    base += rng.normal(scale=0.4, size=base.shape)

    # Chlorophyll is log-normal, so exponentiate to get realistic values.
    values = np.exp(base * 0.3) * 1.5

    # Land: a wedge in the south east corner, always missing.
    land = np.zeros((n_lat, n_lon), dtype=bool)
    yy, xx = np.meshgrid(np.arange(n_lat), np.arange(n_lon), indexing="ij")
    land[(yy < n_lat * 0.25) & (xx > n_lon * 0.7)] = True

    data = {}
    for i, name in enumerate(PFT):
        field = values.reshape(n_lat, n_lon, n_time).transpose(2, 0, 1).copy()
        field *= (1.0 - i * 0.12)

        # Clouds are spread evenly over days here. Real cloud cover is clustered
        # in time, so this file cannot be used to test anything that depends on
        # some days being much emptier than others.
        clouds = rng.random((n_time, n_lat, n_lon)) < missing_fraction
        field[clouds] = np.nan
        field[:, land] = np.nan

        data[name] = (("time", "latitude", "longitude"), field.astype("float32"))
        data[f"{name}_uncertainty"] = (
            ("time", "latitude", "longitude"),
            np.where(np.isnan(field), np.nan, rng.uniform(20, 60, field.shape)).astype("float32"),
        )

    ds = xr.Dataset(
        data_vars=data,
        coords={"time": time, "latitude": lat, "longitude": lon},
        attrs={"title": "Synthetic test data, not real observations"},
    )
    return ds


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("data/test_german_bight.nc"))
    p.add_argument("--lon", type=float, nargs=2, default=[5.5, 9.5])
    p.add_argument("--lat", type=float, nargs=2, default=[53.0, 56.0])
    p.add_argument("--start", default="2016-05-01")
    p.add_argument("--days", type=int, default=31)
    p.add_argument("--missing", type=float, default=0.75)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()

    ds = build(a.lon, a.lat, a.start, a.days, a.missing, a.seed)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(a.out)

    size_mb = a.out.stat().st_size / 1e6
    print(f"wrote {a.out}  ({size_mb:.1f} MB)")
    print(f"  grid   {ds.sizes['latitude']} lat x {ds.sizes['longitude']} lon")
    print(f"  time   {ds.sizes['time']} days from {a.start}")
    print(f"  missing {float(np.isnan(ds['CHL'].values).mean()):.1%} of CHL")


if __name__ == "__main__":
    main()
