# Claims and evidence

Every factual claim that goes into the report, slides or correspondence is listed here with its evidence. Nothing goes into prose for the supervisor unless it has a row here.

Status key: **verified** means the exact text was read and is quoted below. **unverified** means it has not been checked and must not be stated as fact.

---

## C1. The paper and the code name different sea surface temperature inputs

**Status: verified.** Both sides checked against primary sources.

The paper, Section 2.1.2:

> "is catalogued in the Copernicus Marine Service under product ID SST_GLO_SST_L4_REP_OBSERVATIONS_010_011 and dataset ID METOFFICE-GLO-SST-L4-REP-OBS-SST. It is a Level 4 daily product provided at a spatial resolution of 0.05°"

The paper, Code and data availability:

> "the SST dataset is available at https://doi.org/10.48670/moi-00168"

The code, `params.py` line 7:

```python
'sst_file':'/albedo/work/projects/p_phytooptics/emehdipo/PS113/GHRSST/METOFFICE-GLO-SST-L4-NRT-OBS-SST-V2_2016_2019.nc',
```

The code, `README.md`, Requirements section:

> SST, DOI 10.48670/moi-00165, Dataset ID: METOFFICE-GLO-SST-L4-NRT-OBS-SST-V2

**What this shows.** The difference is not a single typo. The paper names the reprocessed product twice, by dataset ID and by DOI. The repository names the near real time product twice, by dataset ID and by DOI. The two documents describe different inputs consistently throughout.

Reprocessed products are fixed after publication. Near real time products are revised. Someone reproducing the study from the paper would download different numbers from the ones that produced the published result.

Both sides of this were confirmed against the paper text on 17 November.

**The DOIs resolve to two different Copernicus products.** Checked in a browser on 17 November:

| DOI | Named in | Product title |
|---|---|---|
| 10.48670/moi-00168 | the paper | Global Ocean OSTIA Sea Surface Temperature and Sea Ice **Reprocessed** |
| 10.48670/moi-00165 | the code README | Global Ocean OSTIA Sea Surface Temperature and Sea Ice **Analysis** |

The Reprocessed product is a stable, quality-controlled archive that does not change after release. The Analysis product is the operational near real time stream, which is produced daily and superseded as better inputs arrive.

So the discrepancy is confirmed on both sides and at both levels. The paper describes the reprocessed product by dataset ID and by DOI. The code describes the near real time product by dataset ID and by DOI. These are different datasets, not different labels for the same one.

---

## C2. No dependency in the Python environment is version pinned

**Status: verified.** `requirements.txt`, re-fetched 17 November, complete contents:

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

Thirteen entries, no version numbers. `pylr2`, used for the Type II regression in validation, is not listed at all; the README installs it from a git URL, also unpinned.

---

## C3. DINEOF is a compiled Fortran program with no build instructions

**Status: verified, with an important correction to an earlier draft.**

The README **does** list DINEOF, under Requirements, with a link to github.com/aida-alvera/DINEOF. An earlier draft of our correspondence said it was not mentioned. That was wrong.

What is accurate: the README states that DINEOF is required and links to it, but gives no build instructions. The Installation section covers only the conda environment and `pylr2`. DINEOF is absent from `requirements.txt` because it is not a Python package.

That it is compiled Fortran is evidenced by the SLURM script `3_4_processing (DINEOF_final).sh`:

```bash
dineof_exec="~/DINEOF/dineof"
module load netlib-lapack
module load nvhpc
module load netcdf-fortran
```

A separate executable, built against LAPACK and NetCDF-Fortran.

---

## C4. The final configuration file is not in the GitHub repository

**Status: partly verified.**

`3_3_processing (DINEOF_final).py` reads its settings from:

```python
json_file_path = 'random/json/9_11.json'
```

Four candidate paths were requested from the GitHub repository and all returned 404.

**Unverified:** whether the file is present in the Zenodo archive (DOI 10.5281/zenodo.14905369). Zenodo is not reachable from the analysis environment. Do not claim it is absent from the archive, only from the GitHub repository.

---

## C5. Reported runtimes

**Status: verified.** The paper, Section 2.3:

> "DINEOF computations were executed on a system equipped with AMD Rome Epyc 7702 processors. Each DINEOF training run (a full cycle of model training) during the development phase averaged 17 h, with durations ranging from 12 to 24 h. DINCAE computations were carried out on an Nvidia A100 GPU. On average, each DINCAE training run during the development phase took approximately 15 h, with durations ranging from 6 to 28 h."

**Correct phrasing:** 17 hours is the average per DINEOF *training run during the development phase*, when hyperparameters were being searched. It is not the time for a single final reconstruction of one region. An earlier draft said "17 hours per region for the original runs", which misstates it.

---

## C6. Our implementation's runtime

**Status: verified on synthetic data only.**

Measured on synthetic data with the same dimensions as our regions, 84 by 111 pixels:

| Days | Runtime | Peak memory |
|---|---|---|
| 31 | 5 s | not measured |
| 90 | 29 s | 203 MB |
| 180 | 36 s | 269 MB |
| 365 | did not finish within 60 s | not measured |

**Do not claim** a figure for three years, or any figure on real data, until it has been run on real data. "Under a minute" is accurate up to about six months and not beyond.

---

## C7. Region sizes

**Status: verified** by calculation from their `data/regions.csv`.

Their region 10 spans 14.114 degrees of longitude and 9.379 of latitude. Our regions span 4.0 by 3.0 each. By area, theirs is about 11 times ours.

At 4 km resolution that is 392 by 260 pixels against 111 by 83, and after the 5 pixel edge cut applied in their `function.py`, 382 by 250 against 101 by 73.

---

## C8. Prior North Sea gap-filling studies

**Status: verified** from the paper's discussion, Section 4.

Alvera-Azcárate et al. (2021) reconstructed 23 years of chlorophyll and suspended matter in the Greater North Sea using DINEOF. Barth et al. (2021) reconstructed 20 years of the same two variables in the southern North Sea using DINCAE.

Neither addressed phytoplankton functional types. This is the basis of our novelty claim.

---

## C9. Our implementation follows the algorithm as the paper describes it

**Status: verified.** The paper, Section 2.3.1:

> "Initially, the method centres the data by subtracting the mean and replaces the missing values with zero. The EOF is then computed using this updated matrix, and the primary EOF is used to predict the values at the locations where data were initially missing. This iteration continues until the anomalies at the missing values converge to a specified level from one iteration to the next. Once convergence is achieved, the number of calculated EOFs gradually increases, up to a maximum of kmax EOFs, or stops if the cross-validation error rises continuously."

Every step of that is in `scripts/dineof.py`: centre by subtracting the mean, fill gaps with zero, compute the SVD, rebuild the gaps, iterate to convergence, increase the number of modes one at a time, stop when the cross-validation error rises.

---

## C10. Cross-validation fraction

**Status: verified.** The paper, Section 2.2.3:

> "Typically, 1 % of the initial dataset was reserved for cross-validation... Recent studies have employed higher percentages, such as 3 % in Wang et al. (2019), 2 %–3 % in Alvera-Azcárate et al. (2021), 5 % in Liu and Wang (2022), and 3 % in Alvera-Azcárate et al. (2025), aligning with the percentages used in our study."

Our `CV_FRACTION = 0.03` matches.

The method also matches. The paper, same section:

> "cloud masks were extracted from cloudy days and subsequently applied to other days, effectively obscuring portions of the dataset for evaluation purposes."

That is what `make_cloud_mask` does.

---

## C11. The original study uses a multivariate matrix, ours does not yet

**Status: verified, and a difference from our implementation.** The paper, Section 2.3.1:

> "In our study, the input matrix was constructed by combining multiple datasets of TChl a and five PFTs, resulting in the extended matrix Xe"

They stack all six variables into one tall matrix and reconstruct them together, so a pattern visible in diatoms can help fill a gap in chlorophyll. Our implementation currently reconstructs one variable at a time.

This is a real methodological difference and must be stated, or corrected by stacking the variables before reconstruction.

---

## C12. Days with very little data are excluded

**Status: verified.** The paper, Section 2.2.2:

> "The original satellite datasets initially spanned 1095 days across all regions. To improve the robustness of the reconstruction, days with less than 2 % data availability were excluded."

Our preprocessing does not do this yet.

---

## C13. The satellite product version used by the original study is being retired

**Status: verified.** Returned by the Copernicus toolbox on every download, 17 November 2026:

> "You are using the dataset cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D, version '202603', part 'default'. This exact version and part of the dataset will be retired on the 2026-11-24T13:00:00.000Z."

Our data was downloaded on 17 November 2026 from version **202603**.

**Why this matters.** The dataset ID alone does not identify the data. The version does, and the version changes. The original code records the dataset ID in `params.py` but never records a version, so a reproduction attempt made at a different time silently receives different data.

This is live evidence of the problem the project is studying, found by downloading rather than by reading.

**Action taken:** both regions were downloaded in full on 17 November, before the retirement date.

---

## C14. Download sizes

**Status: verified** by downloading.

| Region | Period | Size |
|---|---|---|
| German Bight, 5.5 to 9.5 E, 53 to 56 N | 25 Apr 2016 to 25 Apr 2019 | 267.48 MB |
| Atlantic control, 20 to 16 W, 48 to 51 N | 25 Apr 2016 to 25 Apr 2019 | 267.48 MB |

Thirteen variables each: six phytoplankton products, their six uncertainties, and the quality flags.

The grid snaps to the product resolution, so the German Bight box is returned as 5.5208 to 9.4792 east and 53.0208 to 55.9792 north.
