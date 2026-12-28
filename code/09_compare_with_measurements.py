"""Stream flow and nitrate of the model against the measurements at Samszyce and Faliszewo.

Reads results/river_daily.csv.gz and observations/. Writes to results/
  fit_with_measurements.csv     KGE, NSE, bias and mean absolute error for each parameter set
  days_that_differ.csv          measured days on which the two methods differ by more than 5 mg/L
  faliszewo_2010.csv            all samples of 2010 at Faliszewo
Nitrate is N-NO3, mg/L.
"""

import pandas as pd

from config import FALISZEWO, OBSERVATIONS, RESULTS, SAMSZYCE, SCENARIOS
from model_output import fit

LIMIT = 5  # mg N/L
NITRATE_PERIODS = [
    ("Samszyce", SAMSZYCE, "2012-2017", "2012", "2017"),
    ("Samszyce", SAMSZYCE, "2018-2022", "2018", "2022"),
    ("Faliszewo", FALISZEWO, "2008-2022", "2008", "2022"),
    ("Faliszewo", FALISZEWO, "2010", "2010", "2010"),
]


def read_observed(name):
    d = pd.read_csv(OBSERVATIONS / f"{name}.csv", comment="#", parse_dates=["date"])
    return d.set_index("date").iloc[:, 0]


def read_model():
    d = pd.read_csv(RESULTS / "river_daily.csv.gz", parse_dates=["date"])
    d["concentration"] = (d.no3 / (86.4 * d.flow)).where(d.flow > 0)
    return d.set_index(["channel", "scenario", "set", "date"]).sort_index()


def main():
    model = read_model()
    nitrate = {
        SAMSZYCE: read_observed("nitrate_samszyce"),
        FALISZEWO: read_observed("nitrate_faliszewo"),
    }
    series = {
        (c, s): model.concentration.loc[(c, s)].unstack("set") for c in nitrate for s in SCENARIOS
    }
    flow = {s: model.flow.loc[(SAMSZYCE, s)].unstack("set") for s in SCENARIOS}

    rows = []
    for name, period in (("daily", "Oct 2006-Dec 2011"), ("manual", "2008-2022")):
        observed = read_observed(f"discharge_samszyce_{name}")
        for s in SCENARIOS:
            for k, x in flow[s].reindex(observed.index).items():
                rows.append(
                    ("discharge", "Samszyce", period, s, k, len(observed), fit(x, observed))
                )
    for station, c, period, start, end in NITRATE_PERIODS:
        observed = nitrate[c][start:end]
        for s in SCENARIOS:
            for k, x in series[c, s].reindex(observed.index).items():
                rows.append(("nitrate", station, period, s, k, len(observed), fit(x, observed)))
    names = ["variable", "station", "period", "scenario", "set", "n"]
    d = pd.DataFrame([dict(zip(names, r[:6]), **r[6]) for r in rows])
    d.to_csv(RESULTS / "fit_with_measurements.csv", index=False, float_format="%.6g")
    mean = d.groupby(["variable", "station", "period", "scenario"], sort=False).mean()
    print(mean.drop(columns="set").round(2).to_string())

    parts = []
    for c, station in ((SAMSZYCE, "Samszyce"), (FALISZEWO, "Faliszewo")):
        x = pd.DataFrame(
            {
                "station": station,
                "measured": nitrate[c],
                "fixed_dates": series[c, "fixR"].mean(axis=1).reindex(nitrate[c].index),
                "decision_tables": series[c, "dtR"].mean(axis=1).reindex(nitrate[c].index),
            }
        )
        parts.append(x[(x.decision_tables - x.fixed_dates).abs() > LIMIT])
    d = pd.concat(parts)
    d.to_csv(RESULTS / "days_that_differ.csv", float_format="%.6g")
    print(d.groupby([d.station, d.index.year]).size().to_string())

    x = pd.DataFrame({"measured": nitrate[FALISZEWO]["2010"]})
    for s in SCENARIOS:
        x[s] = series[FALISZEWO, s].mean(axis=1).reindex(x.index)
    x.to_csv(RESULTS / "faliszewo_2010.csv", float_format="%.6g")


if __name__ == "__main__":
    main()
