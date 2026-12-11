# Q2 weekly preprocessing: methods and GPU evidence

**Question:** Predict the latitudinal and longitudinal distribution of bird population at a given time for a given bird species based on temperature. The operational prediction target is reported eBird observation-record counts by global 2° cell and week, not a population census.

## Selected weekly input recipe

The earlier weekly GPU study's validation-selected preprocessing was **`c0-raw__c2-standard__calendar-on`**: raw previous-week bird observation counts, training-only standardized current-week temperature, and target-week calendar inputs. This recipe is used by the preprocessing module for the revised data window. It has not been re-ranked under that revised split.

1. Filter eBird records to valid dates/coordinates, Sandhill Crane by default, and ISO weeks beginning 2000-01-03 onward. Count observation records, including `X`; audit duplicates and invalid rows without deduplicating valid observations.
2. Retain complete observed weekly reporting periods and the longest continuous run. Do not impute missing weeks as zeros. Drop the first week to construct previous-week input and current-week target pairs.
3. Convert ERA5 2 m temperature from Kelvin to Celsius, regrid monthly maps by spherical-area overlap to the global 2° grid, and assign weekly temperature as a day-weighted average of the monthly maps covering each Monday–Sunday interval.
4. Use raw birds, zero CO₂, train-only temperature population z-score, and fixed longitude/latitude coordinate maps. Standardize target ISO year on training weeks only; retain sine/cosine of ISO week at their fixed values.
5. Randomly split 80% development and 20% final test with seed 42. Sort the development weeks by date before constructing three expanding validation folds. Each fold fits its own temperature and calendar parameters. Never fit a scaler on test weeks.

The random split is an executive project choice for estimating within-period held-out-week behavior. Since neighboring weeks can be divided between development and test, the score can be optimistic for future-year forecasting. For forecasting performance, a later-year holdout is the more direct evaluation design.

## Tensor contract and API

| Input | Shape | Meaning |
|---|---|---|
| Geographic input | float32 `[N,90,180,5]` | `[previous_week_birds, zero_CO2, current_week_temperature_z, x, y]` |
| Calendar input | float32 `[N,3]` | `[target_ISO_year_z, sin(2π·ISO_week/53), cos(2π·ISO_week/53)]` |
| Target | float32 `[N,16200]` | Raw current-week record counts, x-major `pos=x*90+y` |

```python
from src.q2_weekly_preprocessing import TemperatureWeekPreparation

prep = TemperatureWeekPreparation(ebird_csv="birds.csv", era5_netcdf="era5.nc").prepare()
fold = prep.split["folds"][0]
scaler = prep.fit_scaler(fold["train"])
X, y = prep.as_numpy(fold["validation"], scaler=scaler)
model_inputs = prep.model_inputs(fold["validation"], scaler=scaler)
```

No neural framework is imported by the preprocessing module. GPU training remains a separate task. Prepared outputs can be handed to a model with geographic channels and a separate calendar branch. Targets stay in original observation-record units.

## Historical GPU study (not the revised random-split evaluation)

The completed v1 GPU run used 2,172 weekly targets from February 1985 through September 2026, with 1,737 development weeks and 435 later test weeks. It ran 56 recipe/calendar conditions with three expanding folds and retry sequence Adam `0.001 → 0.0003 → 0.0001`; 223 of 224 planned fit jobs succeeded, one refit exhausted retries, and none were skipped. No test result controlled training or selection.

| Metric | Validation-selected CNN | Persistence |
|---|---:|---:|
| Validation MSE | 0.85260 | 0.93021 |
| Test MSE | 15.77942 | 17.56317 |
| Test RMSE | 3.97233 | 4.19084 |
| Test MAE | 0.14046 | 0.12763 |
| Occupied-cell MAE | 13.38846 | 12.40469 |
| Weekly-total MAE | 760.82811 | 762.01379 |
| Spatial total variation | 0.21143 | 0.19191 |

The selected CNN condition passed its test mass-health check: no all-zero predicted weeks and predicted/observed mass ratio 1.0155. The overall run health flag was false because one alternative (`c0-minmax__c2-standard__calendar-on`) predicted negligible total mass. The selected recipe had lower MSE and RMSE, and a slightly lower weekly-total MAE; persistence had lower MAE, occupied-cell MAE and spatial total variation. These differences are small for some metrics and come from one species and one seed.

The new module's data and split change the evaluation: target weeks begin in 2000, and test weeks are randomly selected. The old GPU run therefore supports the recipe as a starting choice only. A new GPU run is needed to claim results for the revised protocol. Because test outcomes from the old run have been inspected, comparisons are exploratory. Temperature may provide predictive information, but this setup does not isolate its contribution from previous-week birds or calendar trends and does not establish causation.

## Reproduction

See [`src/q2_weekly_preprocessing/README.md`](../src/q2_weekly_preprocessing/README.md) for data requirements, installation, command-line export, source audit fields and model adapter details. The verified GPU archive and checkpoints remain outside GitHub.
