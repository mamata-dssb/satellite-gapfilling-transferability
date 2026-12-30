# Installation

This is research question 1. The point is not to get it working, it is to record what happens. A failed install is as good a result as a clean one, as long as the log is complete.

| Who | Machine | Architecture | Graphics | Confirmed |
|---|---|---|---|---|
| Mamata | MacBook Pro 14-inch, Apple M4, 16 GB, macOS 26.6.2 | ARM64 | none usable, Apple silicon has no CUDA | yes |
| Judith | HP, Intel i5-10310U at 1.70 GHz, 4 cores, 15.78 GB, Windows 11 Pro build 26200 | x86-64 | no Nvidia card | yes, from PowerShell on 17 Nov 2026 |
| Daniel, laptop 1 | Victus by HP Gaming 15-fb3xxx, AMD Ryzen 9 8945HS, 8 cores and 16 threads, 16 GB, Windows 11 Home build 26300 | x86-64 | Radeon 780M integrated, plus **NVIDIA GeForce RTX 4060 Laptop GPU, 7.996 GiB, sm_89**. CUDA runtime 13.1, driver 592.82.0, Julia 1.13.4, CUDA.jl 5.11.3. `CUDA.functional()` true | yes, from msinfo32 and `CUDA.versioninfo()` on 18 Nov 2026 |
| Daniel, laptop 2 | not yet reported | x86-64 | not confirmed | no |
| AWI, for reference | AMD Epyc 7702, 64 cores | x86-64 | Nvidia A100 | from the paper, section 2.3 |

`using CUDA` prints a warning that CUDA.jl was precompiled for 13.2.0 while the installed runtime is 13.1.0. It is not blocking: `CUDA.functional()` returns true and `CUDA.versioninfo()` successfully queries the driver and device. A GPU computation does run on this card: DINCAE trained on it and wrote a complete output file, see section 7. Whether the reconstruction is numerically correct has not been checked, because only five epochs were run and no error was computed against held out data.

Daniel's msinfo32 output reports **App Control for Business policy: Enforced**, and virtualisation based security running with Hypervisor enforced Code Integrity. That class of policy can block installers, but it did not block this one. Julia, CUDA and DINCAE all installed on that machine and the reconstruction ran, so no failure in our log is attributable to it. The pip failure on the other Windows machine was caused by pip being absent from the published Conda environment, which is a defect in the environment specification, not a policy block.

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

Run this from the repository folder, not from `C:\WINDOWS\system32` or your home folder.

macOS and Linux:

```bash
bash scripts/fetch_reference_code.sh
```

Windows PowerShell has no `bash`, so the script will not run there. Clone directly instead:

```powershell
mkdir reference
git clone https://github.com/EhsanMehdipour/PFT_gapfilling.git reference/PFT_gapfilling
cd reference/PFT_gapfilling
git log -1 --format="%H %cd"
```

Either way the code lands in `reference/`, which is gitignored. Put the printed commit hash in the log.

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

Windows, through WSL2. Confirmed on 17 November 2026 that WSL is **not** present on a stock Windows 11 Pro machine, so this is an extra install of several GB before any pipeline work can begin. That cost is itself a research question 1 result, so record it.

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

## 7. DINCAE

Only the machine with an NVIDIA card can run this. `scripts/prepare_dincae.py`
converts a Copernicus NetCDF into the layout DINCAE.jl requires, then
`scripts/run_dincae.jl` runs the reconstruction with the hyperparameters from
the paper's Supplement Table S2.

Four requirements are documented nowhere and each one stops the run.

1. The documentation describes the input as a list of named tuples. The code
   requires a list of lists.
2. The code requires a field named `isoutput` in each entry. The documentation
   does not mention it. Omitting it raises
   `FieldError: NamedTuple has no field isoutput`.
3. The cuDNN library must be installed. Without it the model is placed on the
   processor while the data stays on the graphics card, and training fails with
   no functional GPU backend.
4. The installed CUDA runtime must be pinned with
   `CUDA.set_runtime_version!` when it does not match the version CUDA.jl was
   built for. Ours was 13.1 against 13.2.

The run itself was performed on 24 November 2026 on the RTX 4060 Laptop GPU in
the table above. The network built from the published hyperparameters with
2,265,252 parameters and trained for five epochs in 301 seconds, with the loss
falling at every epoch from 1.4085 to -1.4242. The output carries a value for
all 4440 water pixels on every one of the 1096 days.

Five epochs is a demonstration that the pipeline executes, not a trained
reconstruction. No DINCAE error is reported anywhere in this repository.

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

Table S1 tunes three parameters and reports the error of the result. Read from the supplement on 17 November 2026:

| Parameter | Description | Selection range | Chosen |
|---|---|---|---|
| a | Strength of filter | 5e-3 to 5e-1, log uniform | 7.6e-2 |
| P | Number of iterations | 1 to 20 | 11 |
| SST | Use SST in reconstruction | Boolean | False |
| CV | RMSLE on the validation dataset | | 0.12 |

One set of values, not one per region. See `docs/claims.md` C15.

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
