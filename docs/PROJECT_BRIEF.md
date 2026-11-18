# Project brief

Written 18 November 2026, six days before the presentation. Everything here is
traceable to `docs/claims.md`, where each claim carries its source.

## What the project is

Mehdipour et al. (2026, GMD 19:1619-1643) published a pipeline that fills gaps
in satellite ocean colour data for total chlorophyll and five phytoplankton
functional types. They ran it at AWI on high performance computers and
published the code for reuse.

The project asks three questions, and the second one comes from the authors
themselves. The paper says hyperparameters were "fine-tuned on a
representative area and then generalised to other areas", that "Area No. 9 was
selected for this purpose", and in its limitations that "the spatial
transferability of the hyperparameter combinations needs to be tested". They
tuned on one of ten areas, applied the result to the other nine, and stated
this was never checked.

## The three questions and where the answers are

### Q1. Can it be installed and run on ordinary computers, and where does it break?

Answered on two Windows machines and one Mac.

- One Windows machine blocked `pip.exe` outright through an application
  control policy. Nothing could be installed.
- On the second, the environment built once Miniforge was installed. 245
  packages including cartopy and geopandas, and all three import checks passed.
  So the Python environment is **not** the barrier.
- Three defects in their published instructions were found by following them
  exactly. Their first command is `mamba create ...` and nothing tells you to
  install mamba. The environment that command creates contains no pip, because
  pip is not in `requirements.txt`, so their next command installed a required
  package into a different Python with no warning, and their notebooks cannot
  be opened in an IDE at all. Nothing in `requirements.txt` is version pinned,
  including Python, so the environment resolved to Python 3.14.10 while the
  archive files are dated February 2025.
- DINEOF, the compiled Fortran dependency, remains out of reach on Windows
  without a Linux subsystem, which was not installed.
- Our own implementation produces identical output on macOS ARM64 and Windows
  x86-64, including the random mask, while runtime differs by a factor of
  seven: 7.4 s against 54.5 s on the same benchmark.
- At the largest problem size, 6912 by 1096, numpy's default SVD driver failed
  to converge. A fallback to the slower `gesvd` driver resolves it.

Evidence: `docs/claims.md` C2, C3, C20, C21, C22, and `logs/failure_log.csv`.

### Q2. Do settings tuned for one sea hold in another?

Three regions, each 4 by 3 degrees, each cropped to the same 4440 usable pixels:
the German Bight, an open Atlantic box at the latitude of their region 10, and a
second open Atlantic box at the German Bight's own latitude. The third exists
because the first two differ in latitude as well as water type.

Over 365 days and all six products, German Bight error is 118 to 123 per cent
higher than in both Atlantic boxes, in the same direction for every variable.
The two Atlantic boxes differ from each other by 2.8 per cent, which is not
significant on either test. Latitude does not explain the difference.

Repeating total chlorophyll over ten cross-validation masks per region, the
median errors are 0.0747, 0.0568 and 0.0567, and the distributions do not
overlap. The German Bight's best mask is worse than either Atlantic's worst.

Within the German Bight the error is concentrated near the coast: 0.0895 within
16 km, falling to 0.0694 at 40 to 68 km.

Evidence: `results/transfer.csv`, `results/seeds.csv`,
`results/error_breakdown.csv`, `figures/transfer.png`, `figures/seeds.png`.

### Q3. How does reconstruction quality respond as the record shortens?

Fifteen runs, five record lengths in each of three regions, no run hit the
pattern ceiling.

| Days | German Bight | Atlantic, study matched | Atlantic, latitude matched |
|---|---|---|---|
| 90 | 8 / 0.1135 | 7 / 0.1286 | 7 / 0.1050 |
| 180 | 21 / 0.0807 | 13 / 0.0811 | 12 / 0.0795 |
| 365 | 29 / 0.0774 | 17 / 0.0621 | 18 / 0.0609 |
| 730 | 40 / 0.0675 | 29 / 0.0515 | 20 / 0.0570 |
| 1096 | 48 / 0.0659 | 28 / 0.0455 | 32 / 0.0507 |

Patterns first, error second. Most of the gain arrives by 180 days. The German
Bight needs more patterns than either Atlantic box at every length.

Evidence: `results/record_length_cap80.csv`, `figures/record_length.png`.

## Where everything lives

| Path | What it is |
|---|---|
| `scripts/download_data.py` | Fetches a region from Copernicus Marine. Regions 11, 12, 13 defined here |
| `scripts/preprocess.py` | NetCDF to a pixels by days matrix. Land removal, log transform, the 2 per cent day rule, variable stacking, grid cropping |
| `scripts/dineof.py` | The gap filling itself. Iterative truncated SVD, pattern count chosen by cross-validation, with the SVD fallback |
| `scripts/test_dineof.py` | Plants five known patterns and checks they are recovered at up to 80 per cent missing. Run before trusting anything |
| `scripts/make_test_data.py` | Synthetic NetCDF with the same structure as the real product, fixed seed |
| `scripts/run_reconstruction.py` | One reconstruction on one file. Used for the cross-machine benchmark |
| `scripts/experiment_transfer.py` | Question 2. Single, stacked and normalised stacked modes |
| `scripts/experiment_record_length.py` | Question 3 |
| `scripts/experiment_seeds.py` | Repeats over many cross-validation masks |
| `scripts/analyse_transfer.py` | The statistical tests, paired across variables and unpaired across seeds |
| `scripts/error_breakdown.py` | Error by month and by distance from the coast |
| `scripts/insitu_match.py` | Comparison against Helgoland MarGate measurements. Written, not yet run |
| `scripts/make_plots.py` | The three figures |
| `docs/claims.md` | Every factual claim with its source and status. The most important file in the repository |
| `docs/code-review-findings.md` | The defects found by reading their code |
| `docs/INSTALL.md` | Install instructions and the machine table |
| `config/REGIONS.md` | Why there are three regions and why two controls |
| `logs/failure_log.csv` | What failed on which machine, with exact errors |
| `results/` | Every number in the presentation |
| `figures/` | The three figures |
| `data/` | Gitignored. Three 268 MB satellite files, the in-situ data, the synthetic test file |

## Who did what

**Mamata.** Data download, preprocessing, the DINEOF implementation, all three
experiments, the statistics, the figures, the code review, and the claims file.

**Judith.** The installation attempt on her own Windows machine, both rounds.
Found that their environment has no pip, which is the strongest defect in the
project. Supplied the cross-machine benchmark and the in-situ data.

**Daniel.** Installed Julia, CUDA and DINCAE on his machine and confirmed CUDA
is functional. The DINCAE reconstruction has not been run.

## What a supervisor will ask

**Did you reproduce their method, or your own version of it?** Our own. It
follows the algorithm as described in Section 2.3.1, but it has no temporal
filter where theirs tunes one at strength 0.076, and it reconstructs variables
separately where theirs stacks them. Both differences are recorded in C11 and
C17. Our error on the German Bight is 0.066 against their published 0.12, on a
different region, so that is a sanity check and not a comparison.

**How do you know the difference is the water and not the latitude?** The third
region. Two open ocean boxes five degrees apart differ by 2.8 per cent, not
significant. Both differ from the German Bight by more than 118 per cent.

**Your error measure is the method scoring itself.** Correct, and that is the
main limitation. Every figure is cross-validation on held-out satellite data.
The in-situ comparison is written but has not been run, and even when it does
the reference has an undocumented sensor depth, uses fluorescence rather than
extraction, and is partly imputed by the data provider. It is a consistency
check, not a validation.

**Why is the pattern count a median with a range?** Because it varies with the
cross-validation mask: 17 to 31 in the German Bight across ten masks. The error
is the stable statistic and the one to quote. The two runs that chose 17
patterns also produced the two worst errors, which is consistent with them
being under-fits.

**Why did you not test more variables over many masks?** Time. The ten-mask
repeats cover chlorophyll only. The six-variable comparison uses one mask per
variable.

## Not done

DINCAE has been installed but never run. The in-situ comparison has not been
run. The reduced hyperparameter search was never written. The archived outputs
on Zenodo, 36.8 GB, were never downloaded. The temporal filter from C17 was
never implemented. Daniel's machine never attempted the Python installation, so
question 1 rests on two machines.
