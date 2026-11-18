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

**Judith** — reproducibility. Attempt the install on her machine, keep `logs/failure_log.csv`, compare what breaks across machines.

**Mamata** — the German Bight. Data, preprocessing, the reconstruction runs, and the transfer analysis between the two regions.

**Daniel** — record length and computing cost. Timings, memory, and the GPU work on the RTX 4060.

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

**Data.** Both regions downloaded 17 November 2026 from product version `202603`, 268 MB each, 25 April 2016 to 25 April 2019, thirteen variables. Grid is 72 latitude by 96 longitude, 1096 days.

**Data availability, measured.**

| Region | Total chlorophyll missing | Functional types missing |
|---|---|---|
| German Bight | 74.5 % | 87.8 % |
| Atlantic control | 70.2 % | 89.0 % |

Both regions are close to the 52 % and 82 % averages the original study reports, and close to each other, which is what the control design needs.

**First reconstruction on real data.** German Bight, total chlorophyll, first 90 days: 4440 pixels after land removal, 47.1 % observed, 8 patterns selected, cross-validation RMSLE **0.1135**, 10 seconds.

For comparison, Sirjacobs et al. reported RMSLE between 0.09 and 0.29 for total chlorophyll in the Southern North Sea, as quoted in the original paper's discussion. Our first run sits inside that published range.

**Code review.** Five reproducibility defects documented before anything was installed. See `docs/code-review-findings.md`. Every claim is evidenced in `docs/claims.md`.

1. The paper and the code name different sea surface temperature datasets
2. No dependency version is pinned
3. DINEOF, the main compiled dependency, is absent from the install instructions
4. The published configuration file is missing from the archive
5. A run script references a filename that was never published

Our own DINEOF implementation is in `scripts/dineof.py` and passes its test, recovering the correct number of patterns at up to 79 per cent missing data.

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
