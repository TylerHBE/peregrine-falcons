# Q1 weekly preprocessing

Q1 predicts the weekly latitudinal and longitudinal distribution of reported
Sandhill Crane observations from the previous week's bird records and current-week
CO₂. The target is **reported eBird observation-record counts**, including valid
`X` records; it is not an individual-bird census.

## Selected input recipe

The earlier full-history weekly GPU study's validation-selected condition was
**`c0-raw__c1-minmax__calendar-on`**. It is retained as a starting recipe; it has
not been re-evaluated on the 2000-onward random-split data:

- Previous-week bird record counts stay raw.
- Current-week JMA surface CO₂ is min–max scaled using the fitting weeks only.
- The separate calendar vector uses training-standardized ISO year and fixed
  `sin(2π × ISO week / 53)`, `cos(2π × ISO week / 53)` features.
- Temperature stays zero; x/y coordinates stay fixed in `[-1, 1]`.
- Current-week targets remain raw record counts.

JMA publishes monthly CO₂ maps. Each weekly CO₂ map is the day-weighted mean of
the regridded monthly map(s) overlapping that ISO Monday–Sunday week. This is a
weekly aggregation of monthly values, not an observed weekly JMA product.

## API

```python
from src.models.q1_preprocessing import CO2Preparation

prep = CO2Preparation(
    name="q1_co2",
    species_name="Antigone canadensis",
    ebird_csv="/path/to/sandhill_crane.csv",
    co2_netcdf="/path/to/jma_co2_monthly_global_198501-202412_v2026.nc",
    cache_dir=".cache/q1_weekly",
).prepare()

X_train, y_train = prep.training_set()  # float32 [N,90,180,5], raw targets
model_inputs = prep.model_inputs(prep.split["development"], layout="NHWC")
geographic = model_inputs["geographic"]  # [N,90,180,5]
calendar = model_inputs["calendar"]      # [N,3]
X_test, y_test = prep.test_set()

# Fit a separate scaler on each fold's training weeks.
fold = prep.split["folds"][0]
fold_scaler = prep.fit_scaler(fold["train"])
X_val, y_val = prep.as_numpy(fold["validation"], scaler=fold_scaler)
cal_val = prep.calendar_inputs(fold["validation"], scaler=fold_scaler)
```

`CO2Preparation` retains Tyler's `PreparationModule` names: `prepare`,
`training_set`, `test_set`, `tensor_to_df`, and `display_df`. It returns NumPy
arrays and does not import or run a neural framework. `to_model_inputs` supports
NHWC (Keras) and NCHW (PyTorch); calendar values are a separate input.

## Data and geographic contract

The eBird reader counts each valid post-cutoff species record once, audits duplicate
IDs, and records invalid dates/coordinates and `X` rows. It also audits valid
pre-cutoff records but excludes them from cached maps. The analysis starts at ISO week
beginning **2000-01-03**; no pre-2000 bird weeks enter prepared inputs or targets.
JMA source maps before January 2000 are excluded as well.
It excludes partial source-boundary weeks, never fills unreported weeks with zero,
and uses the longest continuous complete reporting run that overlaps JMA coverage.
The first retained week is dropped for the one-week lag, so the first target week
follows the first retained input week. The source global grid is aligned to fixed 2° cells by
spherical-area-weighted footprint overlap with periodic longitude; source files
are never modified.

Geographic arrays are float32 `[N,90,180,5]`, with channel order
`[previous birds, current CO₂, zero temperature, x, y]`. Targets are float32
`[N,16200]` in Tyler's x-major order `pos = x * 90 + y`. `flatten_maps` and
`restore_maps` reverse one another.

`Q1Scaler` pools training-week cells for CO₂ min–max fitting. It does not clip
future CO₂ outside the training range and uses a denominator of 1 for a constant
channel. ISO year uses training-week mean and population standard deviation; it is
not clipped, and a constant-year fit uses denominator 1. Seasonal features are
not fitted or scaled. Coordinates and targets do not enter scaler fitting.

## Random train/test decision

The default split randomly assigns 80% of paired weeks from 2000 onward to
development and 20% to test using `random_state=42`. Three expanding validation folds are formed in
chronological order from the randomly selected development weeks; scaler fitting
uses only each fold's training indices. This follows the group's decision to
evaluate randomly withheld weeks from the observed period.

Interpret the random test as **within-period held-out-week generalization**, not
future forecasting. Adjacent weekly maps and seasonal migration patterns are
correlated; a random split can put neighboring weeks in both development and test
and can produce a more optimistic score than testing on later years. The returned
weekly GPU run used the full 1985–2024 range and a chronological holdout, so its
metrics are not evidence for this 2000-onward random-split protocol. Its selected
recipe is retained pending a GPU run on the revised data; no new-protocol CNN score
is claimed here.

The current selected scaler is recorded in `reference_scaler.json` for the
documented random seed and full development selection. For a different split or
fold, call `fit_scaler` on that training subset.
