"""Figure 1: steps of the study and the daily check of a decision table."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon

from figure_style import CROP_CALENDAR, FIXED, INK, PAPER, SOFT, TABLES, WATER, WIDTH, save

DARK = "#1E1608"
HEIGHT = 7.86


class Chart:
    def __init__(self):
        self.fig = plt.figure(figsize=(WIDTH, HEIGHT))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(-0.02, WIDTH + 0.02)
        self.ax.set_ylim(0, HEIGHT)
        self.ax.set_facecolor("white")
        self.ax.axis("off")

    def frame(self, x, y, w, h, color, edge="none", width=1.0, radius=0.07, zorder=3):
        style = f"round,pad=0,rounding_size={radius}"
        self.ax.add_patch(
            FancyBboxPatch((x, y), w, h, boxstyle=style, fc=color, ec=edge, lw=width, zorder=zorder)
        )

    def box(
        self, x, y, w, h, title, body="", color="white", edge=WATER, ink=INK, small=7.5, big=8.7
    ):
        self.frame(x, y, w, h, color, edge, 1.1 if edge != "none" else 1)
        centre = {"ha": "center", "color": ink, "zorder": 4}
        if body:
            text_height = 0.155 + (body.count("\n") + 1) * 0.135
            top = y + h / 2 + text_height / 2
            self.ax.text(x + w / 2, top, title, va="top", fontsize=big, fontweight="bold", **centre)
            self.ax.text(
                x + w / 2, top - 0.175, body, va="top", fontsize=small, linespacing=1.28, **centre
            )
        else:
            self.ax.text(
                x + w / 2,
                y + h / 2,
                title,
                va="center",
                fontsize=big,
                fontweight="bold",
                linespacing=1.25,
                **centre,
            )

    def arrow(self, start, end, color=INK, width=1.2):
        p = np.array([start, end], float)
        self.ax.plot(p[:, 0], p[:, 1], color=color, lw=width, solid_capstyle="butt", zorder=2)
        d = (p[1] - p[0]) / np.hypot(*(p[1] - p[0]))
        side = np.array([-d[1], d[0]]) * 0.048
        head = [p[1], p[1] - d * 0.10 + side, p[1] - d * 0.10 - side]
        self.ax.add_patch(Polygon(head, closed=True, fc=color, ec="none", zorder=5))

    def heading(self, y, letter, text):
        self.ax.text(0, y, letter, fontsize=10, fontweight="bold", color=CROP_CALENDAR, va="top")
        self.ax.text(0.17, y - 0.015, text, fontsize=8.5, fontweight="bold", va="top")


def steps(chart):
    ax, left, right, margin = chart.ax, 0.32, WIDTH - 0.1, 0.08
    middle = (left + right) / 2
    chart.heading(HEIGHT - 0.03, "a", "Steps of the study")
    names = ["Input", "Dates", "Present\nclimate", "Warmer\nclimate", "Results"]
    heights, gap = [0.72, 0.90, 0.90, 0.72, 0.72], 0.18
    y, top = [], HEIGHT - 0.27
    for i, (name, h) in enumerate(zip(names, heights)):
        top -= h
        y.append(top)
        chart.frame(0, top, WIDTH, h, "#EFE9DE" if i % 2 else "#F6F2EA", radius=0.08, zorder=0)
        ax.text(
            0.15,
            top + h / 2,
            name,
            rotation=90,
            ha="center",
            va="center",
            fontsize=7.8,
            fontweight="bold",
            color=SOFT,
            linespacing=1.05,
        )
        if i < len(names) - 1:
            corners = [(middle - 0.17, top - 0.035), (middle + 0.17, top - 0.035)]
            corners.append((middle, top - gap + 0.035))
            ax.add_patch(Polygon(corners, closed=True, fc=SOFT, ec="none", zorder=5))
        top -= gap

    def row(i, entries, small=7.5):
        w = (right - left - 0.12 * (len(entries) - 1)) / len(entries)
        for k, (title, body) in enumerate(entries):
            x = left + k * (w + 0.12)
            chart.box(x, y[i] + margin, w, heights[i] - 2 * margin, title, body, small=small)

    row(
        0,
        [
            (
                "Catchment model (SWAT+)",
                "10,240 land units, soils, tile drains,\nobserved and simulated daily weather",
            ),
            ("Crop rotation", "order of the crops on each field,\nrepeated every nine years"),
            (
                "Field work",
                "operations, dates and amounts from\nfarmers and agricultural organisations",
            ),
        ],
    )

    w = (right - left - 1.0) / 2
    h = heights[1] - 2 * margin
    chart.box(
        left,
        y[1] + margin,
        w,
        h,
        "Fixed dates",
        "one date for each operation, crop and field,\nused every time the crop returns",
        FIXED,
        "none",
        DARK,
        7.8,
        9.2,
    )
    chart.box(
        right - w,
        y[1] + margin,
        w,
        h,
        "Decision tables",
        "one set of rules for each crop,\nchecked every day on every field (b)",
        TABLES,
        "none",
        "white",
        7.8,
        9.2,
    )
    ax.text(
        middle,
        y[1] + heights[1] / 2,
        "same crops\nsame operations\nsame amounts",
        ha="center",
        va="center",
        fontsize=7.4,
        style="italic",
        linespacing=1.3,
    )

    w = (right - left - 0.36) / 4
    scenarios = (
        ("Fixed dates", False, False),
        ("Decision tables (all)", True, True),
        ("Top-dressing only", True, False),
        ("Crop calendar only", False, True),
    )
    for i, (name, dressing, calendar) in enumerate(scenarios):
        x = left + i * (w + 0.12)
        chart.frame(x, y[2] + margin, w, heights[2] - 2 * margin, "white", WATER, 1.1)
        ax.text(
            x + w / 2,
            y[2] + heights[2] - margin - 0.07,
            name,
            ha="center",
            va="top",
            fontsize=8.7,
            fontweight="bold",
            zorder=4,
        )
        half = (w - 0.24) / 2
        for k, (text, by_table) in enumerate(
            (("top-\ndressing", dressing), ("crop\ncalendar", calendar))
        ):
            u = x + 0.09 + k * (half + 0.06)
            color = TABLES if by_table else FIXED
            chart.frame(u, y[2] + margin + 0.09, half, 0.35, color, radius=0.05, zorder=4)
            ax.text(
                u + half / 2,
                y[2] + margin + 0.265,
                text,
                ha="center",
                va="center",
                fontsize=6.9,
                color="white" if by_table else DARK,
                linespacing=1.15,
                zorder=5,
            )
    ax.text(
        middle + 0.28,
        y[2] - gap / 2,
        "six parameter sets for each, 2006\u20132022",
        fontsize=7.2,
        va="center",
        ha="left",
        style="italic",
    )

    row(
        3,
        [
            ("18 climate series", "RCP2.6, RCP4.5 and RCP8.5,\nsix climate models for each"),
            ("Three periods", "1994\u20132020, 2039\u20132065\nand 2072\u20132098"),
            (
                "Same dates, same rules",
                "fixed dates and decision tables\nas in the present climate",
            ),
            (
                "Tests for RCP8.5",
                "moved fixed dates, other limits,\nlater cultivars, constant CO$_2$",
            ),
        ],
        small=7,
    )
    row(
        4,
        [
            ("Fields", "dates, yield, water balance,\nnitrogen losses"),
            ("River", "stream flow and nitrate load\nat the outlet"),
            ("Check with measurements", "discharge at one station,\nnitrate at two stations"),
        ],
    )
    return y[-1]


def daily_check(chart, top):
    ax = chart.ax
    chart.heading(top, "b", "How a decision table finds the day of an operation")
    upper, lower, h = top - 0.60, 0.02, 0.32
    middle, tall = (upper + lower + h) / 2, 0.86
    chart.box(1.05, upper, WIDTH - 1.15, h, "Wait until the next day", color="#E4DCEF", edge="none")
    chart.box(
        1.05,
        lower,
        WIDTH - 1.15,
        h,
        "Do the operation (once a year)",
        color=TABLES,
        edge="none",
        ink="white",
    )
    questions = [
        ("Latest date\nreached?", "yes", None),
        ("Earliest date\nreached and\nheat units above\nlower limit?", None, "no"),
        ("Soil temperature\nright?\nCrop ripe?", None, "no"),
        ("Heat units\nabove\nupper limit?", "yes", None),
        ("Rain below 1 mm\nand soil drier\nthan field\ncapacity?", "yes", "no"),
    ]
    gap = 0.27
    w = (WIDTH - 1.15 - 4 * gap) / 5
    x = [1.05 + i * (w + gap) for i in range(5)]
    chart.box(0, middle - 0.43, 0.80, 0.86, "Each day,\neach field:\nnext\noperation", big=7.6)
    chart.arrow((0.80, middle), (x[0], middle))
    for i, (u, (text, down, up)) in enumerate(zip(x, questions)):
        k = 0.13
        corners = [
            (u, middle),
            (u + k, middle + tall / 2),
            (u + w - k, middle + tall / 2),
            (u + w, middle),
            (u + w - k, middle - tall / 2),
            (u + k, middle - tall / 2),
        ]
        ax.add_patch(
            Polygon(
                corners,
                closed=True,
                fc=PAPER,
                ec=CROP_CALENDAR,
                lw=1.2,
                zorder=3,
                joinstyle="round",
            )
        )
        centre = u + w / 2
        ax.text(
            centre, middle, text, ha="center", va="center", fontsize=7.4, linespacing=1.22, zorder=4
        )
        if down:
            chart.arrow((centre, middle - tall / 2), (centre, lower + h + 0.01), TABLES, 1.6)
            ax.text(
                centre + 0.06,
                (middle - tall / 2 + lower + h) / 2,
                down,
                fontsize=7.6,
                fontweight="bold",
                color=TABLES,
                va="center",
            )
        if up:
            chart.arrow((centre, middle + tall / 2), (centre, upper - 0.01), "#9C86B8", 1.6)
            ax.text(
                centre + 0.06,
                (middle + tall / 2 + upper) / 2,
                up,
                fontsize=7.6,
                fontweight="bold",
                color="#7B639B",
                va="center",
            )
        if i < 4:
            chart.arrow((u + w, middle), (x[i + 1], middle))
            ax.text(
                u + w + gap / 2 - 0.02,
                middle + 0.075,
                "no" if i in (0, 3) else "yes",
                fontsize=7,
                fontweight="bold",
                ha="center",
                va="bottom",
            )


def figure_1():
    chart = Chart()
    bottom = steps(chart)
    daily_check(chart, bottom - 0.17)
    save(chart.fig, "1")
