"""Download the German Bight and the two open-Atlantic controls from Copernicus Marine.

Region 12 sits at the same latitude as the original study's region 10, so it is
comparable with their published results. Region 13 sits at the same latitude as
the German Bight, so it is comparable with ours. Two controls are needed because
no single box can do both, and without region 13 any difference between the
German Bight and region 12 could be latitude rather than coastal water.


Requires a free Copernicus Marine account. Register at marine.copernicus.eu,
then run `copernicusmarine login` once to store credentials.

Usage:
    python scripts/download_data.py --region 11 --dry-run
    python scripts/download_data.py --region 11 --one-month
    python scripts/download_data.py --region 11

Written against copernicusmarine 2.5.0. Variable names were taken from the
original pipeline's params.py and confirmed against the live catalogue by a
successful download of both regions on 17 November 2026, product version
202603. That version retires on 24 November 2026, after which this script will
return a different version of the same dataset ID.
"""

import argparse
from pathlib import Path

import copernicusmarine as cm

PLANKTON_DATASET = "cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D"

START = "2016-04-25T00:00:00"
END = "2019-04-25T00:00:00"
TEST_START = "2016-05-01T00:00:00"
TEST_END = "2016-06-01T00:00:00"

PFT = ["CHL", "DIATO", "DINO", "HAPTO", "GREEN", "PROKAR"]
VARIABLES = PFT + [f"{p}_uncertainty" for p in PFT] + ["flags"]

REGIONS = {
    11: {"name": "german_bight", "lon": (5.5, 9.5), "lat": (53.0, 56.0)},
    12: {"name": "atlantic_control", "lon": (-20.0, -16.0), "lat": (48.0, 51.0)},
    13: {"name": "atlantic_lat_matched", "lon": (-20.0, -16.0), "lat": (53.0, 56.0)},
}


def fetch(region_id, out_dir, dry_run=False, one_month=False):
    region = REGIONS[region_id]
    start, end = (TEST_START, TEST_END) if one_month else (START, END)
    suffix = "_1month" if one_month else ""

    out_dir.mkdir(parents=True, exist_ok=True)

    return cm.subset(
        dataset_id=PLANKTON_DATASET,
        variables=VARIABLES,
        minimum_longitude=region["lon"][0],
        maximum_longitude=region["lon"][1],
        minimum_latitude=region["lat"][0],
        maximum_latitude=region["lat"][1],
        start_datetime=start,
        end_datetime=end,
        output_directory=str(out_dir),
        output_filename=f"pft_{region['name']}{suffix}.nc",
        dry_run=dry_run,
        overwrite=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", type=int, choices=sorted(REGIONS), default=11)
    parser.add_argument("--dry-run", action="store_true",
                        help="report what would be downloaded without transferring")
    parser.add_argument("--one-month", action="store_true",
                        help="May 2016 only, to confirm access before the full record")
    parser.add_argument("--out", type=Path, default=Path("data"))
    args = parser.parse_args()

    result = fetch(args.region, args.out, args.dry_run, args.one_month)
    print(result)


if __name__ == "__main__":
    main()
