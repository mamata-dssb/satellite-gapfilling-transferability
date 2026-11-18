# Findings from the source code review

Source: `github.com/EhsanMehdipour/PFT_gapfilling`, files read 25 October 2026.

Every finding below is a direct quote or a direct reading of the source.

---

## 1. The sea surface temperature question is settled

The code uses the near-real-time product, not the reprocessed one the paper names.

From `params.py`:

```python
'sst_file':'.../GHRSST/METOFFICE-GLO-SST-L4-NRT-OBS-SST-V2_2016_2019.nc',
```

The paper's data section names `METOFFICE-GLO-SST-L4-REP-OBS-SST`. The code and the README both name `METOFFICE-GLO-SST-L4-NRT-OBS-SST-V2`.

Two places in the repository say NRT against one in the paper, so the paper's methods section is wrong on this point.

Why it matters: near-real-time products are revised after publication, reprocessed products are fixed. Anyone reproducing this from the paper would download different numbers from the ones that produced the published result.

## 2. No dependency is pinned

The whole of `requirements.txt`:

```
xarray
numpy
pandas
dask
geopandas
matplotlib
cartopy
tqdm
scipy
ipykernel
netcdf4
h5netcdf
dask-jobqueue
```

Thirteen packages, no version numbers. The work was done in 2024 and 2025; xarray, dask and geopandas have all had breaking changes since.

`pylr2`, used for the Type II regression in validation, is not in the file at all. The README says to install it from a git URL, also unpinned.

## 3. DINEOF is not in the requirements and must be built separately

From `3_4_processing (DINEOF_final).sh`:

```bash
dineof_exec="~/DINEOF/dineof"
module load netlib-lapack
module load nvhpc
module load netcdf-fortran
```

DINEOF is a compiled Fortran program, not a Python package. Installing the conda environment does not get it. It needs a Fortran compiler, LAPACK and NetCDF-Fortran. The README's installation section does not mention this.

## 4. The published configuration is missing from the archive

`3_3_processing (DINEOF_final).py` reads its settings from:

```python
json_file_path = 'random/json/9_11.json'
```

The `random/` directory is not in the repository. Four plausible paths were checked, all 404.

The filename suggests area 9, but that reading is an inference and nothing in the repository confirms it. What is confirmed, from the paper itself, is that tuning was done on Area No. 9 and generalised to the other nine areas. See `docs/claims.md` C19 for the quotations.

The final configuration therefore cannot be reproduced from the repository alone.

**Partly recoverable.** The supplement was read on 17 November 2026 and Table S1 gives the three tuned DINEOF values: filter strength 7.6e-2, iterations 11, SST False, with a reported validation RMSLE of 0.12. So the tuned settings are obtainable, just not from the code archive.

What remains missing is the JSON file itself. Its full set of keys is not documented anywhere we have read, so we cannot say what else it held beyond the three tuned values. Do not list its keys without reading the code that parses it.

## 5. A run script calls a filename that was never published

```bash
srun python random_DINEOF_final.py --experiment $experiment --region $region
```

The repository file is `3_3_processing (DINEOF_final).py`. Nothing called `random_DINEOF_final.py` exists in the archive.

## 6. Paths are hardcoded to AWI's filesystem

Every path in `params.py` begins `/albedo/work/projects/p_phytooptics/emehdipo/`. Four need changing before anything runs.

## 7. Fixed DINEOF settings, read from the generated init file

Not tuned. These are constant in the code.

| Parameter | Value | Meaning |
|---|---|---|
| `nev` | 200 | maximum EOF modes computed |
| `neini` | 1 | minimum modes |
| `ncv` | nev + 5 | Krylov subspace size |
| `tol` | 1.0e-8 | Lanczos convergence threshold |
| `nitemax` | 300 | maximum iterations |
| `toliter` | 1.0e-3 | stopping criterion |
| `seed` | 243435 | fixed, so reruns should be identical |

The SLURM job allows 48 hours per region, ten regions in parallel.

## 8. A constraint on region size that shapes our design

`function.py`:

```python
def rm_boundry(ds, pixels=5):
    return ds.isel(lat=slice(pixels, -pixels), lon=slice(pixels, -pixels))
```

Five pixels are cut from every edge after reconstruction. At 4 km that is 20 km per side.

| Region | Size | Pixels | After edge cut |
|---|---|---|---|
| German Bight (ours) | 4.0 by 3.0 degrees | 111 by 83 | 101 by 73 |
| Atlantic control (ours) | 4.0 by 3.0 degrees | 111 by 83 | 101 by 73 |
| Their region 10 | 14.1 by 9.4 degrees | 392 by 260 | 382 by 250 |

Their regions are about eleven times the area of ours. A smaller box holds less spatial structure, so DINEOF may reconstruct worse for reasons unrelated to coastal water. Both of our regions are therefore set to identical dimensions, which holds size constant and leaves the water as the only difference. See `config/REGIONS.md`.

## 9. Per-pixel uncertainty is downloaded but unused in reconstruction

`params.py` extracts `CHL_uncertainty` and the five PFT equivalents, and `function.py` converts them:

```python
def unc_transform(ds_unc_rel):
    return np.log10((ds_unc_rel/100)+1)
```

The paper's limitations state that neither model uses per-pixel input uncertainty in the reconstruction itself. The data is retrieved and not used for that purpose.

## 10. There is a local, non-cluster path in the helper code

`function.py` provides both `dask_slurm_cluster()` and `dask_distributed_client()`. The second runs dask locally with no scheduler. The preprocessing was written to work off-cluster; it is the DINEOF and DINCAE execution steps that are cluster-bound.

---

## Summary

Five documented reproducibility defects, found by reading the published source:

1. Paper and code name different input datasets
2. No dependency versions pinned anywhere
3. The main compiled dependency is absent from the install instructions
4. The published configuration file is missing from the archive
5. A run script references a filename that was never published

Research question 1 asks where the pipeline fails. So far the answer is: in its documentation, before anything is run.

