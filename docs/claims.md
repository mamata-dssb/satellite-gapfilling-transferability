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

**Important limit on this finding, added 17 November after reading the supplement.** Table S1 reports the chosen value of SST as **False**, so the selected configuration does not use sea surface temperature at all. See [C15](#c15-the-chosen-hyperparameters-read-from-the-supplement).

This does not remove the defect, but it changes what the defect is. Do not claim the mismatch affected their published results, because on the chosen configuration it cannot have. The accurate claim is narrower and still worth making: two published documents describe different inputs for the same study, and discovering that the input was switched off requires reading a supplementary PDF that neither document points to. Anyone reproducing the work from the paper would have spent effort obtaining the wrong SST file before finding out it was unused.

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

They stack all six variables into one tall matrix and reconstruct them together, so a pattern visible in diatoms can help fill a gap in chlorophyll.

**Implemented 17 November.** `preprocess.load_stacked` builds the stacked matrix and `experiment_transfer.py --stacked` reconstructs it in one run, scoring each variable separately. Each variable is centred on its own mean before stacking, otherwise the offset between variables dominates the leading pattern. Single variable mode is still the default, so the two can be compared.

Correctness is verified. Stacking then splitting returns each variable unchanged to 2.2e-16, and both command line paths run end to end.

**Whether stacking improves the result is unverified.** It has not been run on the real data. Two things are known and neither settles it:

- On synthetic data the two modes score almost the same, within about 0.02 RMSLE either way. The synthetic file is built by `make_test_data.py`, which does not reproduce the real relationship between chlorophyll and the functional types, so this measures only that the code runs.
- A separate synthetic test, where each variable was given three shared patterns and two of its own, made stacking clearly worse. That design is probably unrepresentative, because the real functional types partition total chlorophyll and so share far more structure than that test allowed.

**Do not claim stacking helps, or that it hurts, until it has been run on the real regions.** The deciding run is `python scripts/experiment_transfer.py --days 365` against the same command with `--stacked`.

Cost measured on the synthetic file, 40 days: six single runs took 56 s in total, the stacked run took 92 s. The stacked matrix is six times taller, so it is the more expensive mode.

---

## C12. Days with very little data are excluded

**Status: verified.** The paper, Section 2.2.2:

> "The original satellite datasets initially spanned 1095 days across all regions. To improve the robustness of the reconstruction, days with less than 2 % data availability were excluded."

**Implemented 17 November** as the `--min-day-coverage` option on `preprocess.py`, applied after land pixels are removed. Days below the threshold are dropped before reconstruction and reinserted as missing afterwards, so the output keeps the original shape. The round trip is exact to 1.0e-15.

**How many days this removes from the real regions is not yet measured.** On the synthetic file it removed none, because `make_test_data.py` spreads the missing values evenly across days so every day clears 2 per cent. Real cloud cover is clustered in time, so the real count will differ. It must be read off a real run before being stated.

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

---

## C15. The chosen hyperparameters, read from the supplement

**Status: verified.** Read from the published supplement PDF on 17 November 2026, at gmd.copernicus.org/articles/19/1619/2026/gmd-19-1619-2026-supplement.pdf

Table S1, DINEOF:

| Parameter | Description | Selection range | Distribution | Optimal value |
|---|---|---|---|---|
| a | Strength of filter | 5e-3 to 5e-1 | Log-uniform | 7.6e-2 |
| P | Number of iterations | 1 to 20 | Uniform | 11 |
| SST | Use SST in reconstruction | Boolean | Uniform | False |
| CV | RMSLE on the validation dataset | | | 0.12 |

Table S2 lists eleven tuned DINCAE hyperparameters and also reports SST as False and a validation RMSLE of 0.12.

**Correction to an earlier draft.** A message drafted on 17 November asked a teammate to retrieve `sst, numit, alpha, filter_extent, rec, norm, nev` from the supplement. Those names come from the code's `params.py`, not from the supplement, and the supplement does not contain most of them. Table S1 tunes three parameters, not seven.

**One set of values, not one per region.** Both tables give a single optimal value per parameter. The hyperparameters were not tuned separately for each of their ten regions. That is directly relevant to research question 2: the original study already assumes one setting transfers across regions, and never tests it.

---

## C16. Our error compared against their published error

**Status: verified** on both sides, with limits stated.

Their reported validation error, Table S1 and Table S2: **RMSLE 0.12**.

Ours, German Bight total chlorophyll, measured 17 November 2026:

| Days | Patterns chosen | RMSLE | Runtime |
|---|---|---|---|
| 90 | 8 | 0.1135 | 8.9 s |
| 180 | 21 | 0.0806 | 46.3 s |
| 365 | 29 | 0.0774 | 133.2 s |

**What can be claimed.** Our reimplementation, run on a laptop, reaches an error comparable to and then lower than the published figure.

**What cannot be claimed.** This is not a like for like comparison. Different region, an area about eleven times smaller, a different cross-validation mask, and their 0.12 may be the error on the combined multivariate matrix rather than on chlorophyll alone. It is not evidence that our implementation is better than theirs. It is evidence that it is in the right range, which is what it was built to establish.

---

## C17. Their reconstruction applies a temporal filter, ours does not

**Status: verified** from Table S1, and a difference from our implementation.

Table S1 tunes "a, Strength of Filter" and selects 7.6e-2. DINEOF applies a filter over the time dimension, and that strength is a tuned setting in the original study.

`scripts/dineof.py` applies no temporal filter. The iteration is plain truncated SVD with the number of patterns chosen by cross-validation.

This is the same class of difference as C11. It must be stated as a known difference between our implementation and theirs, or implemented.

Their `P`, number of iterations, is 11. Our iteration runs to a convergence tolerance of 1e-4 with a cap of 100, so the two are not directly comparable, and no claim should be made that they match.

---

## C18. The in-situ dataset named in the proposal does not cover our period

**Status: verified** by enumerating the series on 17 November 2026.

The proposal named Helgoland Roads at DOI 10.1594/PANGAEA.960375, "Hydrochemistry at time series station Helgoland Roads, North Sea since 1873" (Wiltshire et al., 2024). The series holds 59 datasets. Entries 1 to 3 are multi-year ranges, entries 4 to 59 are one year each, running 1962 to 2013 and then 2021 to 2024.

**2014 to 2020 are absent.** Our satellite record is 25 April 2016 to 25 April 2019, which falls entirely inside that gap. This source cannot validate our reconstruction.

**Substitute, same station area, our period covered.** Fischer et al., hydrographical time series from the MarGate underwater observatory off Helgoland, one dataset per year:

| Year | DOI |
|---|---|
| 2016 | 10.1594/PANGAEA.942188 |
| 2017 | 10.1594/PANGAEA.935808 |
| 2018 | 10.1594/PANGAEA.934740 |
| 2019 | 10.1594/PANGAEA.927379 |

The 2017 dataset was checked in full. It reports chlorophyll a in micrograms per litre with a paired confidence column, alongside water temperature, salinity, oxygen saturation and turbidity. Hourly resolution, 78,452 rows, position 54.1833 N 7.8667 E, which lies inside our German Bight box. Micrograms per litre and the satellite product's milligrams per cubic metre are numerically identical, so no unit conversion is needed.

**Unverified and load bearing.** The station is listed at an elevation of minus 10 metres. Satellite ocean colour integrates roughly the first optical depth, which in water as turbid as the German Bight is of the order of one to three metres. If the chlorophyll sensor sits at 10 metres it is not sampling the layer the satellite observes, and any disagreement would not be evidence that the reconstruction is wrong.

The sensor depth is in a separate metadata PDF linked from the PANGAEA page. **Read it before interpreting any matchup.** Until then, do not state agreement or disagreement with in-situ data as a result.

A second unverified point: the page does not say whether chlorophyll was measured by fluorescence or by extraction. Fluorescence derived chlorophyll carries known biases against extracted values, so the method matters for how closely agreement should be expected.
