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

## Layout

```
config/    region definitions and the reasoning
docs/      findings and the install guide
logs/      failure log and per-machine environment exports
scripts/   reconstruction, tests, data download
data/      gitignored, nothing here is committed
```

Their pipeline is not copied in. `scripts/fetch_reference_code.sh` clones it into `reference/`, which is gitignored.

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

Five reproducibility defects documented from reading the source, before installing anything. See `docs/week1-findings.md`.

1. The paper and the code name different sea surface temperature datasets
2. No dependency version is pinned
3. DINEOF, the main compiled dependency, is absent from the install instructions
4. The published configuration file is missing from the archive
5. A run script references a filename that was never published

Our own DINEOF implementation is in `scripts/dineof.py` and passes its test, recovering the correct number of patterns at up to 79 per cent missing data.

Open: the baseline hyperparameters are in the paper supplement, not in the code archive.

## Sources

- Mehdipour et al. (2026), Geoscientific Model Development 19, 1619-1643. DOI 10.5194/gmd-19-1619-2026
- Pipeline code: github.com/EhsanMehdipour/PFT_gapfilling, Zenodo 10.5281/zenodo.14905369, GPL-3.0
- Technical description: Zenodo 10.5281/zenodo.21737214
- Archived reconstructions: Zenodo 10.5281/zenodo.15095368
- Satellite data: Copernicus Marine, cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D
- Candidate in-situ: Dutch monitoring at waterinfo.rws.nl, Helgoland Roads at PANGAEA 10.1594/PANGAEA.960375
- DINEOF method: Beckers and Rixen (2003)

## Licence

Not yet set. The original pipeline is GPL-3.0. Nothing from it is copied here, so our scripts are not derivative works, but settle this with the supervisor before the repository is made public.
