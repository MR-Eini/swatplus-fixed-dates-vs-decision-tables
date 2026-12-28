# Result files

Text files with comma-separated values; `.csv.gz` files are compressed with gzip and can be read
directly by R and pandas. `Table_1.csv` to `Table_S18.csv` in `tables/` are the tables of the paper.

## Names used in all files

- **set**: parameter set, 1–6
- **scenario**: `fixR` fixed dates, `dtR` decision tables, `dtnR` only nitrogen top-dressing by table,
  `dtcR` only the crop calendar by table
- **rcp**: 26, 45 or 85 for RCP2.6, RCP4.5 and RCP8.5
- **model**: climate model, 1–6 (Table S13)
- **period**: `base` 1994–2020, `mid` 2039–2065, `end` 2072–2098
- **test**: empty or `main` for the main climate runs, otherwise the name of the test
  (`code/15_build_climate_tests.py`)
- **doy**: day of the year
- **hru**: number of the field in the model and in `map/hru.shp`
- **crop**: `wwht` winter wheat, `corn` maize, `barl` spring barley, `sgbt` sugar beet, `trit` triticale, `alfa` alfalfa, `canp` winter rapeseed, `mint` savory, `fesc` grass (fescue), `onio` onion, `orcd` orchard, `lett` leaf parsley, `crrt` carrot

## Present climate, 2006–2022

| File | Content |
|---|---|
| `rotation_9yr_by_hru.csv` | Crop of each field in the nine years of the rotation; year 1 is 2003. |
| `heat_units_by_station.csv.gz` | Heat sum since 1 January divided by its yearly mean (`phu_base0`), each weather station and day. |
| `operations_fixR.csv.gz`, `operations_dtR.csv.gz` | All operations, parameter set 1. `kind`: PLANT, FERT, TILLAGE, CUT (cut without the end of the crop), END (harvest and end of the crop). `rule`: number of the rule in the table of the crop, from 0. `main`: 1 for the action that stands for the rule in the figures. `amount`: kg ha⁻¹. |
| `operation_dates.csv` | Median, 5th and 95th percentile, first and last day of each operation; year 0: all years. `on_latest_date`: share of the fields on which the work was done on the latest date of the rule. |
| `field_means_by_year.csv`, `crop_means_by_year.csv` | Mean of the crop fields, and of each crop, weighted by area. |
| `effect_fields.csv`, `effect_crops.csv`, `effect_river.csv` | Fixed dates, change with decision tables, 95 % confidence interval (`low`, `high`) and *p* values. |
| `nitrogen_pathways_by_year.csv` | Nitrogen that leaves the land and reaches the river, and load at the outlet, t N yr⁻¹. |
| `flow_by_year.csv` | Flow at the outlet, L s⁻¹: mean, base flow, June–September, Q95, lowest 30-day mean, Q5, highest day. |
| `river_daily.csv.gz` | Daily flow (m³ s⁻¹) and nitrate load (kg N) at the outlet (channel 43), Samszyce (52) and Faliszewo (126). |
| `catchment_days.csv.gz` | Daily precipitation, snowmelt, surface runoff and snowpack (mm), fixed dates, mean of the six sets. |
| `next_crop_effect.csv` | Slope of the sowing date of the next crop on the harvest date, and of yield and nitrogen loss on the sowing date. |
| `spring_nitrogen_on_closed_fields.csv` | Share of the area (%) with the first spring nitrogen on frozen or snow-covered land. |
| `fit_with_measurements.csv`, `days_that_differ.csv`, `faliszewo_2010.csv` | Comparison with measured discharge (m³ s⁻¹) and nitrate (mg N L⁻¹). |
| `autumn_rules_test.csv` | Nitrate load at the outlet with other latest dates in autumn, t N yr⁻¹. |

## Warmer climate

| File | Content |
|---|---|
| `climate_signal.csv` | Temperature (°C), precipitation (mm), radiation, humidity, wind and CO₂ (ppm) of each series and period. |
| `climate_by_year.csv`, `climate_means.csv` | Mean of the crop fields, nitrogen pathways, load and flow at the outlet. |
| `climate_effect.csv` | Nitrate load at the outlet (t N yr⁻¹) and crop yield (kg ha⁻¹) in the two compared runs, and the difference in percent. |
| `climate_crops.csv` | Yield and nitrogen loss of each crop. |
| `climate_dates.csv` | Mean day of sowing (`sow`), first top-dressing (`n1`) and harvest (`end`). |
| `climate_date_quantiles.csv` | Distribution of the sowing and harvest dates, RCP8.5. |
| `climate_bare_soil.csv` | Share of the arable land without a crop on each day, RCP8.5. |
| `climate_gap.csv` | Days from the harvest to the next autumn sowing. |
| `climate_monthly.csv` | Flow (L s⁻¹) and nitrate load (t N) of each month at the outlet. |
| `climate_heat_units.csv` | Mean `phu_base0` on each day of the year, RCP8.5. |

## Variables of the crop fields

| Column | Meaning | Unit |
|---|---|---|
| `et` | Evapotranspiration | mm |
| `eplant` | Transpiration | mm |
| `esoil` | Soil evaporation | mm |
| `ecanopy` | Evaporation from the canopy | mm |
| `surq_gen` | Surface runoff | mm |
| `latq` | Lateral flow | mm |
| `qtile` | Tile flow | mm |
| `perc` | Percolation | mm |
| `sw_ave` | Soil water in the profile | mm |
| `sw_300` | Soil water in the upper 30 cm | mm |
| `surqno3` | Nitrate in surface runoff | kg N ha⁻¹ yr⁻¹ |
| `lat3no3` | Nitrate in lateral flow | kg N ha⁻¹ yr⁻¹ |
| `tileno3` | Nitrate in tile flow | kg N ha⁻¹ yr⁻¹ |
| `percn` | Nitrate leaching | kg N ha⁻¹ yr⁻¹ |
| `sedorgn` | Organic nitrogen in sediment | kg N ha⁻¹ yr⁻¹ |
| `nloss` | Total nitrogen loss | kg N ha⁻¹ yr⁻¹ |
| `denit` | Denitrification | kg N ha⁻¹ yr⁻¹ |
| `nuptake` | Nitrogen uptake | kg N ha⁻¹ yr⁻¹ |
| `act_nit_n` | Mineralisation of humus nitrogen | kg N ha⁻¹ yr⁻¹ |
| `sedyld` | Sediment | t ha⁻¹ yr⁻¹ |
| `surqsolp` | Soluble phosphorus in surface runoff | kg P ha⁻¹ yr⁻¹ |
| `sedp` | Phosphorus in sediment | kg P ha⁻¹ yr⁻¹ |
| `tilelabp` | Phosphorus in tile flow | kg P ha⁻¹ yr⁻¹ |
| `lchlabp` | Phosphorus leaching | kg P ha⁻¹ yr⁻¹ |
| `ploss` | Total phosphorus loss | kg P ha⁻¹ yr⁻¹ |
| `puptake` | Phosphorus uptake | kg P ha⁻¹ yr⁻¹ |
| `yield` | Crop yield, dry matter | kg ha⁻¹ yr⁻¹ |
| `lai` | Leaf area index | - |
| `strsw` | Water stress | days |
| `strsn` | Nitrogen stress | days |
| `strstmp` | Temperature stress | days |
| `precip`, `pet` | Precipitation, potential evapotranspiration | mm |
| `fertn`, `fertp` | Nitrogen and phosphorus in fertiliser and manure | kg ha⁻¹ yr⁻¹ |
