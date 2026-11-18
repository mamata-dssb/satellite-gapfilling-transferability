# Regions

Append these three rows to the original `data/regions.csv`, keeping their ten above:

```
11,5.5,9.5,53.0,56.0
12,-20.0,-16.0,48.0,51.0
13,-20.0,-16.0,53.0,56.0
```

**Region 11, German Bight.** Shallow coastal shelf sea, river input from the Elbe and Weser, high suspended sediment. Optically complex water, where ocean colour algorithms are least reliable. Contains the Helgoland Roads station and reaches the Dutch coastal zone, so both candidate in-situ sources are covered.

**Region 12, open North Atlantic, study matched.** Deep water west of the shelf break, optically simple, the condition the pipeline was tuned for. Same latitude band as their region 10, so day length and season match theirs, but far enough west to sit outside all ten of their boxes.

**Region 13, open North Atlantic, latitude matched.** Same longitudes as region 12, moved north to 53 to 56 degrees so it sits at the same latitude as the German Bight. Still deep open ocean, about 350 km west of Ireland.

## Why there are two controls

Region 12 was chosen to match the original study's region 10. That was the right choice for comparing against their published numbers, but it left a hole: region 12 sits at 48 to 51 north and the German Bight sits at 53 to 56 north.

Five degrees of latitude means different day length, different timing of the spring bloom and a different cloud regime. So any difference measured between the German Bight and region 12 has two candidate explanations, the water and the latitude, and the design cannot separate them.

Region 13 closes that. It is open ocean like region 12 but at the German Bight's latitude.

| Comparison | What it isolates |
|---|---|
| German Bight against region 12 | Confounded. Coastal water and latitude vary together |
| German Bight against region 13 | Coastal against open ocean, latitude held fixed |
| Region 12 against region 13 | Latitude alone, both open ocean |

The third comparison is the useful one. If regions 12 and 13 behave the same, latitude does not matter here and the German Bight difference is about the water.

Added 17 November 2026, after the first results showed the German Bight needing far more patterns than region 12 and the latitude confound was noticed.

## Why both boxes are the same size

If only the German Bight were run and it reconstructed badly, three explanations would fit equally well: coastal water is harder, the settings do not transfer, or the box is simply too small.

The third is real. Their regions are about eleven times the area of ours:

| Region | Size | Pixels at 4 km | After the 5 pixel edge cut |
|---|---|---|---|
| Their region 10 | 14.1 by 9.4 deg | 392 by 260 | 382 by 250 |
| Our 11 and 12 | 4.0 by 3.0 deg | 111 by 83 | 101 by 73 |

DINEOF works by finding shared patterns, so a smaller box holds less to find. Identical dimensions remove that explanation and leave the water as the only difference.

If anyone changes one box, change both.

## Settled

4 by 3 degrees was kept. Regions 11 and 12 were downloaded on 17 November 2026, 268 MB each, 1096 days, product version 202603. Region 13 must be downloaded from the same version before it retires on 24 November 2026, otherwise it cannot be compared with the other two.

Changing the size now means downloading everything again, and after the retirement date a download would not return the same data.

## Land

Region 11 loses 2472 of its 6912 pixels to land, leaving 4440. Regions 12 and 13 are open ocean and lose none. Equal sized boxes therefore do not give equal sized matrices, so the experiments crop the open ocean regions down to the German Bight's usable pixel count. See `--match-pixels` in `scripts/experiment_transfer.py`.
