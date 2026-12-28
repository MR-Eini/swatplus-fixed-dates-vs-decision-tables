"""Decision tables against fixed dates in the present climate, 17 years as replicates.

Values are the mean of six parameter sets. Interval: t-interval of the yearly differences;
p: Wilcoxon signed-rank test; p_adjusted: Benjamini-Hochberg over the 31 variables.
Writes to results/
  effect_fields.csv      31 variables of the crop fields: all dates, top-dressing, crop calendar
  effect_crops.csv       the same for each crop, without tests
  effect_river.csv       stream flow at the outlet and nitrogen that leaves the land
"""

import numpy as np
import pandas as pd
from scipy import stats

from config import RESULTS
from model_output import VARIABLES, adjust_p

FLOW = {
    "mean": "Mean flow",
    "base": "Base flow",
    "summer": "Summer flow",
    "q95": "Low flow, Q95",
    "min30": "Lowest 30-day flow",
    "q5": "High flow, Q5",
    "max1": "Highest daily flow",
}
PATHWAYS = {
    "tile_to_river": "Tile drains to the river",
    "runoff_to_river": "Surface runoff to the river",
    "lateral_to_river": "Lateral flow to the river",
    "sediment_to_river": "Sediment to the river",
    "leaching": "Leaching to groundwater",
    "net_loss": "Total N loss from the land",
    "outlet_load": "Nitrate load at the outlet",
}


def compare(fixed, tables):
    """Change of a yearly series, with interval and test."""
    d = (tables - fixed).to_numpy()
    half = stats.t.ppf(0.975, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))
    return {
        "fixed": fixed.mean(),
        "change": d.mean(),
        "percent": 100 * d.mean() / fixed.mean(),
        "low": d.mean() - half,
        "high": d.mean() + half,
        "p": stats.wilcoxon(d).pvalue if (np.abs(d) > 1e-12).sum() > 5 else 1.0,
    }


def yearly(d, variable):
    """Mean of the parameter sets: years in rows, scenarios in columns."""
    return d.pivot_table(index="year", columns="scenario", values=variable)


def main():
    fields = pd.read_csv(RESULTS / "field_means_by_year.csv")
    rows = []
    for v, (name, unit, _) in VARIABLES.items():
        y = yearly(fields, v)
        rows.append(
            {
                "variable": v,
                "name": name,
                "unit": unit,
                **compare(y.fixR, y.dtR),
                "change_top_dressing": (y.dtnR - y.fixR).mean(),
                "change_crop_calendar": (y.dtcR - y.fixR).mean(),
            }
        )
    d = pd.DataFrame(rows)
    d["p_adjusted"] = adjust_p(d.p)
    d.to_csv(RESULTS / "effect_fields.csv", index=False, float_format="%.7g")
    print(d.drop(columns="variable").round(3).to_string(index=False))

    crops, rows = pd.read_csv(RESULTS / "crop_means_by_year.csv"), []
    for crop, x in crops.groupby("crop"):
        for v, (name, unit, _) in VARIABLES.items():
            y = yearly(x, v)
            row = {"crop": crop, "variable": v, "name": name, "unit": unit, "fixed": y.fixR.mean()}
            for s, label in (("dtR", "all"), ("dtnR", "top_dressing"), ("dtcR", "crop_calendar")):
                row[f"change_{label}"] = (y[s] - y.fixR).mean()
            rows.append(row)
    pd.DataFrame(rows).to_csv(RESULTS / "effect_crops.csv", index=False, float_format="%.7g")

    rows = []
    for file, names, unit in (
        ("flow_by_year.csv", FLOW, "L/s"),
        ("nitrogen_pathways_by_year.csv", PATHWAYS, "t N/yr"),
    ):
        table = pd.read_csv(RESULTS / file)
        for v, name in names.items():
            y = yearly(table, v)
            for s in ("dtR", "dtnR", "dtcR"):
                rows.append(
                    {
                        "variable": v,
                        "name": name,
                        "unit": unit,
                        "scenario": s,
                        **compare(y.fixR, y[s]),
                    }
                )
    d = pd.DataFrame(rows)
    d.to_csv(RESULTS / "effect_river.csv", index=False, float_format="%.7g")
    print(
        d[d.scenario == "dtR"]
        .drop(columns=["variable", "scenario"])
        .round(2)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
