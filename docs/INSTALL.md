# Installation

This is research question 1. The point is not to get it working, it is to record what happens. A failed install is as good a result as a clean one, as long as the log is complete.

| Who | Machine | Architecture | Graphics |
|---|---|---|---|
| Mamata | MacBook Pro 14-inch, Apple M4, 16 GB, macOS 26.6.2 | ARM64 | none usable, Apple silicon has no CUDA |
| Judith | HP, Intel i5-10310U, 4 cores, 16 GB, Windows | x86-64 | Intel UHD, no CUDA |
| Daniel | two Windows laptops | x86-64 | RTX 3060 6 GB, RTX 4060 8 GB |
| AWI, for reference | AMD Epyc 7702, 64 cores | x86-64 | Nvidia A100 |

The three machines run two different processor architectures. Apple silicon is ARM64, the other two are x86-64. Scientific Python packages are built separately for each, and some have no ARM build at all, so the Mac install is the most informative of the three for research question 1.

## 1. Record your machine

Mac:

```bash
sysctl -n machdep.cpu.brand_string; sysctl -n hw.physicalcpu; sysctl -n hw.memsize; sw_vers
```

Windows, Settings then System then About, or PowerShell:

```powershell
Get-CimInstance Win32_Processor | Select Name, NumberOfCores
Get-CimInstance Win32_ComputerSystem | Select TotalPhysicalMemory
```

## 2. Get the reference code

```bash
bash scripts/fetch_reference_code.sh
```

It clones their pipeline into `reference/`, which is gitignored, and prints the commit hash. Put that hash in the log.

## 3. Python environment

```bash
cd reference/PFT_gapfilling
mamba create --name PFT_gapfilling -c conda-forge --file requirements.txt
mamba activate PFT_gapfilling
conda list --export > ../../logs/env_<yourname>.txt
pip install git+https://github.com/OceanOptics/pylr2.git
```

That env file is a result. None of the thirteen dependencies has a version number, so each of us may end up with different ones.

Expect trouble with cartopy and geopandas, which pull in GEOS and PROJ. If conda cannot solve it, record the full error. Do not retry with different flags until something works.

## 4. DINEOF

DINEOF is a compiled Fortran program, not a Python package. Their README does list it under Requirements with a link, but gives no build instructions, and it is absent from `requirements.txt` because it is not a Python package.

Source: github.com/aida-alvera/DINEOF

Mac:

```bash
brew install gcc lapack netcdf-fortran
```

Windows, through WSL2:

```bash
wsl --install -d Ubuntu
sudo apt update
sudo apt install gfortran liblapack-dev libnetcdff-dev
```

If it will not build after one working day, stop. That is a legitimate result and we switch to our own implementation in `scripts/dineof.py`.

## 5. Fix the paths

Four paths in `params.py` start with `/albedo/work/projects/p_phytooptics/emehdipo/`, which is AWI's cluster. Point them at your own folders.

## 6. Check it imports

```bash
python -c "import xarray, geopandas, cartopy, netCDF4, dask; print('ok')"
python -c "from params import params; print(len(params), 'keys')"
python -c "import function; print('ok')"
```

Any failure here is a finding. Record the full traceback.

## Filling the log

One row per step, per person, per machine, in `logs/failure_log.csv`.

- Copy error messages, do not retype or summarise them
- Record failures even when you fix them. The five things you tried before one worked is the finding
- Log each attempt as its own row, not just the one that worked
- Time every step, including boring ones
- Stop and tell the group if you are stuck for more than a day

By the end we should be able to say which steps failed on all machines, which failed on one, how long each stage took, and which package versions each person got. Those four things answer research question 1.

## Baseline configuration

`3_3_processing (DINEOF_final).py` reads `random/json/9_11.json`, which is not in the repository. The selected values are published instead in Supplement Tables S1 and S2 of the paper, at `gmd.copernicus.org/articles/19/1619/2026/gmd-19-1619-2026-supplement.pdf`.

The seven values are sst, numit, alpha, filter_extent, rec, norm, nev.

## Settings already known

Read from the init file their code generates, so no need to look these up.

| Parameter | Value |
|---|---|
| nev, maximum modes | 200 |
| neini | 1 |
| tol | 1.0e-8 |
| nitemax | 300 |
| toliter | 1.0e-3 |
| seed | 243435 |

The seed is fixed, so a rerun on the same machine should give identical output. Worth confirming once.
