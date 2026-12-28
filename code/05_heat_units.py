"""Daily base-zero heat units (phu_base0) of every weather station, rebuilt from the temperatures.

phu_base0 is the sum of the mean temperatures above 0 degC since 1 January divided by the yearly
heat units of the station. This divisor is taken from the operation log of SWAT+.
Writes results/heat_units_by_station.csv.gz.
"""

import pandas as pd

from config import FIRST_YEAR, LAST_YEAR, MODEL, PRESENT, RESULTS, lines, read_fields
from operation_log import read_log


def main():
    parts = []
    for line in lines("weather-sta.cli")[2:]:
        if not line.strip():
            continue
        t = line.split()
        d = pd.read_csv(MODEL / t[3], sep=r"\s+", skiprows=3, header=None)
        d.columns = ["year", "doy", "tmax", "tmin"]
        d = d[d.year.between(FIRST_YEAR, LAST_YEAR)]
        d["heat"] = ((d.tmax + d.tmin) / 2).clip(lower=0)
        d["heat"] = d.groupby("year").heat.cumsum()
        parts.append(d.assign(station=t[0])[["station", "year", "doy", "heat"]])
    d = pd.concat(parts, ignore_index=True)

    log = read_log(PRESENT / "cal01/fixR")[["hru", "year", "doy", "phu_base0"]]
    log["station"] = log.hru.map(read_fields().station)
    log = log.drop(columns="hru").drop_duplicates().merge(d, on=["station", "year", "doy"])
    log = log[log.phu_base0 > 0.3]
    yearly = (log.heat / log.phu_base0).groupby(log.station).median()
    error = (log.heat / log.station.map(yearly) - log.phu_base0).abs().max()
    print(f"largest difference from the values in the log: {error:.4f}")

    d["phu_base0"] = (d.heat / d.station.map(yearly)).round(6)
    d.drop(columns="heat").to_csv(
        RESULTS / "heat_units_by_station.csv.gz",
        index=False,
        compression={"method": "gzip", "mtime": 1},
    )


if __name__ == "__main__":
    main()
