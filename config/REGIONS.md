# Regions

Append these two rows to the original `data/regions.csv`, keeping their ten above:

```
11,5.5,9.5,53.0,56.0
12,-20.0,-16.0,48.0,51.0
```

**Region 11, German Bight.** Shallow coastal shelf sea, river input from the Elbe and Weser, high suspended sediment. Optically complex water, where ocean colour algorithms are least reliable. Contains the Helgoland Roads station and reaches the Dutch coastal zone, so both candidate in-situ sources are covered.

**Region 12, open North Atlantic.** Deep water west of the shelf break, optically simple, the condition the pipeline was tuned for. Same latitude band as their region 10, so day length and season match, but far enough west to sit outside all ten of their boxes.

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

4 by 3 degrees was kept. Both regions were downloaded on 17 November 2026, 268 MB each, 1096 days, product version 202603.

Changing the size now means downloading again, and version 202603 retires on 24 November 2026, so a later download would not return the same data.
