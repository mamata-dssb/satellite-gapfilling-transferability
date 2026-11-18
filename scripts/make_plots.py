"""Build the figures for the presentation from the result CSVs.

Writes PNGs into figures/. Each figure is skipped with a message if its CSV is
not there yet, so this can be run at any point.

    python scripts/make_plots.py
    python scripts/make_plots.py --days 365

Runs that hit the mode ceiling are drawn as hollow markers, because those are
not optima and should not be read as if they were.
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median as median_of

import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    raise SystemExit("matplotlib is needed for this script. Install it with:\n"
                     "    pip install matplotlib")

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans"],
    "font.size": 13,
})

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SECOND = "#52514e"
INK_MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"

COLOURS = {"german_bight": "#2a78d6",
           "atlantic_control": "#eb6834",
           "atlantic_lat_matched": "#1baf7a"}
LABELS = {"german_bight": "German Bight",
          "atlantic_control": "Atlantic, study matched",
          "atlantic_lat_matched": "Atlantic, latitude matched"}
# Two lines, so three region names fit side by side on an axis.
SHORT_LABELS = {"german_bight": "German\nBight",
                "atlantic_control": "Atlantic\nstudy matched",
                "atlantic_lat_matched": "Atlantic\nlatitude matched"}

VARIABLE_ORDER = ["CHL", "DIATO", "DINO", "HAPTO", "GREEN", "PROKAR"]


def read(path):
    with open(path) as handle:
        return list(csv.DictReader(handle))


def hit_ceiling(row):
    return "max_modes" in row and row["modes"] == row["max_modes"]


def style(ax):
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(1.0)
    ax.tick_params(colors=INK_MUTED, labelsize=12, length=0)


def new_figure(width, height):
    fig = plt.figure(figsize=(width, height), facecolor=SURFACE)
    return fig


def save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {path}")


def plot_record_length(rows, out):
    """Error and pattern count against record length, one panel each.

    Two panels rather than two y-axes on one. A dual axis chart invites the
    reader to compare two scales that have nothing to do with each other.
    """
    fig = new_figure(13, 5.4)
    panels = [
        (fig.add_subplot(1, 2, 1), "cv_rmsle", "Cross-validation RMSLE",
         "Longer records reconstruct better",
         "Most of the gain arrives by 180 days"),
        (fig.add_subplot(1, 2, 2), "modes", "Patterns selected",
         "The coast needs more patterns at every record length",
         "Patterns the reconstruction needs to describe the water"),
    ]

    by_region = defaultdict(list)
    for r in rows:
        by_region[r["region"]].append(r)

    for ax, field, ylabel, title, subtitle in panels:
        style(ax)

        if field == "modes":
            caps = {int(r["max_modes"]) for r in rows if hit_ceiling(r)}
            for cap in caps:
                ax.axhspan(cap, cap * 1.35, color=GRID, alpha=0.55, zorder=1)
                ax.axhline(cap, color=AXIS, linewidth=1.5,
                           linestyle=(0, (4, 3)), zorder=2)
                ax.annotate("search stopped here, true value unknown",
                            (0.015, cap), xycoords=("axes fraction", "data"),
                            textcoords="offset points", xytext=(0, 9),
                            color=INK_MUTED, fontsize=11, va="bottom")

        for region in sorted(by_region, key=lambda r: r != "german_bight"):
            series = sorted(by_region[region], key=lambda r: int(r["days"]))
            x = [int(r["days"]) for r in series]
            y = [float(r[field]) for r in series]
            colour = COLOURS.get(region, INK_SECOND)

            ax.plot(x, y, color=colour, linewidth=2, zorder=3,
                    label=LABELS.get(region, region))
            for r, xi, yi in zip(series, x, y):
                capped = hit_ceiling(r)
                ax.plot([xi], [yi], marker="o", markersize=7, zorder=4,
                        color=colour,
                        markerfacecolor=SURFACE if capped else colour,
                        markeredgecolor=colour, markeredgewidth=2)
            if x:
                ax.annotate(LABELS.get(region, region), (x[-1], y[-1]),
                            textcoords="offset points", xytext=(10, 0),
                            color=colour, fontsize=13, fontweight="bold",
                            va="center")

        ax.set_xscale("log")
        ax.set_xticks([90, 180, 365, 730, 1096])
        ax.set_xticklabels(["90", "180", "365", "730", "1096"])
        ax.set_xlabel("Days of record", color=INK_SECOND, fontsize=13)
        ax.set_ylabel(ylabel, color=INK_SECOND, fontsize=13)
        ax.set_title(title, color=INK, fontsize=16, loc="left", pad=26,
                     fontweight="bold")
        ax.annotate(subtitle, (0, 1.0), xycoords="axes fraction",
                    textcoords="offset points", xytext=(0, 8),
                    color=INK_SECOND, fontsize=12, va="bottom")
        ax.margins(x=0.26)

    if any(hit_ceiling(r) for r in rows):
        fig.text(0.5, -0.03,
                 "Hollow markers reached the search limit. "
                 "The true value is higher and was not measured.",
                 ha="center", color=INK_MUTED, fontsize=11)

    fig.tight_layout()
    save(fig, out)


def plot_transfer(rows, out, days):
    """One dumbbell per variable: the two regions joined by a rule.

    The gap is the message, so the eye should land on the connecting line
    rather than on two separate bar heights.
    """
    rows = [r for r in rows if r.get("mode", "single") == "single"]
    if days is not None:
        rows = [r for r in rows if int(r["days"]) == days]

    by_variable = defaultdict(dict)
    for r in rows:
        by_variable[r["variable"]][r["region"]] = r

    present = sorted({r["region"] for r in rows},
                     key=lambda x: (x != "german_bight", x))
    variables = [v for v in VARIABLE_ORDER if len(by_variable.get(v, {})) > 1]
    variables += sorted(v for v in by_variable
                        if v not in VARIABLE_ORDER and len(by_variable[v]) > 1)
    if not variables:
        print("transfer: no variable has more than one region yet, skipping")
        return

    fig = new_figure(11, 0.45 * len(variables) + 2.0)
    panels = [
        (fig.add_subplot(1, 2, 1), "cv_rmsle", "Cross-validation RMSLE",
         "Error by variable"),
        (fig.add_subplot(1, 2, 2), "modes", "Patterns selected",
         "Patterns needed by variable"),
    ]

    for ax, field, xlabel, title in panels:
        style(ax)
        ax.grid(True, axis="x", color=GRID, linewidth=0.8)
        ax.grid(False, axis="y")

        for i, variable in enumerate(variables):
            pair = by_variable[variable]
            values = {reg: float(row[field]) for reg, row in pair.items()}
            # One rule spanning every region present, then a dot per region.
            ax.plot([min(values.values()), max(values.values())], [i, i],
                    color=AXIS, linewidth=2, zorder=2, solid_capstyle="round")
            for region, value in values.items():
                capped = hit_ceiling(pair[region])
                colour = COLOURS.get(region, INK_SECOND)
                # A surface coloured ring keeps overlapping dots readable,
                # which matters most where two regions agree closely.
                ax.plot([value], [i], marker="o", markersize=9, zorder=4,
                        color=colour,
                        markerfacecolor=SURFACE if capped else colour,
                        markeredgecolor=colour if capped else SURFACE,
                        markeredgewidth=2 if capped else 1.5)

        ax.set_yticks(range(len(variables)))
        ax.set_yticklabels(variables, color=INK_SECOND, fontsize=10)
        ax.invert_yaxis()
        ax.set_xlabel(xlabel, color=INK_SECOND, fontsize=10)
        ax.set_title(title, color=INK, fontsize=11, loc="left", pad=10)
        ax.margins(x=0.14, y=0.08)

    handles = [plt.Line2D([], [], marker="o", linestyle="", markersize=8,
                          color=COLOURS.get(r, INK_SECOND),
                          label=LABELS.get(r, r))
               for r in present]
    legend = fig.legend(handles=handles, loc="upper center", ncol=2,
                        frameon=False, fontsize=11, bbox_to_anchor=(0.5, 1.07))
    for text in legend.get_texts():
        text.set_color(INK_SECOND)

    fig.tight_layout()
    save(fig, out)


def plot_seeds(rows, out):
    """Every run as its own dot, with the median marked.

    With ten runs per region a box plot would hide the sample behind a
    summary. The dots are the evidence that the two groups separate.
    """
    by_region = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_region[r["region"]]["cv_rmsle"].append(float(r["cv_rmsle"]))
        by_region[r["region"]]["modes"].append(float(r["modes"]))

    regions = sorted(by_region, key=lambda r: r != "german_bight")
    if not regions:
        print("seeds: nothing to plot, skipping")
        return

    fig = new_figure(13, 4.6)
    panels = [
        (fig.add_subplot(1, 2, 1), "cv_rmsle", "Cross-validation RMSLE",
         "Error across cross-validation masks"),
        (fig.add_subplot(1, 2, 2), "modes", "Patterns selected",
         "Patterns across cross-validation masks"),
    ]

    for ax, field, ylabel, title in panels:
        style(ax)
        ax.grid(True, axis="y", color=GRID, linewidth=0.8)
        ax.grid(False, axis="x")

        for i, region in enumerate(regions):
            values = by_region[region][field]
            colour = COLOURS.get(region, INK_SECOND)
            spread = np.linspace(-0.09, 0.09, len(values)) if len(values) > 1 \
                else [0.0]
            for j, value in enumerate(values):
                ax.plot([i + spread[j]], [value],
                        marker="o", markersize=7, color=colour, alpha=0.75,
                        markeredgecolor=SURFACE, markeredgewidth=1, zorder=3)
            median = median_of(values)
            ax.plot([i - 0.2, i + 0.2], [median, median], color=colour,
                    linewidth=2.5, zorder=4, solid_capstyle="round")
            # Above the line rather than beside it, so three medians on one
            # axis cannot collide with each other.
            text = f"{median:.4f}" if median < 1 else f"{median:g}"
            ax.annotate(text, (i, median), textcoords="offset points",
                        xytext=(0, 9), ha="center", color=INK_SECOND,
                        fontsize=12, fontweight="bold")

        ax.set_xticks(range(len(regions)))
        ax.set_xticklabels([SHORT_LABELS.get(r, LABELS.get(r, r))
                            for r in regions], color=INK_SECOND, fontsize=12)
        ax.set_ylabel(ylabel, color=INK_SECOND, fontsize=12)
        ax.set_title(title, color=INK, fontsize=14, loc="left", pad=12,
                     fontweight="bold")
        ax.margins(x=0.18, y=0.20)

    fig.tight_layout()
    save(fig, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record-length", type=Path,
                        default=Path("results/record_length.csv"))
    parser.add_argument("--transfer", type=Path,
                        default=Path("results/transfer.csv"))
    parser.add_argument("--seeds", type=Path, default=Path("results/seeds.csv"))
    parser.add_argument("--days", type=int, default=None,
                        help="restrict the transfer figure to one record length")
    parser.add_argument("--out", type=Path, default=Path("figures"))
    args = parser.parse_args()

    if args.record_length.exists():
        plot_record_length(read(args.record_length),
                           args.out / "record_length.png")
    else:
        print(f"{args.record_length} not found, skipping that figure")

    if args.transfer.exists():
        plot_transfer(read(args.transfer), args.out / "transfer.png", args.days)
    else:
        print(f"{args.transfer} not found, skipping that figure")

    if args.seeds.exists():
        plot_seeds(read(args.seeds), args.out / "seeds.png")
    else:
        print(f"{args.seeds} not found, skipping that figure")


if __name__ == "__main__":
    main()
