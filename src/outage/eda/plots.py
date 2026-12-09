"""Shared figure style so all EDA figures look like one set (report + slides, light background).

Colours: fixed categorical order, validated for colour-vision deficiency (dataviz validator, light mode:
all checks pass; 4 of 5 hues are below 3:1 contrast on white, so every chart also has a legend /
direct labels and its numbers are in a CSV table). A district keeps the same colour in every figure.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]   # blue, orange, aqua, yellow, magenta
TEXT, TEXT_2, GRID = "#191919", "#666666", "#e6e6e6"
DISTRICTS = ["Achimota", "Dansoman", "Kaneshie", "Mampong", "Kwabenya"]   # fixed order = fixed colour
DISTRICT_COLOR = dict(zip(DISTRICTS, SERIES))
YEAR_COLOR = {2018: "#9c9c9c", 2019: SERIES[0], 2020: SERIES[1]}


def style() -> None:
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 160, "font.size": 10,
        "axes.edgecolor": GRID, "axes.labelcolor": TEXT_2, "axes.titlecolor": TEXT, "axes.titlesize": 11,
        "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "xtick.color": TEXT_2, "ytick.color": TEXT_2,
        "legend.frameon": False, "lines.linewidth": 2,
    })


def figure(w: float = 7.5, h: float = 3.6):
    style()
    return plt.subplots(figsize=(w, h), layout="constrained")


def label_line_end(ax, x, y, text: str, color: str) -> None:
    """Direct label at the end of a line (text in text ink; a small coloured marker carries identity)."""
    ax.plot([x], [y], "o", ms=5, color=color)
    ax.annotate(text, (x, y), xytext=(6, 0), textcoords="offset points", va="center", fontsize=9, color=TEXT)


def save(fig, out_dir: Path, name: str) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    f = out_dir / f"{name}.png"
    fig.savefig(f, facecolor="white")
    plt.close(fig)
    return f
