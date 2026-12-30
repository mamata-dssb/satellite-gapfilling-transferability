# Spatial and Temporal Transferability of a Satellite Gap-Filling Pipeline under Limited Computing Power

Capstone, MDSSB-CAP-01, Constructor University Bremen.
Mamata Thapa, Judith Cherono Rotich, Daniel Karumanchi. Supervisor: Prof. Dr. Adalbert Wilhelm.

## The project

Mehdipour et al. (2026) built a pipeline that fills gaps in satellite ocean colour data. Clouds and satellite track spacing leave an average of 52 per cent of chlorophyll values and 82 per cent of phytoplankton type values missing, and the pipeline reconstructs them. They published it for reuse, but ran it at AWI on high performance computers. Nobody has checked whether it runs anywhere else.

Three questions:

1. Can it be installed and run on ordinary computers, and where does it break?
2. Do settings tuned for one sea hold in another? Tested in the German Bight against an open-Atlantic control of identical size.
3. How short can the data record be before results fall apart?

Questions 2 and 3 come from the limitations section of the original paper.

## Who does what

**Judith**, reproducibility. The install attempt on her own machine, `logs/failure_log.csv`, and the cross machine benchmark.

**Mamata**, the German Bight. Data, preprocessing, the reconstruction runs, and the transfer analysis across the three regions.

**Daniel**, record length and computing cost. Timings, memory, and the DINCAE work on his Nvidia GPU.

## Layout

```
config/    region definitions and the reasoning
docs/      findings and the install guide
logs/      failure log and per-machine environment exports
scripts/   reconstruction, tests, data download
data/      gitignored, nothing here is committed
```

Their pipeline is not copied in. `scripts/fetch_reference_code.sh` clones it into `reference/`, which is gitignored.

## Scripts

| Script | What it does |
|---|---|
| `download_data.py` | Fetches a region from Copernicus Marine. `--dry-run` reports without downloading, `--one-month` fetches a short slice |
| `preprocess.py` | Opens a NetCDF and turns it into the pixels by days matrix the reconstruction needs. `--inspect` prints the file structure and missing rates |
| `dineof.py` | The gap filling itself. Iterative SVD reconstruction with the number of patterns chosen by cross validation |
| `run_reconstruction.py` | Runs the whole chain on one file and reports modes chosen, error and runtime. `--days N` limits the record length |
| `test_dineof.py` | Checks the reconstruction recovers a known number of patterns at several gap levels. Run this before trusting any result |
| `make_test_data.py` | Builds a synthetic NetCDF with the same structure as the real product, so the chain can be tested without a download |
| `experiment_record_length.py` | Research question 3. Runs the reconstruction at increasing record lengths, writes `results/record_length.csv` |
| `experiment_transfer.py` | Research question 2. Runs every variable in both regions, writes `results/transfer.csv`. `--stacked` reconstructs all six variables together in one matrix, the way the original study does |
| `transfer_penalty.py` | Research question 2, measured as a cost. Computes the whole error curve with no early stopping, then prices each region's setting in every other region |
| `experiment_seeds.py` | Repeats one reconstruction over many cross validation masks, so a spread can be reported instead of a single number |
| `analyse_transfer.py` | The statistical tests. Paired across the six variables, unpaired across masks |
| `error_breakdown.py` | Where the error sits, by month and by distance from the coast |
| `insitu_match.py` | Compares the reconstruction against MarGate in-situ chlorophyll. Splits the result into days the satellite saw and days that are entirely reconstructed |
| `make_plots.py` | The figures |
| `prepare_dincae.py` | Converts a Copernicus NetCDF into the layout DINCAE.jl requires |
| `run_dincae.jl` | Runs DINCAE with the published hyperparameters. Needs an NVIDIA GPU. Run on 24 November 2026, five epochs, 2,265,252 parameters |
| `fetch_reference_code.sh` | Clones the original pipeline into `reference/`, which is gitignored |

## Start here

```bash
bash scripts/fetch_reference_code.sh
python scripts/test_dineof.py
```

The test should print PASS. Then follow `docs/INSTALL.md`.

For data you need a free Copernicus Marine account:

```bash
copernicusmarine login
python scripts/download_data.py --region 11 --one-month --dry-run
```

## Status

**Data.** Three regions, each 4 by 3 degrees, downloaded from product version `202603`, 268 MB each, 25 April 2016 to 25 April 2019, thirteen variables, 1096 days. All three downloaded on 17 November 2026. Grid is 72 latitude by 96 longitude.

A third region was added because regions 11 and 12 differ in latitude as well as in water type. Region 13 is open ocean at the German Bight's own latitude, so the two explanations can be separated. See `config/REGIONS.md`.

**Question 2, transferability.** 365 days, all six variables, every region cropped to the same 4440 usable pixels.

| Comparison | Error difference | Patterns difference | Agreeing variables |
|---|---|---|---|
| German Bight vs Atlantic, study matched | +118 % | +233 % | 6 of 6 |
| German Bight vs Atlantic, latitude matched | +123 % | +100 % | 6 of 6 |
| Atlantic vs Atlantic, latitude only | +2.8 % | -20 % | 5 of 6, 4 of 6 |

The two open ocean boxes are five degrees of latitude apart and differ by 2.8 per cent, which is not significant on either test (Wilcoxon p = 0.094, paired t p = 0.108). The German Bight differs from both by more than 118 per cent, in the same direction for every variable. Latitude does not explain the difference.

Those figures use one cross-validation mask per variable. Repeating total chlorophyll over ten masks per region, the German Bight median error is 0.0747 against 0.0568 and 0.0559 for the two Atlantic boxes, and the distributions do not overlap: the German Bight's best mask is worse than either Atlantic's worst. See `results/seeds.csv` and `results/penalty_s*.csv`, which scans the whole error curve instead of stopping early.

**What transferring a setting costs.** The comparison above shows that each region's own optimum differs. It does not show what borrowing one costs, which is what the question asks. `scripts/transfer_penalty.py` measures that directly: it computes the cross-validation error at every pattern count from 1 to 50 with early stopping switched off, then reads off the error a region would get if it used another region's optimum. Ten masks, total chlorophyll, 365 days, twenty observations per row.

| Setting taken from | Applied to | Median extra error | Range |
|---|---|---|---|
| open ocean | German Bight | +8.8 % | +0.4 to +18.1 % |
| German Bight | open ocean | +4.7 % | +0.4 to +10.6 % |
| open ocean | the other open ocean box | +2.3 % | +0.0 to +8.5 % |

The cost is not symmetric, and taking an open ocean setting into coastal water costs nearly four times as much as moving between the two open ocean boxes. The gap between the optima is about thirteen patterns in both directions, so the asymmetry is in the cost per pattern: being thirteen short in the German Bight costs 0.77 per cent each, being thirteen over in the Atlantic control box costs 0.41 per cent each. Under-fitting is the expensive direction. The original study tuned on Area No. 9 and generalised to the other nine. The paper describes that area as having freshwater influx from coastal rivers, so it is not an open ocean area, and our measurement does not establish which direction its generalisation took for any particular area. See `results/penalty_s*.csv` and `docs/claims.md` C23.

**Question 3, record length.** German Bight total chlorophyll: RMSLE falls from 0.1135 at 90 days to 0.0659 at 1096 days, and the patterns needed rise from 8 to 48. Most of the gain arrives by 180 days. The German Bight needs more patterns than either Atlantic box at every record length, ending at 48 against 28 and 32. The pattern counts there come from the default stopping rule, which we later found halts at a local minimum in 10 of 30 checked cases, so treat them as indicative. The errors are not affected. See `docs/claims.md` C25.

**Stacking.** The original study reconstructs all six variables in one matrix. Doing that on our data was worse in 36 of 36 comparisons, across three regions and both variants, with each variable centred only and centred then rescaled. See `docs/claims.md` C11 for the scope of that result.

**Data availability, measured.**

| Region | Total chlorophyll missing | Functional types missing |
|---|---|---|
| German Bight | 74.5 % | 87.8 % |
| Atlantic control | 70.2 % | 89.0 % |

Those figures are over the whole grid including land. Over water on usable days the German Bight has more data than the Atlantic, not less.

**Code review.** Five reproducibility defects documented before anything was installed. See `docs/code-review-findings.md`. Every claim is evidenced in `docs/claims.md`.

1. The paper and the code name different sea surface temperature datasets
2. No dependency version is pinned
3. DINEOF, the main compiled dependency, is listed with a link but has no build instructions
4. The published configuration file is missing from the GitHub repository
5. A run script references a filename that was never published

Our own DINEOF implementation is in `scripts/dineof.py` and passes its test, recovering the correct number of patterns at up to 80 per cent missing data, with an error near the noise floor and about 12 times better than the baseline at every gap level.

The selected hyperparameters are published in Supplement Tables S1 and S2 of the paper rather than in the code archive.

## Sources

- Mehdipour et al. (2026), Geoscientific Model Development 19, 1619-1643. DOI 10.5194/gmd-19-1619-2026
- Pipeline code: github.com/EhsanMehdipour/PFT_gapfilling, Zenodo 10.5281/zenodo.14905369, GPL-3.0
- Technical description: Zenodo 10.5281/zenodo.21737214
- Archived reconstructions: Zenodo 10.5281/zenodo.15095368
- Satellite data: Copernicus Marine, cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D
- In-situ: MarGate observatory off Helgoland, one dataset per year, PANGAEA 10.1594/PANGAEA.942188 (2016), 10.1594/PANGAEA.935808 (2017), 10.1594/PANGAEA.934740 (2018), 10.1594/PANGAEA.927379 (2019). The Helgoland Roads hydrochemistry series 10.1594/PANGAEA.960375 has no data for 2014 to 2020, see docs/claims.md C18
- Candidate in-situ, not yet checked: Dutch monitoring at waterinfo.rws.nl
- DINEOF method: Beckers and Rixen (2003)

## Licence

Not set yet. The original pipeline is GPL-3.0, nothing from it is copied here. Settle with the supervisor before making the repository public.
