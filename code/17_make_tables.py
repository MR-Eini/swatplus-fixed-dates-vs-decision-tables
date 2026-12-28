"""Tables of the paper as csv files in results/tables: Table_1-6 and Table_S1-S18."""

import csv
import datetime as dt

import numpy as np
import pandas as pd
from scipy import stats

from config import (
    CLIMATE_MODELS,
    CROP_NAMES,
    FIRST_YEAR,
    MANAGEMENT,
    PERIODS,
    RCPS,
    RESULTS,
    ROTATION,
    YEARS,
    read_fields,
    read_rotation,
)
from decision_tables import RULES, alternatives, crop_table, parse_guards
from model_output import VARIABLES

OUT = RESULTS / "tables"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
BOTH = ("fixR", "dtR")
NONE = "-"
PERIOD_NAMES = {"base": "1994-2020", "mid": "2039-2065", "end": "2072-2098"}
RCP_NAMES = {26: "RCP2.6", 45: "RCP4.5", 85: "RCP8.5"}
CLIMATE_MODEL_NAMES = [
    ("EC-EARTH", "r12i1p1", "CCLM4-8-17"),
    ("EC-EARTH", "r3i1p1", "HIRHAM5"),
    ("HadGEM2-ES", "r1i1p1", "HIRHAM5"),
    ("HadGEM2-ES", "r1i1p1", "RACMO22E"),
    ("HadGEM2-ES", "r1i1p1", "RCA4"),
    ("MPI-ESM-LR", "r2i1p1", "REMO2009"),
]


# ----------------------------------------------------------------------------------- formatting
def write(name, head, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"Table_{name}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(head)
        writer.writerows(rows)
    print(f"Table {name}: {len(rows)} rows")


def number(x, decimals):
    return f"{x:,.{decimals}f}"


def signed(x, decimals):
    text = f"{x:+,.{decimals}f}"
    return text if float(f"{x:.{decimals}f}") != 0 else f"{0:.{decimals}f}"


def p_value(p):
    return "<0.01" if p < 0.01 else f"{p:.2f}"


def date_text(date):
    return f"{date.day} {MONTHS[date.month - 1]}"


def day_text(doy, year=2021):
    """Day of the year, rounded to a full day, as a date."""
    return date_text(date_of(year, doy))


def date_of(year, doy):
    return dt.date(int(year), 1, 1) + dt.timedelta(days=int(np.floor(doy + 0.5)) - 1)


def period_text(row):
    m1, d1, m2, d2 = (int(float(row[k])) for k in ("mon_1", "day_1", "mon_2", "day_2"))
    if m1 == m2:
        return f"{d1}-{d2} {MONTHS[m1 - 1]}"
    return f"{d1} {MONTHS[m1 - 1]}-{d2} {MONTHS[m2 - 1]}"


def range_text(x, decimals=1):
    low, high = signed(x.min(), decimals), signed(x.max(), decimals)
    return f"{signed(x.mean(), decimals)} ({low} to {high})"


def unit_text(variable, unit):
    states = {"sw_ave", "sw_300", "lai", "strsw", "strsn", "strstmp"}
    if unit == "-":
        return NONE
    if unit == "days":
        return "days yr-1"
    if "/" in unit:
        a, b = unit.split("/")
        return f"{a} {b}-1 yr-1"
    return unit if variable in states else f"{unit} yr-1"


def crop_shares():
    """Share of each crop in the crop area, 2006-2022 (%), largest first."""
    area, share = read_fields().area, pd.Series(0.0, CROP_NAMES)
    for hru, crops in read_rotation().items():
        for year in YEARS:
            share[crops[(year - FIRST_YEAR) % ROTATION]] += area[hru]
    return (100 * share / share.sum()).sort_values(ascending=False)


# ----------------------------------------------------------------------------------- main tables
def table_1(share):
    rows = []
    for name in ("mgt_crops.csv", "mgt_generic.csv"):
        with open(MANAGEMENT / name, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                r["crop"] = r.get("crop_mgt") or r.get("lulc_mgt")
                if r["mon_1"] not in ("", "NA"):
                    rows.append(r)

    def select(crop, operation, item=None):
        return [
            r
            for r in rows
            if r["crop"] == crop
            and r["operation"] == operation
            and (item is None or r["op_data1"].strip() == item)
        ]

    out = []
    for crop in share.index:
        sowing, harvest = select(crop, "plant"), select(crop, "harvest_only")
        nitrogen = select(crop, "fertilizer", "elem_n")
        phosphorus = select(crop, "fertilizer", "elem_p")
        manure = select(crop, "fertilizer", "swine_fr")
        cuts = f"{len(harvest)} cuts, {period_text(harvest[0])} to {period_text(harvest[-1])}"
        out.append(
            [
                CROP_NAMES[crop],
                f"{share[crop]:.1f}",
                period_text(sowing[0]) if sowing else "permanent",
                period_text(harvest[0]) if len(harvest) == 1 else cuts,
                "; ".join(f"{float(r['op_data3']):.0f} ({period_text(r)})" for r in nitrogen)
                or NONE,
                " + ".join(f"{float(r['op_data3']):.0f}" for r in phosphorus) or NONE,
                f"30 ({period_text(manure[0])})" if manure else NONE,
            ]
        )
    head = ["Crop", "Share, %", "Sowing", "Harvest", "N, kg ha-1", "P, kg ha-1"]
    write("1", head + ["Animal manure, t ha-1"], out)


def table_2():
    calendar = "Sowing, harvest, cuts, tillage, manure and fertiliser at sowing"
    write(
        "2",
        ["Scenario", "Nitrogen top-dressing", calendar],
        [
            ["Fixed dates", "fixed", "fixed"],
            ["Decision tables (all)", "decision table", "decision table"],
            ["Top-dressing only", "decision table", "fixed"],
            ["Crop calendar only", "fixed", "decision table"],
        ],
    )


def effect_columns(r, decimals):
    return [
        number(r.fixed, decimals),
        signed(r.change, decimals),
        signed(r.percent, 1),
        f"{signed(r.low, decimals)} to {signed(r.high, decimals)}",
        p_value(r.p),
    ]


def tables_3_4():
    fields = pd.read_csv(RESULTS / "effect_fields.csv").set_index("variable")
    river = pd.read_csv(RESULTS / "effect_river.csv").set_index(["variable", "scenario"])
    head = ["", "Unit", "Fixed dates", "Change", "Change, %", "95 % CI", "p"]
    rows = [["Water balance of the crop fields"]]
    for v in ("et", "eplant", "esoil", "surq_gen", "qtile", "perc", "sw_ave"):
        name, unit, decimals = VARIABLES[v]
        name = "Surface runoff leaving the field" if v == "surq_gen" else name
        rows.append([name, unit_text(v, unit), *effect_columns(fields.loc[v], decimals)])
    rows.append(["Stream flow at the outlet"])
    for v in ("mean", "base", "summer", "q95", "min30", "q5", "max1"):
        r = river.loc[(v, "dtR")]
        rows.append([r["name"], "L s-1", *effect_columns(r, 1)])
    write("3", head, rows)

    rows = [["Mean of the crop fields"]]
    names = {
        "surqno3": "Nitrate leaving the field in surface runoff",
        "tileno3": "Nitrate leaving the field in tile flow",
        "percn": "Nitrate leached below the soil",
        "yield": "Crop yield, dry matter",
    }
    for v, name in names.items():
        r, (_, unit, decimals) = fields.loc[v], VARIABLES[v]
        parts = [signed(r[f"change_{p}"], decimals) for p in ("top_dressing", "crop_calendar")]
        rows.append([name, unit_text(v, unit), *effect_columns(r, decimals), *parts])
    rows.append(["Whole catchment"])
    for v in ("tile_to_river", "runoff_to_river", "leaching", "net_loss", "outlet_load"):
        r = river.loc[(v, "dtR")]
        parts = [signed(river.change[(v, s)], 1) for s in ("dtnR", "dtcR")]
        rows.append([r["name"], "t N yr-1", *effect_columns(r, 1), *parts])
    write("4", head + ["Change, top-dressing only", "Change, crop calendar only"], rows)


def table_5():
    d = pd.read_csv(RESULTS / "fit_with_measurements.csv")
    d = d.groupby(["variable", "station", "period", "scenario"]).mean()
    rows = []
    for name, key in (
        (
            "Discharge, Samszyce, daily, Oct 2006-Dec 2011",
            ("discharge", "Samszyce", "Oct 2006-Dec 2011"),
        ),
        (
            "Discharge, Samszyce, single measurements, 2008-2022",
            ("discharge", "Samszyce", "2008-2022"),
        ),
        ("Nitrate, Samszyce, daily, 2012-2017", ("nitrate", "Samszyce", "2012-2017")),
        ("Nitrate, Samszyce, daily, 2018-2022", ("nitrate", "Samszyce", "2018-2022")),
        ("Nitrate, Faliszewo, samples, 2008-2022", ("nitrate", "Faliszewo", "2008-2022")),
    ):
        x = [d.loc[(*key, s)] for s in BOTH]
        rows.append(
            [name, f"{x[0].n:,.0f}"]
            + [number(v[k], 2) for k in ("KGE", "NSE") for v in x]
            + [signed(v.PBIAS, 1) for v in x]
        )
    names = [f"{m}, {s}" for m in ("KGE", "NSE", "Bias %") for s in ("fixed", "tables")]
    write("5", ["", "n"] + names, rows)


# --------------------------------------------------------------------------- tables of the rules
ITEMS = {
    "swine_fr": "Manure",
    "fallplow": "Ploughing",
    "cchplow": "Chisel ploughing",
    "landlevl": "Shallow tillage",
}


def action_text(action):
    kind = action[0]
    if kind == "plant":
        return "Sowing"
    if kind == "harvest_kill":
        return "Last cut" if action[1] == "hay_cut_low" else "Harvest"
    if kind == "harvest":
        return "Harvest" if action[1] == "orchard" else "Cut"
    if action[1] in ITEMS:
        return ITEMS[action[1]]
    return f"{action[2]:.0f} kg {action[1][-1].upper()}"


def operation_names():
    """(crop, number of the rule) -> name of the operation."""
    out = {}
    for crop in CROP_NAMES:
        for i, rule in enumerate(RULES[crop]):
            texts = [action_text(a) for a in rule.actions]
            texts[1:] = [t if t[0].isdigit() else t[0].lower() + t[1:] for t in texts[1:]]
            out[crop, i] = " + ".join(texts)
    return out


def table_s1(names):
    rows, before = [], None
    for (crop, i), name in names.items():
        rule = RULES[crop][i]
        limit = parse_guards(rule.guards)[1]
        window, period = f">{rule.lower:.3f}", NONE
        if rule.upper:
            window = f"{rule.lower:.3f}-{rule.upper:.3f}"
        if "E" in limit:
            window = window if rule.lower else NONE
            period = f"{day_text(limit['J'] + 1)}-{day_text(limit['E'] + 2)}"
        elif "J" in limit:
            period = f"from {day_text(limit['J'] + 1)}"
        other = [
            text.format(limit[k])
            for k, text in (
                ("C", "soil cooler than {:g} degC"),
                ("H", "soil warmer than {:g} degC"),
                ("O", "soil warmer than {:g} degC"),
                ("M", "phu_plant > {:g}"),
            )
            if k in limit
        ]
        latest = day_text(limit["L"]) if "L" in limit else NONE
        first = CROP_NAMES[crop] if crop != before else ""
        rows.append([first, name, window, period, "; ".join(other) or NONE, latest])
        before = crop
    head = ["Crop", "Operation", "phu_base0", "Period", "Other conditions", "Latest date"]
    write("S1", head, rows)


def tables_s2_s6():
    """Tables of five crops as in lum.dtl (copy for rotation year 5): conditions and actions."""
    kinds = {"window": "A", "missed": "B", "after": "C", "latest": "D"}
    for k, crop in enumerate(("wwht", "corn", "barl", "sgbt", "canp"), 2):
        text = crop_table(f"{crop}_y5", crop, 5)
        columns = [f"{i + 1}{kinds[kind]}" for i, kind in alternatives(RULES[crop])]
        n = int(text[2].split()[1])
        rows = []
        for line in text[4 : 4 + n]:
            t, comment = line.split("!")
            t = t.split()
            limit = f"{float(t[5]):g}" if t[3] == "null" else t[3]
            rows.append([t[0], limit, *t[6:], comment])
        for line in text[5 + n :]:
            t = line.split()
            limit = f"{t[4]}, {float(t[5]):g}" if t[0] == "fertilize" else t[4]
            rows.append([t[0], limit, *t[8:], ""])
        write(f"S{k}", ["Condition or action", "Limit or item", *columns, "Meaning"], rows)


# ----------------------------------------------------------------------------- dates and yields
def table_s7(names, hru=9360):
    heat = pd.read_csv(RESULTS / "heat_units_by_station.csv.gz")
    heat = heat[heat.station == read_fields().station[hru]].set_index(["year", "doy"]).phu_base0
    parts = []
    for s in BOTH:
        d = pd.read_csv(RESULTS / f"operations_{s}.csv.gz")
        d = d[(d.hru == hru) & (d.main == 1) & d.year.between(2012, 2014)]
        parts.append(d.reset_index(drop=True))
    assert (parts[0][["year", "crop", "rule"]] == parts[1][["year", "crop", "rule"]]).all(axis=None)
    rows, before = [], None
    for pair in zip(*(p.itertuples() for p in parts)):
        crop = pair[0].crop
        row = [CROP_NAMES[crop] if crop != before else "", names[crop, pair[0].rule]]
        for x in pair:
            harvest = number(x.amount, 0) if x.kind == "END" else ""
            row += [f"{day_text(x.doy, x.year)} {x.year}", f"{heat[(x.year, x.doy)]:.3f}", harvest]
        rows.append(row)
        before = crop
    columns = [
        f"{a}, {b}" for b in ("fixed", "tables") for a in ("Date", "phu_base0", "Yield kg ha-1")
    ]
    write("S7", ["Crop", "Operation"] + columns, rows)


def table_s8(names, dates):
    whole = dates[dates.year == 0].set_index(["scenario", "crop", "rule"])
    rows, before = [], None
    for (crop, i), name in names.items():
        row = [CROP_NAMES[crop] if crop != before else "", name]
        for s in BOTH:
            y = dates[
                (dates.year > 0) & (dates.scenario == s) & (dates.crop == crop) & (dates.rule == i)
            ]
            medians = sorted(
                (date_of(a, b) for a, b in zip(y.year, y["median"])), key=lambda x: (x.month, x.day)
            )
            row += [
                day_text(whole["median"][(s, crop, i)]),
                date_text(medians[0]),
                date_text(medians[-1]),
            ]
        late = whole.loc[("dtR", crop, i)]
        row.append(number(100 * late.on_latest_date, 1) if late.has_latest_date else NONE)
        rows.append(row)
        before = crop
    columns = [f"{a}, {b}" for b in ("fixed", "tables") for a in ("Median", "Earliest", "Latest")]
    write("S8", ["Crop", "Operation"] + columns + ["On the latest date, %"], rows)


def crop_years(crop, dates, yields):
    """Sowing, harvest and yield in each year; last row: all years."""
    sowing = next(i for i, r in enumerate(RULES[crop]) if ("plant",) in r.actions)
    harvest = next(i for i, r in enumerate(RULES[crop]) if r.actions[0][0] == "harvest_kill")
    median = dates[dates.crop == crop].set_index(["rule", "scenario", "year"])["median"]
    y = yields[yields.crop == crop].pivot_table(index="year", columns="scenario", values="yield")
    rows = [
        [day_text(median[(i, s, year)], year) for i in (sowing, harvest) for s in BOTH]
        + [number(y.loc[year, s], 0) for s in BOTH]
        for year in YEARS
    ]
    rows.append(
        [day_text(median[(i, s, 0)]) for i in (sowing, harvest) for s in BOTH]
        + [number(y[s].mean(), 0) for s in BOTH]
    )
    return rows


def tables_s9_s11(share, dates):
    yields = pd.read_csv(RESULTS / "crop_means_by_year.csv")
    names = [
        f"{a}, {b}" for a in ("Sowing", "Harvest", "Yield kg ha-1") for b in ("fixed", "tables")
    ]
    for number_, pair in (("S9", ("wwht", "corn")), ("S10", ("barl", "sgbt"))):
        a, b = (crop_years(c, dates, yields) for c in pair)
        head = ["Year"] + [f"{CROP_NAMES[c]}: {n}" for c in pair for n in names]
        write(number_, head, [[y, *p, *q] for y, p, q in zip([*YEARS, "All"], a, b)])

    rows = []
    for crop in share.index:
        y = yields[yields.crop == crop].pivot_table(
            index="year", columns="scenario", values="yield"
        )
        change = y.dtR - y.fixR
        row = [CROP_NAMES[crop]]
        for s in BOTH:
            row += [number(v, 0) for v in (y[s].mean(), y[s].min(), y[s].max())]
        row += [signed(change.mean(), 0), signed(100 * change.mean() / y.fixR.mean(), 1)]
        if len(change) == len(YEARS):
            half = stats.t.ppf(0.975, len(change) - 1) * change.std(ddof=1) / np.sqrt(len(change))
            low, high = change.mean() - half, change.mean() + half
            row += [
                f"{signed(low, 0)} to {signed(high, 0)}",
                p_value(stats.wilcoxon(change).pvalue),
            ]
        else:
            row += [NONE, NONE]
        rows.append(row + [signed((y[s] - y.fixR).mean(), 0) for s in ("dtnR", "dtcR")])
    head = ["Crop"] + [f"{a}, {b}" for b in ("fixed", "tables") for a in ("Mean", "Min", "Max")]
    head += ["Change", "Change, %", "95 % CI", "p", "Change, top-dressing", "Change, crop calendar"]
    write("S11", head, rows)


def table_s12():
    d = pd.read_csv(RESULTS / "effect_fields.csv").set_index("variable")
    groups = {
        "et": "Water",
        "surqno3": "Nitrogen",
        "sedyld": "Sediment and phosphorus",
        "yield": "Crop",
    }
    rows = []
    for v, (name, unit, decimals) in VARIABLES.items():
        if v in groups:
            rows.append([groups[v]])
        r = d.loc[v]
        value, change = number(r.fixed, decimals), signed(r.change, decimals)
        test = [signed(r.percent, 1), p_value(r.p), f"{r.p_adjusted:.2f}"]
        rows.append([name, unit_text(v, unit), value, change, *test])
    write(
        "S12", ["Variable", "Unit", "Fixed dates", "Change", "Change, %", "p", "Adjusted p"], rows
    )


# --------------------------------------------------------------------------------- climate runs
def table_6(effect, means):
    gap = pd.read_csv(RESULTS / "climate_gap.csv")
    gap = gap[gap.scenario == "dtR"].groupby(["rcp", "period"]).gap.mean()
    rows = []
    for rcp in RCPS:
        for period in PERIODS:
            x = effect[(effect.test == "main") & (effect.rcp == rcp) & (effect.period == period)]
            rows.append(
                [
                    RCP_NAMES[rcp],
                    PERIOD_NAMES[period],
                    number(x.warming.mean(), 1),
                    number(x.load_fixed.mean(), 0),
                    number(x.load.mean(), 0),
                    range_text(x.difference),
                    (x.difference > 0).sum(),
                    number(gap[(rcp, period)], 0),
                    signed(x.yield_difference.mean(), 1),
                ]
            )
    head = ["Pathway", "Period", "Warming, degC", "Nitrate load, fixed dates, t N yr-1"]
    head += [
        "Nitrate load, decision tables, t N yr-1",
        "Difference, %",
        "Models with a higher load",
    ]
    head += ["Days from harvest to autumn sowing, decision tables", "Yield, difference, %"]
    write("6", head, rows)


def tables_s13_s14():
    d = pd.read_csv(RESULTS / "climate_signal.csv").set_index(["rcp", "model", "period"])
    changes = [(r, p) for r in RCPS for p in ("mid", "end")]

    def change(rcp, model, period, v):
        a, b = d.loc[(rcp, model, period), v], d.loc[(rcp, model, "base"), v]
        return a - b if v == "tmp" else 100 * (a / b - 1)

    rows, all_values = [], []
    for model, names in zip(CLIMATE_MODELS, CLIMATE_MODEL_NAMES):
        values = [change(r, model, p, v) for v in ("tmp", "pcp") for r, p in changes]
        all_values.append(values)
        rows.append([*names, *(signed(x, 1 if i < 6 else 0) for i, x in enumerate(values))])
    mean = np.mean(all_values, axis=0)
    rows.append(["Mean", "", "", *(signed(x, 1 if i < 6 else 0) for i, x in enumerate(mean))])
    head = ["Global model", "Run", "Regional model"]
    head += [
        f"{v}, {RCP_NAMES[r]}, {PERIOD_NAMES[p]}"
        for v in ("Temperature degC", "Precipitation %")
        for r, p in changes
    ]
    write("S13", head, rows)

    mean = d.groupby(["rcp", "period"]).mean()
    parts = ["", "_DJF", "_MAM", "_JJA", "_SON"]
    rows = [
        [RCP_NAMES[r], PERIOD_NAMES[p], number(mean.co2[(r, p)], 0)]
        + [number(mean["tmp" + s][(r, p)], 1) for s in parts]
        + [number(mean["pcp" + s][(r, p)], 0) for s in parts]
        for r in RCPS
        for p in PERIODS
    ]
    seasons = ["year", "DJF", "MAM", "JJA", "SON"]
    head = ["Pathway", "Period", "CO2, ppm"] + [f"Temperature degC, {s}" for s in seasons]
    write("S14", head + [f"Precipitation mm, {s}" for s in seasons], rows)


def table_s15(dates):
    main = (
        dates[dates.test == ""]
        .groupby(["crop", "rcp", "period", "scenario"])[["sow", "end"]]
        .mean()
    )
    runs = [(85, "base", "fixR"), (85, "base", "dtR")]
    runs += [(r, p, "dtR") for r, p in ((26, "end"), (45, "end"), (85, "mid"), (85, "end"))]
    crops = ("wwht", "trit", "canp", "barl", "corn", "sgbt", "mint", "onio", "crrt", "lett")
    rows = [
        [CROP_NAMES[c], name] + [day_text(main.loc[(c, *r), v]) for r in runs]
        for c in crops
        for v, name in (("sow", "Sowing"), ("end", "Harvest"))
    ]
    head = ["Crop", "Operation", "Fixed dates", "Tables, 1994-2020"]
    head += [f"Tables, {RCP_NAMES[r]}, {PERIOD_NAMES[p]}" for r, p, _ in runs[2:]]
    write("S15", head, rows)


CLIMATE_VARIABLES = [
    ("Water balance and yield of the crop fields",),
    ("et", "Evapotranspiration", "mm yr-1", 0),
    ("eplant", "Transpiration", "mm yr-1", 0),
    ("esoil", "Soil evaporation", "mm yr-1", 0),
    ("surq_gen", "Surface runoff leaving the field", "mm yr-1", 0),
    ("qtile", "Tile flow", "mm yr-1", 0),
    ("perc", "Percolation", "mm yr-1", 0),
    ("yield", "Crop yield, dry matter", "kg ha-1", 0),
    ("Stream flow at the outlet",),
    ("flow_mean_mm", "Mean flow", "mm yr-1", 0),
    ("flow_mean", "Mean flow", "L s-1", 0),
    ("flow_base", "Base flow", "L s-1", 0),
    ("flow_q95", "Low flow (Q95)", "L s-1", 1),
    ("flow_q5", "High flow (Q5)", "L s-1", 0),
    ("Nitrate, whole catchment",),
    ("runoff_field_edge", "Surface runoff leaving the field", "t N yr-1", 1),
    ("runoff_to_river", "Surface runoff to the river", "t N yr-1", 1),
    ("tile_to_river", "Tile drains to the river", "t N yr-1", 1),
    ("leaching", "Leaching to groundwater", "t N yr-1", 1),
    ("outlet_load", "Nitrate load at the outlet", "t N yr-1", 1),
]


def table_s16(means):
    main = means.xs("", level="test").unstack("scenario")
    rows = []
    for entry in CLIMATE_VARIABLES:
        if len(entry) == 1:
            rows.append(list(entry))
            continue
        v, name, unit, decimals = entry
        by = ["rcp", "period"]
        fixed = main[(v, "fixR")].groupby(by).mean()
        change = (100 * (main[(v, "dtR")] / main[(v, "fixR")] - 1)).groupby(by).mean()
        values = [number(fixed[(85, p)], decimals) for p in PERIODS]
        rows.append(
            [name, unit, *values, *(signed(change[(r, p)], 1) for r in RCPS for p in PERIODS)]
        )
    head = ["", "Unit"] + [f"Fixed dates, RCP8.5, {PERIOD_NAMES[p]}" for p in PERIODS]
    head += [f"Difference %, {RCP_NAMES[r]}, {PERIOD_NAMES[p]}" for r in RCPS for p in PERIODS]
    write("S16", head, rows)


def table_s17(effect, dates):
    wheat = dates[(dates.crop == "wwht") & (dates.rcp == 85) & (dates.period == "end")]
    wheat = wheat.groupby(["test", "scenario"])[["sow", "end"]].mean()
    tests = [
        ("Fixed dates, moved",),
        ("shifted_harvest", "Harvests moved", None),
        ("shifted_sowing", "Autumn sowing and work before it moved", None),
        ("shifted_all", "All operations moved", None),
        ("Decision tables",),
        ("main", "Main rules", "main"),
        ("co2_400", "Main rules, CO2 constant at 400 ppm", None),
        ("soil_warmer", "Autumn work at a soil 2 degC warmer", "soil_warmer"),
        ("soil_colder", "Autumn work at a soil 2 degC colder", "soil_colder"),
        ("cultivar_half", "Later cultivars, half", "main"),
        ("cultivar_full", "Later cultivars, full", "main"),
        (
            "cultivar_full_soil_warmer",
            "Later cultivars, full, and soil 2 degC warmer",
            "soil_warmer",
        ),
    ]
    d, rows = effect[effect.rcp == 85], []
    for entry in tests:
        if len(entry) == 1:
            rows.append(list(entry))
            continue
        test, name, baseline = entry
        x = d[(d.test == test) & (d.period == "end")]
        base = d[(d.test == baseline) & (d.period == "base")].difference
        scenario = "fixR" if test.startswith("shifted") else "dtR"
        date = wheat.loc[("" if test == "main" else test, scenario)]
        rows.append(
            [
                name,
                day_text(date.sow),
                day_text(date.end),
                signed(base.mean(), 1) if len(base) else NONE,
                number(x.load.mean(), 0),
                range_text(x.difference),
                (x.difference > 0).sum(),
                signed(x.yield_difference.mean(), 1),
            ]
        )
    head = ["", "Winter wheat, sowing", "Winter wheat, harvest", "Load, difference in 1994-2020, %"]
    head += ["Load in 2072-2098, t N yr-1", "Load, difference in 2072-2098, %"]
    write("S17", head + ["Models with a higher load", "Yield, difference, %"], rows)


def table_s18(share):
    d = pd.read_csv(RESULTS / "climate_crops.csv").fillna({"test": ""})
    d = d[(d.rcp == 85) & (d.test == "")]
    d = d.pivot_table(index=["crop", "period", "model"], columns="scenario", values="yield")
    rows = []
    for crop in share.index:
        row = [CROP_NAMES[crop]]
        for period in PERIODS:
            y = d.loc[(crop, period)]
            change = 100 * (y.dtR / y.fixR - 1)
            row += [number(y.fixR.mean(), 0), number(y.dtR.mean(), 0), signed(change.mean(), 1)]
        rows.append(row)
    parts = ("fixed", "tables", "difference %")
    write("S18", ["Crop"] + [f"{PERIOD_NAMES[p]}, {x}" for p in PERIODS for x in parts], rows)


def main():
    share, names = crop_shares(), operation_names()
    dates = pd.read_csv(RESULTS / "operation_dates.csv")
    effect = pd.read_csv(RESULTS / "climate_effect.csv")
    index = ["rcp", "model", "period", "scenario", "test"]
    means = pd.read_csv(RESULTS / "climate_means.csv").fillna({"test": ""}).set_index(index)
    climate_dates = pd.read_csv(RESULTS / "climate_dates.csv").fillna({"test": ""})
    table_1(share)
    table_2()
    tables_3_4()
    table_5()
    table_6(effect, means)
    table_s1(names)
    tables_s2_s6()
    table_s7(names)
    table_s8(names, dates)
    tables_s9_s11(share, dates)
    table_s12()
    tables_s13_s14()
    table_s15(climate_dates)
    table_s16(means)
    table_s17(effect, climate_dates)
    table_s18(share)


if __name__ == "__main__":
    main()
