"""Figures 11 and 12: river nitrate in a warmer climate and its causes."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from config import PERIODS, RCPS, RESULTS
from figure_style import (
    CROP_CALENDAR,
    FIXED,
    INK,
    LINE,
    METHODS,
    MINUS,
    MONTH_DAYS,
    MONTH_STARTS,
    MORE,
    SOFT,
    TABLES,
    TOP_DRESSING,
    WIDTH,
    month_axis,
    save,
    shade_between,
    signed,
    title,
)

RCP_COLORS = {26: "#E9A9BB", 45: "#D8587F", 85: "#8C1D45"}
RCP_NAMES = {26: "RCP2.6", 45: "RCP4.5", 85: "RCP8.5"}
MARKERS = {"base": "o", "mid": "s", "end": "D"}
PERIOD_NAMES = {"base": "1994\u20132020", "mid": "2039\u20132065", "end": "2072\u20132098"}


def load_by_pathway(ax, d, first):
    """Load of the river in the three periods, mean and range of six climate models."""
    x, fine = np.arange(3), np.linspace(0, 2, 201)
    load = {
        "fixR": d.groupby("period").load_fixed.agg(["mean", "min", "max"]).loc[list(PERIODS)],
        "dtR": d.groupby("period").load.agg(["mean", "min", "max"]).loc[list(PERIODS)],
    }
    shade_between(ax, fine, *(np.interp(fine, x, load[s]["mean"]) for s in ("fixR", "dtR")))
    for (s, color, name), shift in zip(METHODS, (-0.045, 0.045)):
        y = load[s]
        ax.vlines(x + shift, y["min"], y["max"], color=color, lw=4.5, alpha=0.25)
        ax.plot(x + shift, y["mean"], color=color, lw=1.9, ls=LINE[s], zorder=3, label=name)
        ax.plot(x + shift, y["mean"], "o", color=color, mec="white", mew=0.8, ms=6, zorder=4)
    ax.set_ylim(0, 440)
    ax.set_xlim(-0.3, 2.42)
    ax.set_xticks(x)
    ax.set_xticklabels(PERIOD_NAMES.values(), fontsize=7)
    ax.grid(True, axis="y")
    difference = d.groupby("period").difference.mean()
    for i, period in enumerate(PERIODS):
        value = difference[period]
        ax.annotate(
            f"{signed(value, 0 if abs(value) >= 1 else 1)} %",
            (i, max(load[s]["max"].iloc[i] for s in load)),
            (0, 5),
            textcoords="offset points",
            ha="center",
            fontsize=7.4,
            fontweight="bold",
        )
    if first:
        ax.set_ylabel("Nitrate load at the outlet (t N yr$^{-1}$)")
        ax.legend(loc="upper left", bbox_to_anchor=(-0.02, 1.0))
    else:
        ax.set_yticklabels([])


def effect_and_warming(ax, d):
    slope, intercept = np.polyfit(d.warming, d.difference, 1)
    x = np.linspace(0, d.warming.max(), 50)
    ax.axhspan(-14, 0, color=TOP_DRESSING, alpha=0.20, lw=0)
    ax.axhspan(0, 28, color=MORE, alpha=0.16, lw=0)
    ax.axhline(0, color=INK, lw=0.9)
    ax.plot(x, slope * x + intercept, color=INK, lw=1.2, ls=(0, (5, 3)), alpha=0.75, zorder=2)
    print(f"  slope {slope:.2f} % per degC, zero at {-intercept / slope:.2f} degC")
    side = {26: -0.10, 45: 0, 85: 0.10}  # the baselines are all at 0 degC
    for t in d.itertuples():
        shift = side[t.rcp] if t.period == "base" else 0
        ax.plot(
            t.warming + shift,
            t.difference,
            MARKERS[t.period],
            color=RCP_COLORS[t.rcp],
            mec="white",
            mew=0.7,
            ms=6.2,
            zorder=3,
        )
    ax.set_ylim(-14, 28)
    ax.set_xlim(-0.28, 4.6)
    ax.grid(True)
    ax.set_xlabel("Warming since 1994\u20132020 (\u00b0C)")
    ax.set_ylabel("Tables against fixed dates (%)")
    note = {"ha": "right", "fontsize": 7.4, "style": "italic"}
    ax.text(4.55, -12.6, "less nitrate with the tables", **note)
    ax.text(4.55, 25.6, "more nitrate with the tables", **note)
    handles = [
        Line2D(
            [], [], marker="o", ls="", color=RCP_COLORS[r], mec="white", ms=6.4, label=RCP_NAMES[r]
        )
        for r in RCPS
    ]
    handles += [
        Line2D(
            [], [], marker=MARKERS[p], ls="", color=SOFT, mec="white", ms=6.2, label=PERIOD_NAMES[p]
        )
        for p in PERIODS
    ]
    ax.legend(
        handles=handles,
        ncol=2,
        loc="upper left",
        bbox_to_anchor=(-0.01, 0.99),
        handletextpad=0.1,
        columnspacing=0.8,
    )


def rise_since_baseline(ax, d, top=340):
    ax.fill_between([0, top], [0, top], [top, top], color=MORE, alpha=0.16, lw=0)
    ax.fill_between([0, top], [0, 0], [0, top], color=TOP_DRESSING, alpha=0.20, lw=0)
    ax.plot([0, top], [0, top], color=INK, lw=0.9)
    load = d.set_index(["rcp", "model", "period"])[["load_fixed", "load"]]
    for (rcp, model, period), v in load.iterrows():
        if period == "base":
            continue
        fixed, tables = 100 * (v / load.loc[(rcp, model, "base")] - 1)
        color = RCP_COLORS[rcp]
        ax.plot([fixed, fixed], [fixed, tables], color=color, lw=1, alpha=0.55, zorder=2)
        ax.plot(fixed, tables, MARKERS[period], color=color, mec="white", mew=0.7, ms=6.2, zorder=3)
    ax.set_xlim(-16, top)
    ax.set_ylim(-16, top)
    ax.set_aspect("equal", "box")
    ax.grid(True)
    ax.set_xticks(range(0, 301, 100))
    ax.set_yticks(range(0, 301, 100))
    ax.set_xlabel("Rise with fixed dates (%)")
    ax.set_ylabel("Rise with decision tables (%)")
    ax.text(
        262, 240, "equal rise", rotation=45, ha="center", va="center", fontsize=7.4, style="italic"
    )


def figure_11():
    """River nitrate in a warmer climate."""
    d = pd.read_csv(RESULTS / "climate_effect.csv")
    d = d[d.test == "main"]
    fig = plt.figure(figsize=(WIDTH, 6.2))
    grid = fig.add_gridspec(2, 1, height_ratios=[1, 1.28], hspace=0.30)
    upper = grid[0].subgridspec(1, 3, wspace=0.06)
    lower = grid[1].subgridspec(1, 2, wspace=0.24, width_ratios=[1.25, 1])
    for j, rcp in enumerate(RCPS):
        ax = fig.add_subplot(upper[j])
        load_by_pathway(ax, d[d.rcp == rcp], j == 0)
        title(ax, "abc"[j], RCP_NAMES[rcp])
    ax = fig.add_subplot(lower[0])
    effect_and_warming(ax, d)
    title(ax, "d", "Effect of the tables and warming")
    ax = fig.add_subplot(lower[1])
    rise_since_baseline(ax, d)
    title(ax, "e", "Rise since 1994\u20132020")
    save(fig, "11")


TESTS = [
    ("Fixed dates, moved", None),
    ("Harvest moved", "shifted_harvest"),
    ("Autumn sowing moved", "shifted_sowing"),
    ("All operations moved", "shifted_all"),
    ("Decision tables", None),
    ("Main rules", "main"),
    ("Main rules, constant CO$_2$", "co2_400"),
    ("Autumn sowing at a soil 2 \u00b0C warmer", "soil_warmer"),
    ("Autumn sowing at a soil 2 \u00b0C colder", "soil_colder"),
    ("Later cultivars, half", "cultivar_half"),
    ("Later cultivars, full", "cultivar_full"),
    ("Later cultivars, full, and warmer soil", "cultivar_full_soil_warmer"),
]


def test_results(ax):
    """Difference in river nitrate in 2072-2098 for each test, RCP8.5."""
    d = pd.read_csv(RESULTS / "climate_effect.csv")
    d = d[(d.rcp == 85) & (d.period == "end")]
    y, ticks = 0, []
    for name, test in TESTS:
        if test is None:
            y += 0.25
            ax.annotate(
                name,
                (0, y),
                (-6, 0),
                xycoords=("axes fraction", "data"),
                textcoords="offset points",
                ha="right",
                va="center",
                fontsize=7.8,
                fontweight="bold",
            )
            y += 0.92
            continue
        v = d.difference[d.test == test]
        color = FIXED if test.startswith("shifted") else TABLES
        ax.plot([v.min(), v.max()], [y, y], color=color, lw=7, alpha=0.25, solid_capstyle="round")
        ax.plot(v, [y] * len(v), "o", ms=3.6, color=color, mec="white", mew=0.4, alpha=0.9)
        mean = v.mean()
        ax.plot(
            [mean] * 2, [y - 0.33, y + 0.33], color=color, lw=3, solid_capstyle="round", zorder=4
        )
        ax.annotate(
            f"{signed(mean)} %",
            (v.max(), y),
            (9, 0),
            textcoords="offset points",
            va="center",
            fontsize=7.6,
            fontweight="bold",
        )
        ticks.append((y, name))
        y += 0.92
    ax.axvline(0, color=INK, lw=0.9)
    ax.set_ylim(y - 0.4, -0.35)
    ax.set_yticks([t for t, _ in ticks])
    ax.set_yticklabels([name for _, name in ticks])
    ax.set_xlim(-8, 34)
    ax.set_xticks(range(-5, 31, 5))
    ax.set_xticklabels([f"{x}".replace("-", MINUS) for x in range(-5, 31, 5)])
    ax.grid(True, axis="x")
    ax.set_xlabel("River nitrate in 2072\u20132098 against fixed dates of today (%)")
    handles = [
        Line2D(
            [], [], marker="o", ls="", color=SOFT, mec="white", ms=4.6, label="One climate model"
        ),
        Line2D([], [], color=SOFT, lw=3, label="Mean"),
    ]
    ax.legend(handles=handles, loc="lower right", ncol=1)


def figure_12():
    """Bare soil, monthly change of the load, and tests, RCP8.5."""
    bare = pd.read_csv(RESULTS / "climate_bare_soil.csv")
    monthly = pd.read_csv(RESULTS / "climate_monthly.csv")
    monthly = monthly[monthly.rcp == 85]
    days = np.arange(1, 366)
    middle = np.array(MONTH_STARTS) + np.array(MONTH_DAYS) / 2 - 0.5

    fig = plt.figure(figsize=(WIDTH, 7.1))
    upper = fig.add_gridspec(
        2,
        2,
        left=0.065,
        right=1,
        top=0.98,
        bottom=0.475,
        height_ratios=[1, 0.82],
        hspace=0.36,
        wspace=0.05,
    )
    lower = fig.add_gridspec(1, 1, left=0.285, right=1, top=0.405, bottom=0.05)
    for j, period in enumerate(("base", "end")):
        a, c = fig.add_subplot(upper[0, j]), fig.add_subplot(upper[1, j])
        share = {
            s: bare[(bare.period == period) & (bare.scenario == s)]
            .groupby("doy")
            .bare.agg(["mean", "min", "max"])
            for s in ("fixR", "dtR")
        }
        shade_between(a, days, share["fixR"]["mean"], share["dtR"]["mean"])
        for s, color, name in METHODS:
            y = share[s]
            a.fill_between(days, y["min"], y["max"], color=color, alpha=0.20, lw=0)
            a.plot(days, y["mean"], color=color, lw=1.8, ls=LINE[s], label=name)
        a.set_ylim(0, 100)
        title(a, "ab"[j], f"{PERIOD_NAMES[period]}: land without a crop")

        load = monthly[monthly.period == period]
        load = load.pivot(index="month", columns=["scenario", "model"], values="no3_load")
        change = load["dtR"] - load["fixR"]
        mean = change.mean(axis=1)
        colors = [CROP_CALENDAR if v < 0 else "#D9AE4A" for v in mean]
        c.bar(middle, mean, width=21, color=colors, zorder=2)
        c.vlines(middle, change.min(axis=1), change.max(axis=1), color=INK, lw=1.1, zorder=3)
        c.axhline(0, color=SOFT, lw=0.8)
        c.set_ylim(-11, 24)
        title(c, "cd"[j], "Change in river nitrate")
        for ax in (a, c):
            month_axis(ax, 1, 366)
            ax.tick_params(axis="x", labelsize=7)
            ax.grid(True)
            if j:
                ax.set_yticklabels([])
        if j == 0:
            a.set_ylabel("Arable land (%)")
            c.set_ylabel(f"Tables {MINUS} fixed (t N month$^{{-1}}$)")
            a.legend(loc="upper right")
            fig.align_ylabels([a, c])
    ax = fig.add_subplot(lower[0])
    test_results(ax)
    title(ax, "e", "Dates and rules changed one by one")
    save(fig, "12")
