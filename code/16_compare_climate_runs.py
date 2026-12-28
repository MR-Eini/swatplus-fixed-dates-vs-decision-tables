"""River nitrate with decision tables against fixed dates in the climate runs.

Writes to results/
  climate_means.csv   all variables of each run, mean of 27 years
  climate_effect.csv  nitrate load at the outlet (t N/yr) and crop yield in two runs of the same
                      climate model, and the difference in percent

Compared runs: decision tables against the fixed dates of today with the same cultivars and the
same CO2; the moved fixed dates against the fixed dates of today.
"""

import pandas as pd

from config import OUTLET_MM, RESULTS

# test -> (scenario of the test, test of the run with fixed dates it is compared with)
COMPARED = {
    "": ("dtR", ""),
    "soil_warmer": ("dtR", ""),
    "soil_colder": ("dtR", ""),
    "cultivar_half": ("dtR", "cultivar_half"),
    "cultivar_full": ("dtR", "cultivar_full"),
    "cultivar_full_soil_warmer": ("dtR", "cultivar_full"),
    "co2_400": ("dtR", "co2_400"),
    "shifted_harvest": ("fixR", ""),
    "shifted_sowing": ("fixR", ""),
    "shifted_all": ("fixR", ""),
}


def main():
    d = pd.read_csv(RESULTS / "climate_by_year.csv").fillna({"test": ""})
    keys = ["rcp", "model", "period", "scenario", "test"]
    means = d.drop(columns="year").groupby(keys).mean()
    means["flow_mean_mm"] = means.flow_mean * OUTLET_MM
    means.to_csv(RESULTS / "climate_means.csv", float_format="%.7g")

    warming = pd.read_csv(RESULTS / "climate_signal.csv").set_index(["rcp", "model", "period"])
    rows = []
    for rcp, model, period, scenario, test in means.index:
        if COMPARED[test][0] != scenario:
            continue
        run = means.loc[(rcp, model, period, scenario, test)]
        fixed = means.loc[(rcp, model, period, "fixR", COMPARED[test][1])]
        rows.append(
            {
                "rcp": rcp,
                "model": model,
                "period": period,
                "test": test or "main",
                "warming": warming.warming[(rcp, model, period)],
                "load_fixed": fixed.outlet_load,
                "load": run.outlet_load,
                "difference": 100 * (run.outlet_load / fixed.outlet_load - 1),
                "yield_fixed": fixed["yield"],
                "yield": run["yield"],
                "yield_difference": 100 * (run["yield"] / fixed["yield"] - 1),
            }
        )
    d = pd.DataFrame(rows)
    d["order"] = d.test.map({t or "main": i for i, t in enumerate(COMPARED)})
    d["period"] = pd.Categorical(d.period, ["base", "mid", "end"])
    d = d.sort_values(["order", "rcp", "model", "period"]).drop(columns="order")
    d.to_csv(RESULTS / "climate_effect.csv", index=False, float_format="%.7g")
    names = ["test", "rcp", "period"]
    print(
        d.groupby(names, observed=True, sort=False)[
            ["warming", "load_fixed", "load", "difference", "yield_difference"]
        ]
        .mean()
        .round(1)
        .to_string()
    )


if __name__ == "__main__":
    main()
