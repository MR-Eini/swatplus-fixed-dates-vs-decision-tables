# Today's farming calendar, tomorrow's climate: Rethinking nitrate load projections in agricultural catchments

Data, model and code for the paper of the same title by Mohammad Reza Eini and Mikołaj Piniewski
(Department of Hydrology, Meteorology, and Water Management, Warsaw University of Life Sciences –
SGGW, Warsaw, Poland).

The study compares two ways of setting the dates of field operations in SWAT+: fixed calendar dates
and decision tables. Both versions of the model have the same fields, nine-year crop rotation,
operations and amounts of fertiliser; only the dates differ. The catchment is the Upper Zgłowiączka
in central Poland (150 km²). The model was run with observed weather (2003–2022) and with 18 regional
climate series (six climate models, RCP2.6, RCP4.5 and RCP8.5) for three periods up to 2098.

With this repository the tables and figures of the paper can be drawn from the stored results in a
few minutes, or the whole study can be repeated from the model inputs.

## Contents

| Folder | What is in it |
|---|---|
| `model/` | SWAT+ input files of the catchment with observed weather, and the SWAT+ program (revision 61.0, Windows). The farm schedule `management.sch` is compressed; step 02 unpacks it. |
| `calibration/` | Six parameter sets (`calibration.cal` files of SWAT+). |
| `management/` | Periods, operations and amounts for each crop from farmers and regional agricultural organisations. |
| `climate/` | Daily climate series in the format of SWAT+, one archive for each pathway and climate model, each with the periods 1991–2020, 2036–2065 and 2069–2098. |
| `observations/` | Measured discharge and nitrate at Samszyce and Faliszewo. |
| `map/` | Catchment boundary, fields, channels, lakes and ponds (shapefiles) and the outline of Poland. |
| `decision_tables/` | The finished SWAT+ decision tables (`lum.dtl`) of the three scenarios that use them. |
| `code/` | All scripts, numbered in the order in which they are run. |
| `results/` | Results of all model runs behind the tables and figures; `results/tables/` holds the tables of the paper. |
| `figures/` | Figures of the paper (png and pdf). |

`results/README.md` describes the columns of the result files.

## Scenarios

| Name | Nitrogen top-dressing | Sowing, harvest, cuts, tillage, seedbed fertiliser |
|---|---|---|
| `fixR` | fixed dates | fixed dates |
| `dtR` | decision tables | decision tables |
| `dtnR` | decision tables | fixed dates |
| `dtcR` | fixed dates | decision tables |

The rules of the decision tables are defined in `code/decision_tables.py`. Most of them use the heat
sum since 1 January (`phu_base0`), together with soil temperature, soil water, snow and rain.

## Requirements

- Python 3.13 with the packages in `requirements.txt` (`pip install -r requirements.txt`)
- Windows, for the SWAT+ program in `model/`
- For all model runs: about 300 GB of disk space. One run takes ten minutes to two hours, depending on
  the scenario and on the number of runs at the same time. The runs can be put on another disk with
  the variable `SWAT_RUNS`; without it they go to the folder `runs/`.

## Tables and figures from the stored results

```
cd code
python 17_make_tables.py
python 18_make_figures.py
```

`python 18_make_figures.py 7 S2` draws only Figs. 7 and S2.

## The whole study

All commands are run in the folder `code`.

Present climate, 24 runs:

```
python 01_extract_rotation.py
python 02_build_scenarios.py
python 03_run_model.py --workers 12
python 04_check_operations.py
python 05_heat_units.py
python 06_collect_output.py
python 07_compare_scenarios.py
python 08_next_crop_and_field_access.py
python 09_compare_with_measurements.py
python 10_autumn_rules_test.py build
python 03_run_model.py present/cal01/dtR_period_end
python 10_autumn_rules_test.py result
python 11_operation_dates.py
```

Warmer climate, 108 runs and 84 test runs:

```
python 12_climate_signal.py
python 13_build_climate_runs.py
python 03_run_model.py --workers 12
python 14_collect_climate_runs.py
python 15_build_climate_tests.py
python 03_run_model.py --workers 12
python 14_collect_climate_runs.py
python 16_compare_climate_runs.py
```

`03_run_model.py` skips runs that are already finished, so it can be started again at any time. In runs
with decision tables the SWAT+ program sometimes stops with an access violation. This is a memory
fault of the program that depends on the state of the computer, not on the input files: start the run
again with the same files.

To try the workflow with little time and space, build and run one parameter set:

```
python 02_build_scenarios.py --sets 1 --scenarios fixR,dtR
python 03_run_model.py present/cal01/fixR present/cal01/dtR
python 04_check_operations.py cal01/fixR cal01/dtR
```

## Sources

- **Model setup.** The SWAT+ model of the Upper Zgłowiączka comes from the project OPTAIN (EU Horizon
  2020, grant agreement No 862756): Piniewski et al. (2024), https://doi.org/10.5281/zenodo.11233622;
  Eini et al. (2026), https://doi.org/10.1016/j.jenvman.2026.130877.
- **SWAT+.** Bieger et al. (2017), https://doi.org/10.1111/1752-1688.12482. The program is free
  software under the GNU Lesser General Public License 2.1; source code: https://github.com/swat-model/swatplus.
- **Climate series.** Honzak, L. (2022): Bias-corrected EURO-CORDEX RCM simulations for the OPTAIN
  case studies, Zenodo, https://doi.org/10.5281/zenodo.6202062, licence CC BY 4.0. This repository
  contains the series of the Upper Zgłowiączka for three periods, converted to the format of SWAT+.
  Wind speed is multiplied by 0.748, so that its mean agrees with the weather data of the model.
  Original simulations: EURO-CORDEX (Jacob et al., 2014, https://doi.org/10.1007/s10113-013-0499-2).
- **CO₂.** Yearly concentrations of the RCPs: Meinshausen et al. (2011),
  https://doi.org/10.1007/s10584-011-0156-z.
- **Outline of Poland.** Natural Earth, public domain.

## Licence

Code: MIT (`LICENSE`). Data, results and figures: Creative Commons Attribution 4.0 (`LICENSE-DATA`).
The SWAT+ program and the climate series keep the licences named above.

## Citation

Please cite the paper and this repository; see `CITATION.cff`.

Eini, M. R., Piniewski, M. (2026): Today's farming calendar, tomorrow's climate: Rethinking nitrate
load projections in agricultural catchments - data, model and code. Version 1.0.0. Zenodo,
https://doi.org/10.5281/zenodo.25724288.
