"""Colours, fonts and small helpers of the figures."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from config import FIGURES

# Methods: fixed dates gold, decision tables aubergine; parts of the tables in tints of it
FIXED, TABLES = "#C58A00", "#54246A"
TOP_DRESSING, CROP_CALENDAR = "#B99AD6", "#7D4FA0"
INK, SOFT, PAPER = "#2A2230", "#8A8190", "#F8F5EF"
WATER, SNOW, COLD, WARM = "#5F7F92", "#CFDDE3", "#4F86A6", "#D8587F"
MORE, STRIPE = "#E3BC5E", "#F1ECE2"
METHODS = (("fixR", FIXED, "Fixed dates"), ("dtR", TABLES, "Decision tables"))
LINE = {"fixR": "-", "dtR": (0, (5, 1.4))}
CHANGE = LinearSegmentedColormap.from_list(
    "change", ["#3B1650", "#7D4FA0", "#C9B3DE", "#F8F5EF", "#EBCB7C", "#C58A00", "#7A5200"]
)
WIDTH = 7.48  # inches, two columns

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTH_STARTS = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]
MINUS = "\u2212"

NAMES = {
    "wwht": "Winter wheat",
    "trit": "Triticale",
    "canp": "Winter rapeseed",
    "barl": "Spring barley",
    "corn": "Maize",
    "sgbt": "Sugar beet",
    "mint": "Savory",
    "onio": "Onion",
    "crrt": "Carrot",
    "lett": "Leaf parsley",
}

plt.rcParams.update(
    {
        "font.family": "Arial",
        "mathtext.default": "regular",
        "font.size": 8,
        "axes.labelsize": 8,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5,
        "axes.facecolor": PAPER,
        "axes.edgecolor": "none",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "axes.axisbelow": True,
        "grid.color": "white",
        "grid.linewidth": 1.1,
        "legend.frameon": False,
        "pdf.fonttype": 42,
    }
)


def title(ax, letter, text, dy=4):
    place = {"xycoords": "axes fraction", "textcoords": "offset points", "va": "bottom"}
    ax.annotate(
        letter, (0, 1), (0, dy), fontweight="bold", fontsize=10, color=CROP_CALENDAR, **place
    )
    ax.annotate(text, (0, 1), (12, dy + 0.6), fontsize=8.5, fontweight="bold", **place)


def month_axis(ax, first, last, grid=True):
    ax.set_xticks(MONTH_STARTS)
    ax.set_xticklabels(MONTHS, ha="left")
    ax.set_xlim(first, last)
    ax.grid(grid, axis="x")


def shade_between(ax, x, fixed, tables):
    """Area between the methods: lilac where the tables give less, pale gold where they give more."""
    ax.fill_between(
        x,
        fixed,
        tables,
        where=tables <= fixed,
        color=TOP_DRESSING,
        alpha=0.38,
        lw=0,
        interpolate=True,
    )
    ax.fill_between(
        x, fixed, tables, where=tables > fixed, color=MORE, alpha=0.45, lw=0, interpolate=True
    )


def stripes(ax, n):
    for i in range(0, n, 2):
        ax.axhspan(i - 0.5, i + 0.5, color=STRIPE, lw=0, zorder=0.5)


def rounded(value):
    """Whole number, halves away from zero."""
    return int(np.sign(value) * np.floor(abs(value) + 0.5))


def signed(value, decimals=0):
    return f"{value:+.{decimals}f}".replace("-", MINUS)


def save(fig, name):
    FIGURES.mkdir(exist_ok=True)
    info = {
        "png": {"Software": None},
        "pdf": {"Creator": None, "Producer": None, "CreationDate": None},
    }
    for kind, metadata in info.items():
        fig.savefig(
            FIGURES / f"Fig{name}.{kind}",
            dpi=400,
            bbox_inches="tight",
            facecolor="white",
            pad_inches=0.03,
            metadata=metadata,
        )
    plt.close(fig)
    print(f"Figure {name}")
