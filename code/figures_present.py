"""Figures 3, 4, 6-9 and S1-S3: dates, water, nitrogen and yield in the present climate."""

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import TwoSlopeNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.ndimage import gaussian_filter1d

from config import (
    FALISZEWO,
    FIRST_YEAR,
    OBSERVATIONS,
    OUTLET,
    RESULTS,
    SAMSZYCE,
    YEARS,
    calendar_day,
    read_fields,
    read_rotation,
)
from decision_tables import RULES, TOP_DRESSING
from figure_style import (
    CHANGE,
    COLD,
    CROP_CALENDAR,
    FIXED,
    INK,
    LINE,
    METHODS,
    MINUS,
    MONTH_STARTS,
    MONTHS,
    NAMES,
    PAPER,
    SNOW,
    SOFT,
    STRIPE,
    TABLES,
    TOP_DRESSING as DRESSING,
    WARM,
    WATER,
    WIDTH,
    month_axis,
    rounded,
    save,
    shade_between,
    stripes,
    title,
)


# -------------------------------------------------------------------------------------- readers
def read_operations(scenario, heat_units=False):
    d = pd.read_csv(RESULTS / f"operations_{scenario}.csv.gz", dtype={"item": str})
    if heat_units:
        heat = pd.read_csv(RESULTS / "heat_units_by_station.csv.gz")
        d["station"] = d.hru.map(read_fields().station)
        d = d.merge(heat, how="left", on=["station", "year", "doy"], validate="m:1")
    return d


def read_river(channel):
    """Daily flow (m3/s), nitrate load (t N/day) and concentration (mg N/L), one row for each
    parameter set and day."""
    d = pd.read_csv(RESULTS / "river_daily.csv.gz", parse_dates=["date"])
    d = d[(d.channel == channel) & d.scenario.isin(["fixR", "dtR"])].copy()
    d["concentration"] = (d.no3 / (86.4 * d.flow)).where(d.flow > 0)
    d["no3"] /= 1000
    return d


def read_catchment():
    return pd.read_csv(RESULTS / "catchment_days.csv.gz").set_index(["year", "doy"])


def read_observed(name):
    d = pd.read_csv(OBSERVATIONS / f"{name}.csv", comment="#", parse_dates=["date"])
    return d.set_index("date").iloc[:, 0]


def heat_units_by_day():
    """phu_base0, mean of all stations: days in rows, years in columns."""
    d = pd.read_csv(RESULTS / "heat_units_by_station.csv.gz")
    return d[d.year >= YEARS[0]].groupby(["year", "doy"]).phu_base0.mean().unstack("year").loc[:364]


# ------------------------------------------------------------------------------ dates and crops
def figure_3():
    """Heat units decide the date."""
    operations = {s: read_operations(s, heat_units=True) for s in ("fixR", "dtR")}

    def median(scenario, crop, kind):
        d = operations[scenario]
        d = d[(d.crop == crop) & (d.kind == kind)]
        return d.groupby("year")[["doy", "phu_base0"]].median()

    heat = heat_units_by_day()
    october = heat.loc[300]
    cold, warm = october.idxmin(), october.idxmax()
    fig, (a, b) = plt.subplots(
        1, 2, figsize=(WIDTH, 3.9), gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.60}
    )
    month_axis(a, 1, 365)
    a.grid(True, axis="y")
    a.fill_between(
        heat.index, heat.min(axis=1), heat.max(axis=1), color="#E9E2D6", lw=0, zorder=1.5
    )
    a.plot(heat.index, heat, color="#B9AFA6", lw=0.6, zorder=2)
    a.plot(heat.index, heat[cold], color=COLD, lw=2, zorder=3)
    a.plot(heat.index, heat[warm], color=WARM, lw=2, zorder=3)
    for name, kind, rule, shift in (
        ("Sowing", "PLANT", "NP+sow", 0.037),
        ("Harvest", "END", "harvest", 0),
    ):
        limits = next(r for r in RULES["corn"] if r.name == rule)
        a.axhspan(limits.lower, limits.upper, color="#D9C8E8", zorder=1.2, lw=0)
        day = median("fixR", "corn", kind).doy.median()
        a.plot([day, day], [0, 1.17], color=FIXED, lw=2, zorder=2.5)
        a.text(
            day,
            1.185,
            f"Fixed {name.lower()}",
            ha="center",
            va="bottom",
            fontsize=7.5,
            color="#8A6100",
            fontweight="bold",
        )
        by_table = median("dtR", "corn", kind)
        a.scatter(
            by_table.doy, by_table.phu_base0, s=24, color=TABLES, ec="white", lw=0.7, zorder=5
        )
        a.text(
            5,
            (limits.lower + limits.upper) / 2 + shift,
            f"{name} limits",
            va="center",
            fontsize=7.5,
            color=TABLES,
            fontweight="bold",
        )
    a.set_ylim(0, 1.27)
    a.set_ylabel("phu_base0")
    title(a, "a", "Maize")
    handles = [
        Line2D([], [], color="#B9AFA6", lw=1, label="Each year 2006\u20132022"),
        Line2D([], [], color=WARM, lw=2, label=f"Most heat by October ({warm})"),
        Line2D([], [], color=COLD, lw=2, label=f"Least heat by October ({cold})"),
        Line2D(
            [],
            [],
            marker="o",
            ls="",
            color=TABLES,
            mec="white",
            ms=5.5,
            label="Date set by the table",
        ),
    ]
    a.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(-0.03, -0.07),
        ncol=2,
        columnspacing=1.2,
        handlelength=1.6,
        fontsize=7,
    )

    rows = [(c, "PLANT", "sowing") for c in ("barl", "sgbt", "corn")]
    rows += [(c, "END", "harvest") for c in ("canp", "barl", "wwht", "sgbt", "corn")]
    rows = rows[::-1]
    for i, (crop, kind, _) in enumerate(rows):
        for (scenario, color, _), shift in zip(METHODS, (0.18, -0.18)):
            v = median(scenario, crop, kind).phu_base0
            y = i + shift
            b.plot(
                [v.min(), v.max()], [y, y], color=color, lw=7, alpha=0.25, solid_capstyle="round"
            )
            b.plot(v, [y] * len(v), "o", ms=3.6, color=color, mec="white", mew=0.4, alpha=0.9)
    b.set_yticks(range(len(rows)))
    b.set_yticklabels([f"{NAMES[c]}, {name}" for c, _, name in rows])
    b.grid(True, axis="x")
    b.set_xlabel("phu_base0 on the day of work")
    b.set_xlim(-0.02, 1.15)
    b.set_ylim(-0.6, 7.6)
    title(b, "b", "Heat units on the day of work")
    handles = [
        Line2D([], [], marker="o", color=c, lw=0, ms=5.5, mec="white", mew=0.5, label=n)
        for _, c, n in METHODS
    ]
    b.legend(handles=handles, loc="upper right", bbox_to_anchor=(1.02, 1.0), fontsize=7.5)
    save(fig, "3")


def figure_4(hru=9360, first=2006):
    """Nine years on one field."""
    crops = read_rotation()[hru]
    fig, ax = plt.subplots(figsize=(WIDTH, 4.5))
    month_axis(ax, 1, 367)
    stripes(ax, 9)
    for (scenario, color, _), shift, alpha in zip(METHODS, (0.19, -0.19), (0.38, 0.28)):
        d = read_operations(scenario)
        d = d[d.hru == hru]
        for i in range(9):
            x, y = d[d.year == first + i], 8 - i + shift
            end = x[x.kind.isin(["END", "CUT"])].doy.min()
            sown = x[x.kind == "PLANT"].doy.unique()
            bar = {"color": color, "lw": 8, "solid_capstyle": "butt", "alpha": alpha, "zorder": 2}
            before = sown[sown < end]
            ax.plot([before[0] if len(before) else 1, end], [y, y], **bar)
            for day in sown[sown >= end]:
                ax.plot([day, 367], [y, y], **bar)
            ax.plot(sown, [y] * len(sown), "|", color=color, ms=10, mew=2.4, zorder=3)
            ax.plot(end, y, "D", color=color, ms=5.5, mec="white", mew=0.7, zorder=4)
            fertiliser = x[(x.kind == "FERT") & (x.doy < 200)].doy.unique()
            ax.plot(
                fertiliser,
                [y] * len(fertiliser),
                "o",
                mfc="white",
                mec=color,
                mew=1.3,
                ms=4.6,
                zorder=3,
            )
    years = [first + 8 - j for j in range(9)]
    ax.set_yticks(range(9))
    ax.set_yticklabels([f"{NAMES[crops[(y - FIRST_YEAR) % 9]]}  {y}" for y in years])
    ax.set_ylim(-0.5, 8.5)
    mark = {"color": INK, "ls": ""}
    handles = [
        Patch(color=FIXED, alpha=0.6, label="Fixed dates"),
        Patch(color=TABLES, alpha=0.6, label="Decision tables"),
        Line2D([], [], marker="|", ms=9, mew=2, label="Sowing", **mark),
        Line2D(
            [],
            [],
            marker="o",
            mfc="white",
            ms=4.6,
            mew=1.2,
            label="Fertiliser, spring and early summer",
            **mark,
        ),
        Line2D([], [], marker="D", ms=5, label="Harvest", **mark),
    ]
    ax.legend(
        handles=handles,
        ncol=5,
        loc="lower right",
        bbox_to_anchor=(1.01, 1),
        columnspacing=1.1,
        handletextpad=0.4,
    )
    save(fig, "4")


# ------------------------------------------------------------------------------------ nitrogen
def figure_6():
    """Snow, runoff, first nitrogen on wheat and river nitrate in three springs."""
    days, area = np.arange(60, 127), read_fields().area
    catchment, river = read_catchment(), read_river(OUTLET)
    load = river.groupby(["scenario", "date"]).no3.mean().unstack("scenario")
    fertilised = {}
    for scenario, _, _ in METHODS:
        d = read_operations(scenario)
        d = d[(d.crop == "wwht") & (d.rule == 0)]
        by_day = d.hru.map(area).groupby([d.year, d.doy]).sum()
        fertilised[scenario] = 100 * by_day / by_day.groupby("year").transform("sum")

    fig, axes = plt.subplots(
        3,
        3,
        figsize=(WIDTH, 5.6),
        sharex=True,
        gridspec_kw={"height_ratios": [1, 0.72, 1.3], "hspace": 0.12, "wspace": 0.10},
    )
    for j, year in enumerate((2006, 2010, 2013)):
        water, dates, nitrate = axes[:, j]
        b = catchment.loc[year].reindex(days)
        snow = b.sno_final
        water.fill_between(days, snow, color=SNOW, lw=0, label="Snowpack")
        near = (snow > 0.05) | (snow.shift(1) > 0.05) | (snow.shift(-1) > 0.05)
        water.plot(days, snow.where(near), color="#8FAAB6", lw=1)
        water.bar(days, b.surq_gen, color=WATER, width=0.9, label="Surface runoff")
        title(water, "abc"[j], str(year))
        water.set_ylim(0, 25)
        for ax in axes[:, j]:
            ax.axvspan(73.5, 89.5, color="#EDE2C6", zorder=0.5, lw=0)
            ax.grid(True, axis="x")
        for i, (scenario, color, _) in enumerate(METHODS):
            v = fertilised[scenario].loc[year]
            v = v[v > 0.3]
            dates.scatter(
                v.index,
                [1 - i] * len(v),
                s=4.6 * v.to_numpy(),
                color=color,
                alpha=0.75,
                ec="white",
                lw=0.4,
                zorder=3 + i,
            )
        x = load[load.index.year == year]
        x = x.set_index(x.index.dayofyear).reindex(days)
        shade_between(nitrate, days, x.fixR, x.dtR)
        for scenario, color, name in METHODS:
            nitrate.plot(days, x[scenario], color=color, lw=1.8, ls=LINE[scenario], label=name)
        dates.set_ylim(-0.75, 1.7)
        dates.set_yticks([1, 0])
        dates.set_yticklabels(["Fixed dates", "Tables"] if j == 0 else [])
        nitrate.set_ylim(0, 4.9)
        nitrate.set_xticks([60, 74, 91, 105, 121])
        nitrate.set_xticklabels(["1 Mar", "15", "1 Apr", "15", "1 May"])
        nitrate.get_xticklabels()[0].set_ha("left")
        nitrate.set_xlim(60, 126.5)
        for ax in (water, nitrate):
            ax.grid(True, axis="y")
            if j:
                ax.set_yticklabels([])
    axes[0, 0].set_ylabel("Water (mm)")
    axes[1, 0].set_ylabel("First N on wheat")
    axes[2, 0].set_ylabel("Nitrate load at the outlet\n(t N day$^{-1}$)")
    axes[0, 0].legend(loc="upper right", handlelength=1.2)
    axes[2, 0].legend(loc="upper left", bbox_to_anchor=(0, 1.0))
    small = {"fontsize": 6.8, "va": "center"}
    axes[1, 0].text(81.5, 1.42, "farmers' period", color="#8A6100", ha="center", **small)
    key = axes[1, 2]
    key.text(107.5, 1.52, "Size: share of area", ha="center", **small)
    for x, share, text in ((95.5, 10, 97.6), (111, 50, 116)):
        key.scatter(x, 0.93, s=4.6 * share, fc="none", ec=INK, lw=0.7, zorder=3)
        key.text(text, 0.93, f"{share} %", **small)
    fig.align_ylabels(axes[:, 0])
    save(fig, "6")


def stacked_bar(ax, y, values, height):
    """Effect of top-dressing and of the crop calendar, one after the other from zero."""
    low = high = 0
    for value, color in zip(values, (DRESSING, CROP_CALENDAR)):
        left = low if value < 0 else high
        ax.barh(y, value, left=left, height=height, color=color, ec=PAPER, lw=0.6, zorder=2)
        if value < 0:
            low += value
        else:
            high += value


def figure_7():
    """Nitrate in runoff, nitrogen leaving the land, and daily change of the river load."""
    fields = pd.read_csv(RESULTS / "field_means_by_year.csv")
    pathways = pd.read_csv(RESULTS / "nitrogen_pathways_by_year.csv")
    mean = pathways.groupby("scenario").mean()
    outlet = pathways.pivot_table(index="year", columns="scenario", values="outlet_load")
    river = read_river(OUTLET).groupby(["scenario", "date"]).no3.mean().unstack("scenario")
    change = (river.dtR - river.fixR).groupby([river.index.year, river.index.dayofyear]).mean()
    change = change.unstack().reindex(columns=range(1, 367))
    years = np.array(YEARS)

    fig = plt.figure(figsize=(WIDTH, 6.9))
    grid = fig.add_gridspec(2, 1, height_ratios=[1, 1.55], hspace=0.27)
    upper = grid[0].subgridspec(1, 2, wspace=0.60, width_ratios=[1.15, 1])
    lower = grid[1].subgridspec(1, 2, wspace=0.03, width_ratios=[2.7, 1])
    a, b, c, d = (fig.add_subplot(g) for g in (upper[0], upper[1], lower[0], lower[1]))

    runoff = fields.pivot_table(index="year", columns=["scenario", "set"], values="surqno3")
    means = {s: runoff[s].mean(axis=1) for s, _, _ in METHODS}
    a.vlines(years, means["dtR"], means["fixR"], color="#CFC4B8", lw=3.4, zorder=1.5)
    for (s, color, name), shift in zip(METHODS, (-0.16, 0.16)):
        low, high = runoff[s].min(axis=1), runoff[s].max(axis=1)
        a.vlines(years + shift, low, high, color=color, lw=1, alpha=0.7, zorder=2)
        a.plot(
            years, means[s], "o", color=color, mec="white", mew=0.7, ms=6.2, label=name, zorder=3
        )
    a.set_ylabel("Nitrate in runoff (kg N ha$^{-1}$)")
    a.set_xticks(range(2006, 2023, 4))
    a.set_ylim(-0.5, 17)
    a.set_yticks([0, 5, 10, 15])
    a.grid(True, axis="y")
    a.legend(loc="upper right", handletextpad=0.2)
    title(a, "a", "Surface runoff at the field edge")

    names = {
        "sediment_to_river": "Sediment to river",
        "lateral_to_river": "Lateral flow to river",
        "leaching": "Leaching to groundwater",
        "runoff_to_river": "Surface runoff to river",
        "tile_to_river": "Tile drains to river",
    }
    diamond = {"color": INK, "mec": "white", "mew": 0.6, "ms": 4.6, "zorder": 4}
    for i, v in enumerate(names):
        stacked_bar(b, i, [mean.loc[s, v] - mean.loc["fixR", v] for s in ("dtnR", "dtcR")], 0.6)
        b.plot(mean.loc["dtR", v] - mean.loc["fixR", v], i, "D", **diamond)
    b.set_yticks(range(len(names)))
    b.set_yticklabels(names.values())
    b.axvline(0, color=SOFT, lw=0.8)
    b.grid(True, axis="x")
    b.set_xlabel("Change (t N yr$^{-1}$)")
    title(b, "b", "Nitrogen leaving the land")

    image = c.pcolormesh(
        np.arange(0.5, 367),
        np.arange(2005.5, 2023),
        np.ma.masked_invalid(change.to_numpy()),
        cmap=CHANGE,
        norm=TwoSlopeNorm(0, -1.5, 1.5),
        rasterized=True,
    )
    month_axis(c, 0.5, 366.5, False)
    c.set_xticks([m - 0.5 for m in MONTH_STARTS], labels=MONTHS, ha="left")
    c.tick_params(axis="x", length=0)
    for m in MONTH_STARTS[1:]:
        c.axvline(m - 0.5, color="white", lw=0.6)
    for y in years[:-1]:
        c.axhline(y + 0.5, color="white", lw=0.9)
    c.set_ylim(2022.5, 2005.5)
    c.set_yticks(years)
    title(c, "c", "Change in nitrate load at the outlet, by day (left) and by year (right)")

    for y in years:
        stacked_bar(
            d, y, [outlet.loc[y, s] - outlet.loc[y, "fixR"] for s in ("dtnR", "dtcR")], 0.72
        )
    d.plot(outlet.dtR - outlet.fixR, years, "D", **diamond)
    d.axvline(0, color=SOFT, lw=0.8)
    d.set_ylim(2022.5, 2005.5)
    d.set_yticks([])
    d.set_xlim(-70, 12)
    d.grid(True, axis="x")
    d.set_xlabel("Change in the year (t N)")
    handles = [
        Patch(color=DRESSING, label="Top-dressing"),
        Patch(color=CROP_CALENDAR, label="Crop calendar"),
        Line2D([], [], marker="D", ls="", color=INK, mec="white", ms=5, label="All operations"),
    ]
    d.legend(handles=handles, loc="lower left", bbox_to_anchor=(-0.02, 0), handlelength=1.2)

    scale = fig.add_axes([0.20, 0.035, 0.34, 0.013])
    bar = fig.colorbar(image, cax=scale, orientation="horizontal", extend="both")
    bar.outline.set_visible(False)
    bar.set_ticks([-1.5, -1, -0.5, 0, 0.5, 1, 1.5])
    scale.tick_params(length=0, labelsize=7)
    scale.set_facecolor("white")
    scale.text(
        0.5,
        1.5,
        "t N day$^{-1}$: less nitrate with the tables  \u25c4  \u25ba  more nitrate with the tables",
        transform=scale.transAxes,
        ha="center",
        fontsize=7,
        family=["Arial", "DejaVu Sans"],
    )
    save(fig, "7")


def harvested_area(operations, crop, year, dates):
    """Share of the area of a crop that has been harvested (%)."""
    d = operations[
        (operations.year == year) & (operations.crop == crop) & (operations.kind == "END")
    ].drop_duplicates("hru")
    share = d.hru.map(read_fields().area).groupby(d.doy).sum()
    share.index = pd.Timestamp(year, 1, 1) + pd.to_timedelta(share.index - 1, unit="D")
    share = 100 * share.cumsum() / share.sum()
    start = min(share.index.min(), dates[0])
    return share.reindex(pd.date_range(start, dates[-1])).ffill().fillna(0)[dates[0] :]


def figure_8():
    """Autumn 2010: rain, harvest and river nitrate."""
    dates = pd.date_range("2010-09-01", "2010-12-31")
    rain = read_catchment().loc[2010].precip
    rain.index = pd.Timestamp(2010, 1, 1) + pd.to_timedelta(rain.index - 1, unit="D")
    river = read_river(OUTLET)
    river = (
        river[river.date.isin(dates)].groupby(["scenario", "date"]).no3.agg(["mean", "min", "max"])
    )

    fig, axes = plt.subplots(
        4,
        1,
        figsize=(6.4, 6.1),
        sharex=True,
        gridspec_kw={"height_ratios": [0.75, 0.75, 0.75, 1.25], "hspace": 0.38},
    )
    a, b, c, d = axes
    a.bar(dates, rain.reindex(dates), color=WATER, width=0.9)
    a.set_ylabel("mm")
    title(a, "a", "Daily precipitation")
    operations = {s: read_operations(s) for s, _, _ in METHODS}
    for ax, crop, letter, name in ((b, "corn", "b", "Maize"), (c, "sgbt", "c", "Sugar beet")):
        share = {s: harvested_area(operations[s], crop, 2010, dates) for s in operations}
        ax.fill_between(
            dates, share["fixR"], share["dtR"], step="post", color=DRESSING, alpha=0.38, lw=0
        )
        for s, color, _ in METHODS:
            ax.step(dates, share[s], where="post", color=color, lw=1.8, ls=LINE[s])
        ax.set_ylabel("%")
        ax.set_ylim(0, 104)
        ax.set_yticks([0, 50, 100])
        title(ax, letter, f"{name} area harvested")
    shade_between(d, dates, river.loc["fixR"]["mean"], river.loc["dtR"]["mean"])
    for s, color, name in METHODS:
        x = river.loc[s]
        d.fill_between(dates, x["min"], x["max"], color=color, alpha=0.14, lw=0)
        d.plot(dates, x["mean"], color=color, lw=1.8, ls=LINE[s], label=name)
    d.set_ylabel("t N day$^{-1}$")
    d.set_ylim(0)
    title(d, "d", "Nitrate load at the outlet")
    d.legend(loc="upper left")
    d.set_xlim(dates[0], dates[-1])
    d.xaxis.set_major_locator(mdates.MonthLocator())
    d.xaxis.set_major_formatter(mdates.DateFormatter("%B"))
    for ax in axes:
        ax.grid(True)
    for label in d.get_xticklabels():
        label.set_ha("left")
    fig.align_ylabels(axes)
    save(fig, "8")


def figure_9():
    """Measured nitrate and discharge."""
    river = {c: read_river(c) for c in (SAMSZYCE, FALISZEWO)}
    fig = plt.figure(figsize=(WIDTH, 5.3))
    grid = fig.add_gridspec(2, 2, hspace=0.36, wspace=0.2, width_ratios=[1.25, 1])
    nitrate, spring = "Nitrate (mg N L$^{-1}$)", ("2013-02-15", "2013-06-30")
    panels = [
        (
            grid[0, 0],
            SAMSZYCE,
            "concentration",
            spring,
            "nitrate_samszyce",
            1,
            4,
            "Nitrate at Samszyce, spring 2013",
            nitrate,
        ),
        (
            grid[0, 1],
            SAMSZYCE,
            "flow",
            spring,
            "discharge_samszyce_manual",
            1000,
            5.6,
            "Discharge at Samszyce, spring 2013",
            "Discharge (L s$^{-1}$)",
        ),
        (
            grid[1, :],
            FALISZEWO,
            "concentration",
            ("2010-01-01", "2010-12-31"),
            "nitrate_faliszewo",
            1,
            5.6,
            "Nitrate at Faliszewo, 2010",
            nitrate,
        ),
    ]
    for i, (place, channel, variable, (start, end), file, factor, size, name, unit) in enumerate(
        panels
    ):
        ax = fig.add_subplot(place)
        d = river[channel]
        d = d[(d.date >= start) & (d.date <= end)]
        x = factor * d.groupby(["scenario", "date"])[variable].agg(["mean", "min", "max"])
        dates = x.loc["fixR"].index
        if variable == "concentration":
            shade_between(ax, dates, x.loc["fixR"]["mean"], x.loc["dtR"]["mean"])
        for s, color, label in METHODS:
            y = x.loc[s]
            ax.fill_between(dates, y["min"], y["max"], color=color, alpha=0.14, lw=0)
            ax.plot(dates, y["mean"], color=color, lw=1.8, ls=LINE[s], label=label)
        measured = factor * read_observed(file)[start:end]
        ax.plot(
            measured.index,
            measured,
            "o",
            ms=size,
            color=INK,
            mec="white",
            mew=0.6,
            label="Measured",
            zorder=5,
            clip_on=False,
        )
        ax.set_xlim(pd.Timestamp(start), pd.Timestamp(end))
        ax.set_ylim(0)
        ax.set_ylabel(unit)
        title(ax, "abc"[i], name)
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        ax.grid(True)
        if i == 0:
            ax.legend(loc="upper right")
    save(fig, "9")


# ----------------------------------------------------------------------------------- supplement
def figure_s1():
    """Distribution of the sowing and harvest dates."""
    crops, days = list(NAMES)[::-1], np.arange(1, 367)
    fig, ax = plt.subplots(figsize=(WIDTH, 5.6))
    month_axis(ax, 60, 350)
    stripes(ax, 10)
    label_day = {}
    for (scenario, color, _), side in zip(METHODS, (1, -1)):
        d = read_operations(scenario)
        d["day"] = calendar_day(d.year, d.doy)
        for i, crop in enumerate(crops):
            for name, kind in (("sowing", "PLANT"), ("harvest", "END")):
                v = d.day[(d.crop == crop) & (d.kind == kind)].to_numpy()
                count = np.bincount(v.astype(int), minlength=367)[1:367].astype(float)
                height = gaussian_filter1d(count, 1.6)
                height *= 0.40 / height.max()
                shown = height > 0.002
                alpha = 0.85 if scenario == "dtR" else 0.9
                ax.fill_between(
                    days,
                    i,
                    i + side * np.where(shown, height, 0),
                    where=shown,
                    color=color,
                    alpha=alpha,
                    lw=0,
                    zorder=2,
                )
                middle = np.median(v)
                ax.plot([middle] * 2, [i, i + side * 0.40], color="white", lw=1.6, zorder=3)
                ax.plot([middle] * 2, [i, i + side * 0.40], color=INK, lw=0.8, zorder=4)
                first = v.min() if scenario == "fixR" else np.percentile(v, 1)
                label_day[i, name] = min(label_day.get((i, name), 999), first)
    for i in range(10):
        ax.plot([60, 350], [i, i], color="white", lw=0.8, zorder=1)
    for (i, name), day in label_day.items():
        ax.text(
            max(day - 3, 62),
            i + 0.17,
            name,
            ha="right" if day > 79 else "left",
            va="center",
            fontsize=7,
            color=SOFT,
            style="italic",
        )
    ax.set_yticks(range(10))
    ax.set_yticklabels([NAMES[c] for c in crops])
    ax.set_ylim(-0.5, 9.5)
    handles = [
        Patch(color=FIXED, label="Fixed dates (above the line)"),
        Patch(color=TABLES, label="Decision tables (below the line)"),
        Line2D([], [], color=INK, lw=1, label="Median"),
    ]
    ax.legend(
        handles=handles, ncol=3, loc="lower right", bbox_to_anchor=(1.01, 1), handlelength=1.3
    )
    save(fig, "S1")


def change_grid(ax, rows, limit, dark_below, dark_above):
    """Coloured cells with numbers; rows: {name of the crop: change by year}."""
    norm = TwoSlopeNorm(0, -limit, limit)
    for j, values in enumerate(rows.values()):
        for year, value in values.items():
            whole = rounded(value)
            color = CHANGE(norm(np.clip(value, -limit, limit))) if whole else STRIPE
            ax.add_patch(
                plt.Rectangle((year - 0.47, j - 0.45), 0.94, 0.90, fc=color, ec="none", zorder=2)
            )
            dark = value < dark_below or value > dark_above
            ax.text(
                year,
                j,
                f"{whole:+d}".replace("-", MINUS) if whole else "0",
                ha="center",
                va="center",
                fontsize=6.9,
                color="white" if dark else INK,
                zorder=3,
            )
    ax.set_xlim(2005.5, 2022.5)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(rows)
    ax.set_xticks(list(YEARS))
    ax.grid(False)
    ax.tick_params(length=0)


def grid_note(ax, text):
    ax.annotate(
        text,
        (1, 1),
        (0, 5),
        xycoords="axes fraction",
        textcoords="offset points",
        ha="right",
        va="bottom",
        fontsize=7.5,
        style="italic",
    )


def figure_s2():
    """Change of the median dates by crop and year."""
    dates = pd.read_csv(RESULTS / "operation_dates.csv")
    dates = dates[dates.year > 0]

    def first_rule(crop, test):
        return next(i for i, rule in enumerate(RULES[crop]) if test(crop, rule))

    panels = (
        ("Sowing", lambda crop, rule: ("plant",) in rule.actions),
        ("First nitrogen top-dressing", lambda crop, rule: rule.name in TOP_DRESSING[crop]),
        ("Harvest", lambda crop, rule: rule.actions[0][0] == "harvest_kill"),
    )
    fig, axes = plt.subplots(3, 1, figsize=(WIDTH, 7.6), gridspec_kw={"hspace": 0.27})
    for ax, letter, (name, test) in zip(axes, "abc", panels):
        rows = {}
        for crop in NAMES:
            if name.startswith("First") and not TOP_DRESSING[crop]:
                continue
            d = dates[(dates.crop == crop) & (dates.rule == first_rule(crop, test))]
            d = d.pivot(index="year", columns="scenario", values="median")
            rows[NAMES[crop]] = d.dtR - d.fixR
        change_grid(ax, rows, 45, -21, 33)
        title(ax, letter, name)
    grid_note(axes[0], "days earlier (purple) or later (gold) than the fixed date")
    save(fig, "S2")


def figure_s3():
    """Yield by crop and year."""
    names = {**NAMES, "alfa": "Alfalfa", "fesc": "Grass (fescue)"}
    d = pd.read_csv(RESULTS / "crop_means_by_year.csv")
    d = d[d.scenario.isin(["fixR", "dtR"])]
    d = d.pivot_table(index=["crop", "year"], columns="scenario", values="yield")
    fig = plt.figure(figsize=(WIDTH, 7.4))
    grid = fig.add_gridspec(2, 1, height_ratios=[1.25, 1], hspace=0.17)
    upper, axes = grid[0].subgridspec(2, 2, hspace=0.36, wspace=0.13), []
    for k, crop in enumerate(("wwht", "corn", "barl", "sgbt")):
        ax = fig.add_subplot(upper[k // 2, k % 2])
        axes.append(ax)
        y = d.loc[crop] / 1000
        shade_between(ax, y.index, y.fixR, y.dtR)
        for (s, color, name), width, size in zip(METHODS, (2.6, 1.9), (5, 3.4)):
            ax.plot(
                y.index,
                y[s],
                color=color,
                lw=width,
                ls=LINE[s],
                marker="o",
                ms=size,
                mec="white",
                mew=0.4,
                label=name,
            )
        ax.set_ylim(0, y.max().max() * 1.13)
        ax.set_xlim(2005.6, 2022.4)
        ax.set_xticks(range(2006, 2023, 4))
        ax.grid(True)
        title(ax, "abcd"[k], names[crop], 3)
        mean = y.mean()
        ax.text(
            0.99,
            0.06,
            f"mean {mean.fixR:.2f} | {mean.dtR:.2f}",
            transform=ax.transAxes,
            ha="right",
            fontsize=7.2,
        )
        if k % 2 == 0:
            ax.set_ylabel("Yield (t ha$^{-1}$)")
    axes[1].legend(
        ncol=2, loc="lower right", bbox_to_anchor=(1.01, 1.0), handlelength=2.2, columnspacing=1.2
    )
    ax = fig.add_subplot(grid[1])
    rows = {name: 100 * (d.loc[c].dtR / d.loc[c].fixR - 1) for c, name in names.items()}
    change_grid(ax, rows, 32, -15, 23)
    title(ax, "e", "Change of the yield with decision tables")
    grid_note(ax, "percent, lower (purple) or higher (gold)")
    save(fig, "S3")
