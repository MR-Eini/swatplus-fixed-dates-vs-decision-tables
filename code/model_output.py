"""Reads the output of SWAT+ and calculates the measures used in the paper."""

import numpy as np
import pandas as pd

from config import FALISZEWO, MODEL, OUTLET, SAMSZYCE, lines, read_channel, read_table

FIELD_FILES = {
    "hru_wb_yr.txt": [
        "precip",
        "pet",
        "et",
        "eplant",
        "esoil",
        "ecanopy",
        "surq_gen",
        "latq",
        "qtile",
        "perc",
        "wateryld",
        "sw_ave",
        "sw_300",
    ],
    "hru_ls_yr.txt": [
        "sedyld",
        "sedorgn",
        "sedorgp",
        "surqno3",
        "lat3no3",
        "surqsolp",
        "sedminp",
        "tileno3",
        "lchlabp",
        "tilelabp",
    ],
    "hru_nb_yr.txt": ["fertn", "fertp", "fixn", "denit", "act_nit_n", "nuptake", "puptake"],
    "hru_pw_yr.txt": ["yield", "lai", "strsw", "strsn", "strstmp", "percn"],
}

# Variables of the crop fields that are compared: (label, unit, decimals in the tables)
VARIABLES = {
    "et": ("Evapotranspiration", "mm", 1),
    "eplant": ("Transpiration", "mm", 1),
    "esoil": ("Soil evaporation", "mm", 1),
    "ecanopy": ("Evaporation from the canopy", "mm", 1),
    "surq_gen": ("Surface runoff", "mm", 1),
    "latq": ("Lateral flow", "mm", 2),
    "qtile": ("Tile flow", "mm", 1),
    "perc": ("Percolation", "mm", 2),
    "sw_ave": ("Soil water in the profile", "mm", 1),
    "sw_300": ("Soil water in the upper 30 cm", "mm", 1),
    "surqno3": ("Nitrate in surface runoff", "kg N/ha", 2),
    "lat3no3": ("Nitrate in lateral flow", "kg N/ha", 2),
    "tileno3": ("Nitrate in tile flow", "kg N/ha", 2),
    "percn": ("Nitrate leaching", "kg N/ha", 2),
    "sedorgn": ("Organic nitrogen in sediment", "kg N/ha", 3),
    "nloss": ("Total nitrogen loss", "kg N/ha", 2),
    "denit": ("Denitrification", "kg N/ha", 2),
    "nuptake": ("Nitrogen uptake", "kg N/ha", 1),
    "act_nit_n": ("Mineralisation of humus nitrogen", "kg N/ha", 1),
    "sedyld": ("Sediment", "t/ha", 4),
    "surqsolp": ("Soluble phosphorus in surface runoff", "kg P/ha", 4),
    "sedp": ("Phosphorus in sediment", "kg P/ha", 4),
    "tilelabp": ("Phosphorus in tile flow", "kg P/ha", 4),
    "lchlabp": ("Phosphorus leaching", "kg P/ha", 4),
    "ploss": ("Total phosphorus loss", "kg P/ha", 3),
    "puptake": ("Phosphorus uptake", "kg P/ha", 2),
    "yield": ("Crop yield, dry matter", "kg/ha", 0),
    "lai": ("Leaf area index", "-", 3),
    "strsw": ("Water stress", "days", 1),
    "strsn": ("Nitrogen stress", "days", 1),
    "strstmp": ("Temperature stress", "days", 1),
}
INPUTS = ["precip", "pet", "fertn", "fertp"]  # must be the same in all scenarios


def read_fields_output(run, first_year=None):
    """Yearly output of all HRUs, one row for each HRU and year."""
    d = None
    for name, columns in FIELD_FILES.items():
        t = read_table(run / name, ["yr", "unit"] + columns, first_year)
        d = t if d is None else d.merge(t, on=["yr", "unit"], validate="1:1")
    d["sedp"] = d.sedorgp + d.sedminp
    d["nloss"] = d.surqno3 + d.lat3no3 + d.tileno3 + d.percn + d.sedorgn
    d["ploss"] = d.surqsolp + d.sedp + d.tilelabp + d.lchlabp
    return d.rename(columns={"yr": "year", "unit": "hru"})


def crop_of(rotation, hru, year, first_year):
    """Crop harvested on each field in each year."""
    return [rotation[h][(y - first_year) % 9] for h, y in zip(hru, year)]


# ---------------------------------------------------------------------------------------- river
def base_flow(flow, alpha=0.925, passes=3, reflect=60):
    """Lyne-Hollick filter, forward and backward, with reflected ends."""
    v = flow.to_numpy(float)
    v = np.concatenate([v[reflect:0:-1], v, v[-2 : -reflect - 2 : -1]])
    for k in range(passes):
        x = v if k % 2 == 0 else v[::-1]
        quick = np.zeros(len(x))
        for i in range(1, len(x)):
            quick[i] = max(0, alpha * quick[i - 1] + (1 + alpha) / 2 * (x[i] - x[i - 1]))
        y = np.minimum(x - quick, x)
        v = y if k % 2 == 0 else y[::-1]
    return pd.Series(v[reflect:-reflect], index=flow.index)


def flow_by_year(flow):
    """Yearly measures of a daily flow series, in the unit of the series."""
    year, month = flow.index.year, flow.index.month
    by_year = flow.groupby(year)
    summer = (month >= 6) & (month <= 9)
    d = pd.DataFrame(
        {
            "mean": by_year.mean(),
            "base": base_flow(flow).groupby(year).mean(),
            "summer": flow[summer].groupby(year[summer]).mean(),
            "q95": by_year.quantile(0.05),
            "min30": flow.rolling(30).mean().groupby(year).min(),
            "q5": by_year.quantile(0.95),
            "max1": by_year.max(),
        }
    )
    return d.rename_axis("year")


def read_river(run, channels=(OUTLET, SAMSZYCE, FALISZEWO)):
    return pd.concat({c: read_channel(run, c) for c in channels}, names=["channel"])


# ------------------------------------------------------------------------------------- pathways
def _routing():
    """Share of surface runoff, lateral flow and tile flow of each HRU that reaches a channel or a
    pond directly, from rout_unit.con. Most surface runoff goes to the next field."""
    rows = [line.split() for line in lines("rout_unit.con")[2:]]
    receivers = {
        int(t[0]): [(t[13 + 4 * i], t[15 + 4 * i], float(t[16 + 4 * i])) for i in range(int(t[12]))]
        for t in rows
        if t
    }

    def share(kind):
        return {
            h: sum(f for obj, typ, f in v if obj in ("sdc", "res") and typ in (kind, "tot"))
            for h, v in receivers.items()
        }

    return share("sur"), share("lat"), share("til")


def nitrogen_pathways(d, area):
    """Nitrogen that leaves the land, t N per year, from the yearly output of all HRUs."""
    surface, lateral, tile = _routing()
    hectares = d.hru.map(area).to_numpy() / 1000

    def total(values, share=None):
        x = np.asarray(values, float) * hectares
        if share is not None:
            x = x * d.hru.map(share).to_numpy()
        return pd.Series(x).groupby(d.year.to_numpy()).sum()

    p = pd.DataFrame(
        {
            "runoff_field_edge": total(d.surqno3),
            "runoff_to_river": total(d.surqno3, surface),
            "lateral_to_river": total(d.lat3no3, lateral),
            "tile_to_river": total(d.tileno3, tile),
            "leaching": total(d.percn),
            "sediment_to_river": total(d.sedorgn, surface),
        }
    )
    parts = [c for c in p if c != "runoff_field_edge"]
    p["net_loss"] = p[parts].sum(axis=1)
    return p.rename_axis("year")


# --------------------------------------------------------------------------- weather and the soil
def air_temperature():
    """Mean of all stations over three days, by year and day of the year."""
    parts = []
    for line in lines("weather-sta.cli")[2:]:
        if line.strip():
            f = MODEL / line.split()[3]
            t = pd.read_csv(f, sep=r"\s+", skiprows=3, header=None)
            t.columns = ["year", "doy", "tmax", "tmin"]
            parts.append(t)
    t = pd.concat(parts)
    t["mean"] = (t.tmax + t.tmin) / 2
    return t[t.year.between(2002, 2022)].groupby(["year", "doy"])["mean"].mean().rolling(3).mean()


def read_catchment_days(run):
    """Daily means of the catchment."""
    d = read_table(
        run / "basin_wb_day.txt", ["yr", "jday", "precip", "sno_final", "surq_gen", "snomlt"]
    )
    return d.rename(columns={"yr": "year", "jday": "doy"}).set_index(["year", "doy"])


# ----------------------------------------------------------------------------------- statistics
def adjust_p(p):
    """Benjamini-Hochberg adjustment."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    q = p[order] * len(p) / np.arange(1, len(p) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty_like(q)
    out[order] = np.minimum(q, 1)
    return out


def fit(simulated, observed):
    """Kling-Gupta efficiency, Nash-Sutcliffe efficiency, bias (%) and mean absolute error."""
    s, o = np.asarray(simulated, float), np.asarray(observed, float)
    r = np.corrcoef(s, o)[0, 1]
    sd = s.std(ddof=1) / o.std(ddof=1)
    mean = s.mean() / o.mean()
    return {
        "measured": o.mean(),
        "model": s.mean(),
        "KGE": 1 - np.sqrt((r - 1) ** 2 + (sd - 1) ** 2 + (mean - 1) ** 2),
        "NSE": 1 - ((s - o) ** 2).sum() / ((o - o.mean()) ** 2).sum(),
        "PBIAS": 100 * (mean - 1),
        "MAE": np.abs(s - o).mean(),
    }
