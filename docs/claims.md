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

## C4. The final configuration is not published anywhere

**Status: verified against the published archive.**

`3_3_processing (DINEOF_final).py` reads its settings from:

```python
json_file_path = 'random/json/9_11.json'
```

Four candidate paths were requested from the GitHub repository and all returned 404.

**Resolved 18 November 2026** by downloading the Zenodo archive, DOI 10.5281/zenodo.14905369. The record holds a single file, `PFT_gapfilling-v0.1.0.zip`, 6.1 MB, md5 `c1f507f5d56e512987928dddf38fcc36`, which matched the downloaded copy, so this is the published archive unaltered.

The archive contains **36 files and no `.json` file of any kind**. There is no `random/` directory. The only matches for "random" are four script filenames containing `random_search`.

So the configuration that `3_3_processing (DINEOF_final).py` reads to produce the published reconstructions was never published, in the repository or in the archive. The three tuned values are recoverable from Supplement Table S1, see [C15](#c15-the-chosen-hyperparameters-read-from-the-supplement), but the file itself does not exist publicly and nothing states what else it held.

**Three other defects were re-checked against the same archive and all hold:**

- C2, `requirements.txt` contains exactly thirteen entries and no version number. `pylr2` is not among them.
- C1, `params.py` line 7 names `METOFFICE-GLO-SST-L4-NRT-OBS-SST-V2`, the near real time product, while the paper names the reprocessed one.
- C3, the README does list DINEOF, at line 12, as a link to github.com/aida-alvera/DINEOF, with no build instructions. This confirms the correction already recorded in C3.

---

## C5. Reported runtimes

**Status: verified.** The paper, Section 2.3:

> "DINEOF computations were executed on a system equipped with AMD Rome Epyc 7702 processors. Each DINEOF training run (a full cycle of model training) during the development phase averaged 17 h, with durations ranging from 12 to 24 h. DINCAE computations were carried out on an Nvidia A100 GPU. On average, each DINCAE training run during the development phase took approximately 15 h, with durations ranging from 6 to 28 h."

**Correct phrasing:** 17 hours is the average per DINEOF *training run during the development phase*, when hyperparameters were being searched. It is not the time for a single final reconstruction of one region. An earlier draft said "17 hours per region for the original runs", which misstates it.

---

## C6. Our implementation's runtime

**Status: verified on real data.** German Bight total chlorophyll, 4440 pixels after land removal, on a MacBook Pro with an Apple M4, 18 November 2026. Taken from `results/record_length_cap80.csv`.

| Days | Patterns | Runtime |
|---|---|---|
| 90 | 8 | 8.7 s |
| 180 | 21 | 45.5 s |
| 365 | 29 | 136.6 s |
| 730 | 40 | 542.8 s |
| 1096 | 48 | 1395.1 s |

Three years of a 4 by 3 degree region takes 23 minutes on a laptop. The original study reports 12 to 24 hours per DINEOF training run on AMD Rome Epyc 7702 processors, but that figure covers a hyperparameter search over a region about eleven times larger, so the two are not directly comparable. See [C5](#c5-reported-runtimes) and [C7](#c7-region-sizes).

Peak memory was not recorded in these runs.

For the cross machine benchmark on identical synthetic input, see [C20](#c20-the-same-input-gives-the-same-answer-on-three-machines).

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

## C11. The original study stacks all six variables, and on our data that is worse

**Status: verified, and a difference from our implementation.** The paper, Section 2.3.1:

> "In our study, the input matrix was constructed by combining multiple datasets of TChl a and five PFTs, resulting in the extended matrix Xe"

They stack all six variables into one tall matrix and reconstruct them together, so a pattern visible in diatoms can help fill a gap in chlorophyll.

**Implemented 17 November.** `preprocess.load_stacked` builds the stacked matrix and `experiment_transfer.py --stacked` reconstructs it in one run, scoring each variable separately. Each variable is centred on its own mean before stacking, otherwise the offset between variables dominates the leading pattern. Single variable mode is still the default, so the two can be compared.

Correctness is verified. Stacking then splitting returns each variable unchanged to 2.2e-16, and both command line paths run end to end.

**Measured on the real data, 18 November 2026.** Stacked reconstruction was run alongside single variable reconstruction for all six variables in all three regions, 365 days, pixel matched, in two variants: centred only, and centred then divided by each variable's standard deviation. From `results/transfer.csv`.

Single variable reconstruction was better in **18 of 18** comparisons against plain stacking and **18 of 18** against normalised stacking. 36 of 36 in total. Lowest error in each row is in bold.

| Region | Variable | Single | Stacked | Stacked, normalised |
|---|---|---|---|---|
| german_bight | CHL | **0.0774** | 0.1308 | 0.1133 |
| german_bight | DIATO | **0.3827** | 0.3919 | 0.4066 |
| german_bight | DINO | **0.3004** | 0.3167 | 0.3296 |
| german_bight | HAPTO | **0.3001** | 0.3311 | 0.3430 |
| german_bight | GREEN | **0.1941** | 0.2530 | 0.2503 |
| german_bight | PROKAR | **0.0752** | 0.1061 | 0.0936 |
| atlantic_control | CHL | **0.0567** | 0.0808 | 0.0815 |
| atlantic_control | DIATO | **0.1316** | 0.1576 | 0.1582 |
| atlantic_control | DINO | **0.1120** | 0.1355 | 0.1361 |
| atlantic_control | HAPTO | **0.1469** | 0.1651 | 0.1690 |
| atlantic_control | GREEN | **0.0985** | 0.1244 | 0.1178 |
| atlantic_control | PROKAR | **0.0503** | 0.0616 | 0.0593 |
| atlantic_lat_matched | CHL | **0.0537** | 0.0778 | 0.0780 |
| atlantic_lat_matched | DIATO | **0.1207** | 0.1406 | 0.1409 |
| atlantic_lat_matched | DINO | **0.1090** | 0.1285 | 0.1293 |
| atlantic_lat_matched | HAPTO | **0.1361** | 0.1751 | 0.1778 |
| atlantic_lat_matched | GREEN | **0.1007** | 0.1242 | 0.1206 |
| atlantic_lat_matched | PROKAR | **0.0499** | 0.0643 | 0.0623 |

**Why.** Stacking forces one pattern count on all six variables. german_bight: stacked 10, normalised 11, single chlorophyll 29; atlantic_control: stacked 6, normalised 6, single chlorophyll 16; atlantic_lat_matched: stacked 7, normalised 7, single chlorophyll 17. Chlorophyll is starved to accommodate five sparser variables, and normalising changes which variable dominates without changing that the budget is shared.

Normalised stacking beat plain stacking in only 7 of 18 comparisons, so rescaling does not systematically help either.

**Scope.** This is our implementation of stacking, on our three regions, at 365 days, with one cross-validation mask per run. It does not show that the original study's multivariate approach fails on their regions. It shows that on this data, reconstructing each variable separately was better every time.

---

## C12. Days with very little data are excluded

**Status: verified.** The paper, Section 2.2.2:

> "The original satellite datasets initially spanned 1095 days across all regions. To improve the robustness of the reconstruction, days with less than 2 % data availability were excluded."

**Implemented 17 November** as the `--min-day-coverage` option on `preprocess.py`, applied after land pixels are removed. Days below the threshold are dropped before reconstruction and reinserted as missing afterwards, so the output keeps the original shape. The round trip is exact to 1.0e-15.

**Measured on the real data, 17 November 2026**, with `python scripts/preprocess.py <file> --min-day-coverage 0.02`:

| Region | Days dropped of 1096 | Share | Days left |
|---|---|---|---|
| German Bight | 227 | 20.7 % | 869 |
| Atlantic control | 264 | 24.1 % | 832 |
| Atlantic, latitude matched | 319 | 29.1 % | 777 |

The rule is not cosmetic. It removes a fifth to nearly a third of the record before any reconstruction starts.

The coastal region loses the fewest days and the open ocean regions lose the most, which is consistent with the German Bight having more usable observations over water than either Atlantic box.

The filter is off by default in the region comparison. Each region loses a different set of days to it, which would put the regions on different calendar windows and introduce a difference that is not the water. It is not wired into `experiment_record_length.py` or `experiment_seeds.py` at all.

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

Ours, German Bight total chlorophyll, one cross-validation mask (seed 42), measured 18 November 2026:

| Days | Patterns chosen | RMSLE | Runtime |
|---|---|---|---|
| 90 | 8 | 0.1135 | 8.7 s |
| 180 | 21 | 0.0807 | 45.5 s |
| 365 | 29 | 0.0774 | 136.6 s |
| 730 | 40 | 0.0675 | 542.8 s |
| 1096 | 48 | 0.0659 | 1395.1 s |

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

**Resolved 18 November 2026** by reading the four original metadata PDFs supplied with the data, not a summary of them.

| Question | Answer | Source |
|---|---|---|
| Measurement method | Fluorescence. Three instruments: two Sea and Sun CTD 90 / Cyclops7 and one Seapoint fluorometer | Sensors section, 2017 PDF |
| Water depth | About 10 m, varying with tide | Abstract, 2017 PDF |
| Chlorophyll sensor depth below surface | Not stated anywhere in the PDFs | checked in all four |
| Station position | N 54 11.594 / E 007 52.762, which is 54.193 N 7.879 E, inside our German Bight box | Location section |

**Three limits that follow, all of which must be stated with any result.**

1. Fluorescence, not laboratory extraction. Fluorescence derived chlorophyll carries known biases against extracted values.
2. The sensor depth is undocumented. The observatory sits in about 10 m of water and the PDFs also describe a separate profiling system that runs from 10 m to the surface, without saying which the chlorophyll sensors are on. Satellite ocean colour sees roughly the first optical depth, which in water this turbid is of the order of one to three metres.
3. The published values are not raw measurements. The processing section describes imputing missing lead sensor data with the Amelia R package, predicting lead sensor values by multiple linear regression from the other sensors, and publishing a kernel density mean that blends the real sensor at weight 1 with predicted values at weight 0.7. Some of the in-situ chlorophyll is therefore itself gap filled.

**A trap in the quality column.** Every value carries a confidence number and 3147 of 21499 are exactly zero. Zero does not mean the value is exact. The PDF states that when only one sensor is available, no confidence is computed. A filter of the form `confidence <= threshold` keeps every one of those and treats the least characterised values as the best. `insitu_match.py` excludes them.

**Coverage.** 794 of our 1096 days have in-situ chlorophyll, median 1.36 micrograms per litre. Micrograms per litre and the satellite product's milligrams per cubic metre are numerically identical.

**What this data can and cannot be used for.** It supports a consistency check: correlation, bias, and whether the reconstruction tracks real blooms. It does not support a claim that the reconstruction is accurate, because the reference has an undocumented depth offset, a different measurement principle, and partial imputation of its own.

---

## C19. The original study tuned on one area, generalised to all ten, and says so

**Status: verified.** Read from the published paper PDF on 18 November 2026, at gmd.copernicus.org/articles/19/1619/2026/gmd-19-1619-2026.pdf

The paper, on hyperparameter selection:

> "To optimise efficiency, hyperparameters were fine-tuned on a representative area and then generalised to other areas."

> "Area No. 9 was selected for this purpose due to its dynamic features, including freshwater influx from coastal rivers and moderate phytoplankton levels, which enable the algorithm to better capture fluctuations compared to oligotrophic regions."

The paper, in its own limitations:

> "the spatial transferability of the hyperparameter combinations needs to be tested."

The study covers ten areas, classified from the PS113 vessel locations.

**Why this is the most important claim in the file.** It is the justification for research question 2 and it comes from the authors themselves. They tuned on one area, applied the result to nine others, and stated that whether this transfers was not tested. Our question 2 is that test.

**A correction to an earlier assertion.** `docs/code-review-findings.md` previously stated that `random/json/9_11.json` means "area 9, experiment 11, the configuration the paper says was tuned on area 9". The filename reading was an inference with no evidence behind it, and it was written as fact. The area 9 claim is now supported, but by the paper's own sentences above and not by the filename. Quote the paper, not the filename.

See also [C15](#c15-the-chosen-hyperparameters-read-from-the-supplement), which shows the supplement reporting one optimal value per parameter rather than one per region. The two findings agree and were reached independently.

---

## C20. The same input gives the same answer on three machines

**Status: verified** on 18 November 2026, on synthetic input, one run per machine.

`make_test_data.py --days 90` generates its data from a fixed seed, and `run_reconstruction.py` draws its cross-validation mask from another fixed seed, so every machine processes a byte-identical file with an identical mask. Each person ran the same two commands on their own machine.

| Machine | OS | Architecture | Runtime |
|---|---|---|---|
| MacBook Pro, Apple M4 | macOS | ARM64 | **7.4 s** |
| HP, Intel i5-10310U, 4 cores | Windows 11 Pro | x86-64 | **54.5 s** |
| Linux cloud container used for development | Linux | x86-64 | 33.0 s |

Every scientific output was identical on all three:

| Quantity | Value |
|---|---|
| Matrix | 8631 pixels by 90 days |
| Observed | 25.1 % |
| Cells held out for scoring | 5844 |
| Patterns selected | 5 |
| Cross-validation RMSLE | 0.0622 |

The held-out cell count is produced by the random mask, so its agreement shows the random number stream is reproduced identically too, not just the arithmetic.

**What this supports.** Two operating systems and two CPU architectures produce the same answer from the same input. Runtime varies by a factor of 7.4 between the fastest and slowest machine while the result does not change.

**What this does not support.** It is one run per machine on synthetic data, not on the satellite product. It tests our implementation, not the original pipeline, which did not install on either student machine. It does not show that any other DINEOF implementation would agree with ours.

**A correction.** An earlier comparison in this project claimed the MacBook was about 1.8 times slower than the development container. That compared a 365 day run on real data against a 365 day run on synthetic data of a different size, which is not a comparison. On identical input the MacBook is 4.5 times faster.
---

## C21. The default SVD driver fails to converge at our largest problem size

**Status: verified** by the failure and by the fix, 18 November 2026.

Reconstructing the latitude matched Atlantic region over the full 1096 day record, a 6912 by 1096 matrix, raised:

```
numpy.linalg.LinAlgError: SVD did not converge
```

inside `_iterate` in `scripts/dineof.py`. How far into the run it failed was not recorded. The same region at 90, 180, 365 and 730 days completed normally, as did both other regions at 1096 days, so it appeared only at the largest size.

The numpy documentation for `linalg.svd` states under Notes:

> "The decomposition is performed using LAPACK routine `_gesdd`."

and under Raises:

> "LinAlgError: If SVD computation does not converge."

`scipy.linalg.svd` accepts `lapack_driver="gesvd"`, the older QR iteration routine, which is slower and converges in cases where the divide and conquer routine does not.

**Fix.** `_svd` in `scripts/dineof.py` now tries numpy first and falls back to `gesvd` on `LinAlgError`. It also raises a clear error if the matrix holds non-finite values, which would mean the iteration had diverged rather than the solver having failed.

Checked on a random 300 by 80 matrix: both drivers return the same singular values to machine precision, and `scripts/test_dineof.py` still recovers the correct pattern count at every gap level after the change.

**Why this belongs in research question 1.** The failure appeared only at the largest problem size and only on real data. It is not a defect in the method or in the original pipeline, and it would not be seen by anyone testing on a small subset. It is the kind of obstacle a reproduction attempt meets on an ordinary machine.

---

## C22. The documented environment cannot run the next documented command

**Status: verified** on a second machine, 18 November 2026, recorded in `logs/failure_log.csv`.

Their README gives these two steps in order:

```
mamba create --name PFT_gapfilling -c conda-forge --file requirements.txt
pip install git+https://github.com/OceanOptics/pylr2.git
```

`requirements.txt` holds thirteen entries and `pip` is not among them, see [C2](#c2-no-dependency-in-the-python-environment-is-version-pinned). The environment is therefore created without pip:

> `C:\Users\judit\miniforge3\envs\PFT_gapfilling\python.exe: No module named pip`

The second command still succeeds, because it runs whichever pip is on PATH. On the machine tested that was the system Python 3.12, so pylr2 0.1.1 was installed outside the environment that needs it. Nothing reported a problem.

`pylr2` provides the Type II regression used in their matchup validation. Following the published instructions exactly leaves it absent from the environment that runs that validation, and the failure surfaces much later as an import error with no obvious cause.

**A second, independent consequence, 18 November 2026.** Opening the first preprocessing notebook in PyCharm with that environment selected failed before any cell ran:

```
ImportError: No module named pip
Process finished with exit code 4
```

PyCharm installs its own notebook support package with pip. With no pip in the environment, their notebooks cannot be run from that IDE at all. So one omission from `requirements.txt` produces two unrelated failures: a required package silently installed into the wrong interpreter, and the published notebooks unable to start.

**A related consequence of C2.** The environment resolved to **Python 3.14.10**. The files in the Zenodo archive are dated 21 February 2025. `requirements.txt` pins nothing, including the Python version, so the solver supplied whatever was newest at install time. Which interpreter the authors used is not recorded anywhere we have found, so a reproduction cannot match it. Whether their code runs under 3.14 is not yet known.

**Two smaller findings from the same attempt.**

- `mamba activate` fails with "Shell not initialized" until `mamba shell init` is run. `conda activate` works. The error message explains the fix, so this costs time rather than blocking.
- The environment itself builds correctly. 245 packages resolved, including cartopy and geopandas, and all three import checks in Section 6 of `docs/INSTALL.md` passed.

**What this changes about research question 1.** The Python environment is not the barrier. It builds. The barriers are that the first command names a tool the instructions never tell you to install, that the resulting environment cannot run the second command as written, and that DINEOF remains out of reach on Windows without a Linux subsystem.


---

## C23. What transferring a pattern count costs, measured

**Status: verified, 19 November 2026, ten cross-validation masks per region.**

`experiment_transfer.py` answers a nearby question. It lets each region find its own optimum and compares the results, which shows that the optima differ. Research question 2 asks what transferring one costs, and that is a different quantity.

`scripts/transfer_penalty.py` measures it. For each region it computes the cross-validation error at every pattern count from 1 to 50 with early stopping switched off, so the whole curve exists, then reads the penalty off that curve:

```
penalty = error_B(k_A) / error_B(k_B) - 1
```

where k_A is region A's own optimum. Total chlorophyll, 365 days, every region cropped to 4440 pixels, masks from seeds 0 to 9.

| Applied to | Setting borrowed from | Median | Range |
|---|---|---|---|
| german_bight | atlantic_control | +8.8 % | +0.4 to +16.0 % |
| german_bight | atlantic_lat_matched | +8.4 % | +2.1 to +18.1 % |
| atlantic_lat_matched | german_bight | +6.0 % | +0.4 to +10.6 % |
| atlantic_control | german_bight | +4.0 % | +0.7 to +10.3 % |
| atlantic_lat_matched | atlantic_control | +3.8 % | +0.0 to +8.5 % |
| atlantic_control | atlantic_lat_matched | +1.2 % | +0.0 to +5.6 % |

Grouped by direction, twenty observations each: open ocean into coastal +8.8 per cent, coastal into open ocean +4.7 per cent, open ocean into the other open ocean box +2.3 per cent.

**Own optima over the same ten masks.** german_bight 28.5 patterns, range 24 to 32. atlantic_control 15.5, range 14 to 26. atlantic_lat_matched 18.5, range 13 to 25.

**Why the cost is not symmetric.** The gap between the coastal and open ocean optima is about thirteen patterns in both directions, but the cost per pattern is not the same. Ten patterns too few costs 0.77 per cent each in the German Bight and 2.66 per cent each in atlantic_control. Ten too many costs 0.78 and 0.41 per cent each. Under-fitting is the expensive direction, and borrowing an open ocean setting for coastal water under-fits.

**Single mask check.** An earlier run on seed 42 alone, in `results/transfer_penalty.csv`, gave +10.3 and +9.2 per cent into the German Bight, +1.6 and +4.8 per cent into the two open ocean boxes, and +0.8 and +2.3 per cent between them. The ordering matches the ten mask medians.

**What this does not establish.** The measurement is on our implementation, not theirs, and on one variable. The paper states that the hyperparameters were tuned on Area No. 9 and generalised to the other nine, see C19. The paper describes that area as having freshwater influx from coastal rivers, so it is not an open ocean area. Our result says what that choice costs on our regions. It does not measure what it cost on theirs.

Files: `results/penalty_s0.csv` to `results/penalty_s9.csv`, the matching `_curves.csv` files, `logs/penalty_seeds.txt`, `results/transfer_penalty.csv`.


---

## C24. The in-situ comparison does not validate anything

**Status: verified, 18 November 2026.**

`scripts/insitu_match.py` compares the German Bight reconstruction against hourly chlorophyll from the MarGate underwater observatory off Helgoland. Total chlorophyll, 1096 days, a 3 by 3 box of grid cells around the station, with the confidence filter described in C18.

The station at 54.1932 N, 7.8794 E falls on the grid cell centred at 54.1875 N, 7.8958 E. 12171 hourly values kept of 21499, leaving 858 days. The reconstruction used 48 patterns at a cross-validation RMSLE of 0.0659.

| Group | Days | r | Median bias, log10 | RMS, log10 |
|---|---|---|---|---|
| observed | 377 | +0.061 | +0.301 | 0.495 |
| filled | 322 | +0.057 | +0.274 | 0.520 |
| all | 699 | +0.084 | +0.282 | 0.507 |

`observed` means the satellite saw the station that day, so that group measures the product rather than the gap filling. `filled` means the value is entirely reconstructed, so it is the only group that tests the gap filling.

**The correlation is 0.06 in every group, which is effectively zero.** This does not validate the reconstruction, and nothing in this project should be presented as externally validated. The limits of the reference are set out in C18: undocumented sensor depth, fluorescence rather than extraction, and values partly imputed by the provider.

**The one statement it does support.** `observed` and `filled` are indistinguishable from each other on all three statistics. So the gap filling introduces no disagreement with the in-situ record beyond what the satellite product already carries. That is a weak result and it is the only one supported here.

The 48 patterns above were chosen by the default stopping rule, which C25 shows is unreliable.

Files: `results/insitu_match.csv`, `logs/insitu.txt`.


---

## C25. The standard stopping rule lands on a local minimum in 10 of 30 cases

**Status: verified, 19 November 2026, 30 paired comparisons.**

`scripts/dineof.py` chooses the number of patterns the way DINEOF is normally described: add one pattern at a time and stop when the cross-validation error gets worse. The default is `patience=2`, so it stops after two consecutive worse scores and reports the best count seen so far.

`scripts/transfer_penalty.py` instead computes the error at every count from 1 to 50 with early stopping switched off. Running both on the same regions, masks and data gives 30 paired comparisons: total chlorophyll, 365 days, seeds 0 to 9.

**The early stopping rule missed a better optimum in 10 of 30 cases.**

| Region | Missed | Of |
|---|---|---|
| atlantic_lat_matched | 6 | 10 |
| german_bight | 2 | 10 |
| atlantic_control | 2 | 10 |

The two German Bight cases matter most, because they are the two masks previously described in `docs/PROJECT_BRIEF.md` as under-fits:

| Seed | Patterns, early stop | Patterns, full curve | Error, early stop | Error, full curve |
|---|---|---|---|---|
| 5 | 17 | 32 | 0.08308 | 0.07794 |
| 7 | 17 | 24 | 0.07953 | 0.07670 |

Those two runs were not under-fitting the data. The search gave up. The largest error overstatement across all 30 comparisons is 6.6 per cent, on german_bight seed 5.

**What this changes.** None of `experiment_transfer.py`, `experiment_record_length.py`, `experiment_seeds.py`, `error_breakdown.py`, `insitu_match.py` or `run_reconstruction.py` overrides `patience`, so every pattern count they report is a local minimum rather than a global one, and every error they report is an upper bound.

The effect on medians is small. Over ten masks the German Bight median error is 0.0747 either way and atlantic_control is 0.05683 either way. atlantic_lat_matched moves from 0.0567 to 0.05591. The German Bight pattern count range narrows from 17 to 31 down to 24 to 32.

So the Q2 and Q3 conclusions stand, including the non-overlapping distributions, and it is the pattern counts that should be read as indicative rather than exact.

**Not fixed in the code.** `patience` is still 2 by default and the experiment scripts do not expose it. Changing that means re-running the affected experiments, which was not done before the presentation.

Files: `results/seeds.csv`, `results/penalty_s0.csv` to `results/penalty_s9.csv`.
