"""Run a full gap filling on one NetCDF file and report the result.

    python scripts/run_reconstruction.py data/test_german_bight.nc
    python scripts/run_reconstruction.py data/pft_german_bight.nc --variable DIATO --days 365
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from dineof import dineof, make_cloud_mask
from preprocess import load, restore

CV_FRACTION = 0.03


def run(path, variable, days, max_modes, seed, save):
    matrix, meta = load(path, variable)

    if days is not None and days < matrix.shape[1]:
        matrix = matrix[:, :days]
        meta["time"] = meta["time"][:days]

    n_space, n_time = matrix.shape
    observed = int((~np.isnan(matrix)).sum())

    rng = np.random.default_rng(seed)
    cv_mask = make_cloud_mask(matrix, CV_FRACTION, rng, min_size=3, max_size=7)
    if not cv_mask.any():
        raise ValueError("could not hide any observations for scoring")

    started = time.perf_counter()
    result = dineof(matrix, cv_mask=cv_mask, max_modes=max_modes)
    elapsed = time.perf_counter() - started

    summary = {
        "file": str(path),
        "variable": variable,
        "pixels": n_space,
        "days": n_time,
        "observed_fraction": observed / matrix.size,
        "cv_cells": int(cv_mask.sum()),
        "modes_selected": result["n_modes"],
        "cv_rmsle": result["cv_rmse"],
        "seconds": elapsed,
    }

    print(f"file            {path}")
    print(f"variable        {variable}")
    print(f"matrix          {n_space} pixels x {n_time} days")
    print(f"observed        {observed / matrix.size:.1%}")
    print(f"held out        {int(cv_mask.sum())} cells for scoring")
    print(f"modes selected  {result['n_modes']}")
    print(f"cv RMSLE        {result['cv_rmse']:.4f}")
    print(f"runtime         {elapsed:.1f} s")

    if save:
        save.parent.mkdir(parents=True, exist_ok=True)
        np.save(save.with_suffix(".npy"), restore(result["filled"], meta))
        save.with_suffix(".json").write_text(json.dumps(summary, indent=2))
        print(f"saved           {save.with_suffix('.npy')}")

    return summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    p.add_argument("--variable", default="CHL")
    p.add_argument("--days", type=int, default=None,
                   help="use only the first N days, for the record length experiment")
    p.add_argument("--max-modes", type=int, default=30)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--save", type=Path, default=None)
    a = p.parse_args()

    run(a.path, a.variable, a.days, a.max_modes, a.seed, a.save)


if __name__ == "__main__":
    main()
