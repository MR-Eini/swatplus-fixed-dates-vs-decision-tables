"""Figures 5 and 10: circular calendars of field work."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from config import RESULTS, YEARS, calendar_day
from figure_style import (
    CROP_CALENDAR,
    INK,
    METHODS,
    MINUS,
    MONTH_DAYS,
    MONTH_STARTS,
    MONTHS,
    NAMES,
    SOFT,
    WIDTH,
    save,
    title,
)

WORK = {
    "PLANT": "#E0708C",
    "END": "#1B4F6C",
    "CUT": "#1B4F6C",
    "FERT": "#C9BC4A",
    "TILLAGE": "#8D6B56",
}
LAYER = {"TILLAGE": 3.0, "FERT": 3.1, "PLANT": 3.2, "CUT": 3.3, "END": 3.3}
GROWING, RING = "#DDE2CC", "#F4EFE6"
HEAT = LinearSegmentedColormap.from_list(
    "heat", ["#FBF7F0", "#F0DDBE", "#E0AF8C", "#C97B6B", "#9A4A5C"]
)
LABEL_BOX = {"boxstyle": "round,pad=.16", "fc": "white", "ec": "none", "alpha": 0.96}
CIRCLE = np.linspace(0, 2 * np.pi, 400)


def angle(day):
    return (np.asarray(day, float) - 1) / 365 * 2 * np.pi


def text_rotation(day):
    """Text along the circle, never upside down."""
    degrees = -np.degrees(angle(day))
    return degrees + 180 if 90 < (-degrees) % 360 < 270 else degrees


def pale(color, weight=0.45):
    def parts(c):
        return np.array([int(c[i : i + 2], 16) for i in (1, 3, 5)])

    mixed = np.round(weight * parts(color) + (1 - weight) * parts(RING)).astype(int)
    return "#%02X%02X%02X" % tuple(mixed)


def circular_axes(fig, box, top):
    ax = fig.add_axes(box, projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.axis("off")
    ax.set_ylim(0, top)
    return ax


def arc(ax, first, last, y, height, **style):
    a, b = angle(first), angle(last)
    ax.bar((a + b) / 2, height, width=b - a, bottom=y - height / 2, lw=0, **style)


def tick(ax, day, y, half, width):
    """Line across a ring in the middle of a day."""
    for color, w, z in (("white", 2 * width, 4), (INK, width, 5)):
        ax.plot(
            [angle(day + 0.5)] * 2,
            [y - half, y + half],
            color=color,
            lw=w,
            zorder=z,
            solid_capstyle="butt",
        )


def ring_label(ax, y, text, size):
    ax.text(
        0,
        y,
        text,
        ha="center",
        va="center",
        fontsize=size,
        fontweight="bold",
        linespacing=1.0,
        zorder=7,
        bbox=LABEL_BOX,
    )


def heat_ring(ax, days, heat, y, height, marks, size=6.6, highest=1.0):
    edges = np.append(days, days[-1] + 1)
    ax.pcolormesh(
        angle(edges),
        [y - height / 2, y + height / 2],
        np.asarray(heat)[None, :],
        cmap=HEAT,
        vmin=0,
        vmax=highest,
        rasterized=True,
        zorder=2,
        shading="flat",
    )
    for mark in marks:
        if heat.max() < mark:
            continue
        day = np.interp(mark, heat, days)
        ax.plot([angle(day)] * 2, [y - height / 2, y + height / 2], color=INK, lw=0.8, zorder=4)
        ax.text(
            angle(day + 4.4),
            y,
            f"{mark:g}",
            rotation=text_rotation(day),
            ha="center",
            va="center",
            fontsize=size,
            zorder=5,
            color="white" if mark / highest > 0.72 else INK,
        )


def month_names(ax, radius, size):
    for start, name, length in zip(MONTH_STARTS, MONTHS, MONTH_DAYS):
        middle = start + length / 2
        ax.text(
            angle(middle),
            radius,
            name,
            ha="center",
            va="center",
            fontsize=size,
            fontweight="bold",
            rotation=text_rotation(middle),
        )


def month_lines(ax, first, last):
    for m in MONTH_STARTS:
        ax.plot([angle(m)] * 2, [first, last], color="white", lw=1, zorder=1.5)


def figure_5():
    """One year of field work: all operations of ten crops."""
    operations = {}
    for scenario, _, _ in METHODS:
        d = pd.read_csv(RESULTS / f"operations_{scenario}.csv.gz", dtype={"item": str})
        d = d[(d.main == 1) & d.crop.isin(NAMES)]
        operations[scenario] = d.assign(day=calendar_day(d.year, d.doy))
    heat = pd.read_csv(RESULTS / "heat_units_by_station.csv.gz")
    heat = heat[(heat.year >= YEARS[0]) & (heat.doy <= 365)].groupby("doy").phu_base0.mean()

    first, step, n = 5.3, 1.12, len(NAMES)
    fig = plt.figure(figsize=(WIDTH, WIDTH + 0.20))
    box = [0, 0.03, 1, WIDTH / (WIDTH + 0.20) * 0.995]
    ax = circular_axes(fig, box, first + n * step + 2.05)
    for r, crop in enumerate(list(NAMES)[::-1]):
        y = first + r * step
        ax.fill_between(CIRCLE, y - 0.47, y + 0.47, color=RING, lw=0, zorder=0)
        tables, fixed = (operations[s][operations[s].crop == crop] for s in ("dtR", "fixR"))
        sowing = tables.day[tables.kind == "PLANT"].median()
        end = tables.day[tables.kind == "END"].median()
        arc(ax, sowing, end + (365 if sowing > end else 0), y, 0.94, color=GROWING, zorder=1)
        for rule, d in tables.groupby("rule"):
            kind = d.kind.iloc[0]
            q = np.percentile(d.day, [5, 25, 75, 95])
            z = LAYER[kind]
            arc(ax, q[0], q[3] + 1, y, 0.80, color=pale(WORK[kind]), zorder=z - 1)
            arc(ax, q[1], q[2] + 1, y, 0.80, color=WORK[kind], zorder=z)
            tick(ax, fixed.day[fixed.rule == rule].median(), y, 0.47, 1.3)
        ring_label(ax, y, NAMES[crop], 7.4)
    y = first + n * step - 0.05
    marks = (0.02, 0.05, *np.round(np.arange(0.1, 1.01, 0.1), 1))
    heat_ring(ax, heat.index.to_numpy(), heat.to_numpy(), y, 0.62, marks)
    ring_label(ax, y, "Heat units", 7.4)
    month_lines(ax, first - 0.5, y - 0.4)
    month_names(ax, y + 0.85, 9)
    ax.text(
        0,
        0,
        "One year\nof field work",
        ha="center",
        va="center",
        fontsize=11,
        fontweight="bold",
        color=CROP_CALENDAR,
        linespacing=1.25,
    )
    handles = [
        Patch(color=WORK["PLANT"], label="Sowing"),
        Patch(color=WORK["END"], label="Harvest, cut"),
        Patch(color=WORK["FERT"], label="Fertiliser"),
        Patch(color=WORK["TILLAGE"], label="Tillage"),
        Patch(color=GROWING, label="Crop on the field"),
        Line2D([], [], color=INK, lw=1.4, label="Fixed date (median)"),
    ]
    fig.legend(
        handles=handles,
        ncol=6,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.018),
        handlelength=1.3,
        columnspacing=1.3,
        handletextpad=0.5,
    )
    save(fig, "5")


CLIMATE_CROPS = ["wwht", "trit", "canp", "barl", "corn", "sgbt"]
PERIOD_COLORS = {"base": "#DDD3E6", "end": "#A98CC8"}
EVENTS = {"sow": "PLANT", "end": "END"}


def warm_calendar(ax, first, step):
    """Inner half of each ring: 1994-2020; outer half: 2072-2098."""
    dates = pd.read_csv(RESULTS / "climate_date_quantiles.csv")
    dates = dates.set_index(["period", "scenario", "crop", "event"])
    for r, crop in enumerate(CLIMATE_CROPS[::-1]):
        y = first + r * step
        ax.fill_between(CIRCLE, y - 0.77, y + 0.77, color=RING, lw=0, zorder=0)
        for period, shift in (("base", -0.385), ("end", 0.385)):
            q = {e: dates.loc[(period, "dtR", crop, e)] for e in EVENTS}
            sowing, end = q["sow"].q50, q["end"].q50
            last = end + (365 if sowing > end else 0)
            arc(ax, sowing, last, y + shift, 0.72, color=PERIOD_COLORS[period], zorder=1)
            for event, kind in EVENTS.items():
                x = q[event]
                arc(ax, x.q5, x.q95 + 1, y + shift, 0.72, color=pale(WORK[kind]), zorder=2)
                arc(ax, x.q25, x.q75 + 1, y + shift, 0.72, color=WORK[kind], zorder=3)
        for event in EVENTS:
            tick(ax, dates.q50[("base", "fixR", crop, event)], y, 0.80, 1.5)
        ring_label(ax, y, NAMES[crop].replace("Winter r", "Winter\nr"), 6.9)


def figure_10():
    """Sowing and harvest with decision tables in a warmer climate, RCP8.5."""
    first, step = 5.6, 1.75
    y = first + len(CLIMATE_CROPS) * step - 0.02
    height, size = 5.62, 5.05
    fig = plt.figure(figsize=(WIDTH, height))
    ax = circular_axes(fig, [-0.012, 0.045, size / WIDTH, size / height], y + 2.0)
    warm_calendar(ax, first, step)
    heat = (
        pd.read_csv(RESULTS / "climate_heat_units.csv").groupby(["period", "doy"]).phu_base0.mean()
    )
    for period, shift in (("base", -0.40), ("end", 0.28)):
        x = heat.loc[period]
        marks = (0.1, 0.25, 0.5, 0.75, 1.0, 1.25)
        heat_ring(ax, x.index.to_numpy(), x.to_numpy(), y + shift, 0.60, marks, 6, 1.38)
    ring_label(ax, y - 0.06, "Heat units", 6.9)
    month_lines(ax, first - 0.8, y - 0.75)
    month_names(ax, y + 1.18, 8.4)
    ax.text(
        0,
        0,
        "inner half\n1994\u20132020\n\nouter half\n2072\u20132098",
        ha="center",
        va="center",
        fontsize=7.6,
        fontweight="bold",
        color=CROP_CALENDAR,
        linespacing=1.2,
    )
    fig.text(0, 0.985, "a", fontsize=10, fontweight="bold", color=CROP_CALENDAR, va="top")
    fig.text(
        0.022,
        0.982,
        "Sowing and harvest with decision tables",
        fontsize=8.5,
        fontweight="bold",
        va="top",
    )

    d = pd.read_csv(RESULTS / "climate_dates.csv")
    d = d[(d.rcp == 85) & (d.scenario == "dtR") & d.test.isna()]
    d = d.set_index(["period", "crop", "model"])[["sow", "end"]]
    moved = d.loc["end"] - d.loc["base"]
    b = fig.add_axes([0.775, 0.19, 0.222, 0.70])
    title(b, "b", "Days moved", 5)
    position, ticks = 0, []
    for event, name in (("end", "Harvest"), ("sow", "Sowing")):
        color = WORK[EVENTS[event]]
        b.text(
            -71, position - 0.62, name, fontsize=7.6, fontweight="bold", va="center", clip_on=False
        )
        for crop in CLIMATE_CROPS:
            v = moved.loc[crop][event]
            line = [position] * 2
            b.plot([v.min(), v.max()], line, color=color, lw=5, alpha=0.32, solid_capstyle="round")
            b.plot([0, v.mean()], line, color=color, lw=1.1, alpha=0.8)
            b.plot(v.mean(), position, "o", color=color, mec="white", mew=0.7, ms=6.4, zorder=4)
            ticks.append((position, NAMES[crop]))
            position += 1
        position += 1
    b.axvline(0, color=SOFT, lw=1)
    b.set_ylim(position - 1.4, -1.05)
    b.set_xlim(-74, 34)
    b.set_yticks([t for t, _ in ticks])
    b.set_yticklabels([name for _, name in ticks])
    b.set_xticks([-60, -40, -20, 0, 20])
    b.set_xticklabels([f"{x}".replace("-", MINUS) for x in (-60, -40, -20, 0, 20)])
    b.grid(True, axis="x")
    b.set_xlabel("earlier  \u25c4  days  \u25ba  later", family=["Arial", "DejaVu Sans"])
    handles = [
        Patch(color=WORK["PLANT"], label="Sowing"),
        Patch(color=WORK["END"], label="Harvest"),
        Patch(color=PERIOD_COLORS["base"], label="Crop on the field, 1994\u20132020"),
        Patch(color=PERIOD_COLORS["end"], label="Crop on the field, 2072\u20132098"),
        Line2D([], [], color=INK, lw=1.5, label="Fixed date"),
    ]
    fig.legend(
        handles=handles,
        ncol=5,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.012),
        handlelength=1.3,
        columnspacing=1.3,
        handletextpad=0.5,
    )
    save(fig, "10")
