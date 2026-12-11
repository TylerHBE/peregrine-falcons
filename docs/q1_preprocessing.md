# Q1: weekly CO₂ preprocessing

**Question:** Predict the latitudinal and longitudinal distribution of bird
population at a given time for a given species based on CO₂ levels.
The operational target is **reported observation records**, not a population census.

eBird records are aggregated by complete ISO weeks. JMA CO₂ is still monthly; the
weekly map is a day-weighted mean of the regridded monthly maps overlapping that
Monday–Sunday week. This is an aggregation of monthly values, not a weekly JMA
observation. The selected preprocessing recipe is
**`c0-raw__c1-minmax__calendar-on`**. The weekly GPU study selected this recipe by
chronological validation. Its test run also used a chronological split, described below.

## Quick start

From the repository root, using Python 3.12:

```bash
python -m pip install -r requirements-q1.txt
python -m examples.prepare_q1 \
  --ebird-csv /path/to/sandhill_crane.csv \
  --co2-netcdf /path/to/jma_co2_monthly_global_198501-202412_v2026.nc \
  --output-dir /path/to/prepared_q1
```

The eBird CSV must contain `GLOBAL UNIQUE IDENTIFIER`, `SCIENTIFIC NAME`,
`OBSERVATION COUNT`, `LATITUDE`, `LONGITUDE`, `OBSERVATION DATE`. The default species
is **Antigone canadensis**. The reader filters exact scientific names and counts
each valid observation record once, including `X` records; it does not sum the
reported number of individual birds. Repeated identifiers are audited and retained
as source records. Invalid coordinates/dates are excluded and counted in the audit.

The combined JMA surface-CO₂ NetCDF and acquisition documentation are available in
the project's [JMA release](https://github.com/TylerHBE/peregrine-falcons/releases/tag/jma-co2-2026-12-09).
Use `co2_surf`, monthly values in ppm, with `time`, `latitude` and `longitude` dimensions.
The source global grid is aligned using spherical-area-weighted geographic footprint
overlap with periodic longitude. Input files are never edited.

The export contains `geographic.npy`, `calendar.npy`, `targets.npy`, `dates.csv`,
`lookup.csv`, `splits.json`, `scaler.json` and `provenance.json`. Keep these generated
files outside the code commit. Preparation requires no GPU and runs no CNN.

## Python API and model contract

```python
from src.models.q1_preprocessing import CO2Preparation

prep = CO2Preparation(
    name="q1_co2",
    species_name="Antigone canadensis",
    ebird_csv="/path/to/sandhill_crane.csv",
    co2_netcdf="/path/to/jma_co2_monthly_global_198501-202412_v2026.nc",
).prepare()

X_train, y_train = prep.training_set()       # NHWC maps, raw-count targets
train_inputs = prep.model_inputs(prep.split["development"], layout="NHWC")
geographic = train_inputs["geographic"]      # [N,90,180,5] for Keras
calendar = train_inputs["calendar"]          # [N,3], supplied separately
X_test, y_test = prep.test_set()

# Use an independent scaler for each validation fold.
fold = prep.split["folds"][0]
fold_scaler = prep.fit_scaler(fold["train"])
X_val, y_val = prep.as_numpy(fold["validation"], scaler=fold_scaler)
cal_val = prep.calendar_inputs(fold["validation"], scaler=fold_scaler)
```

The class implements the current `PreparationModule` constructor and method names:
`prepare`, `training_set`, `test_set`, `tensor_to_df`, `display_df`. Arrays are
explicitly NumPy rather than the DataFrames used by the repository's weekly models.
`to_model_inputs(X, layout="NCHW")` adapts canonical NHWC arrays for PyTorch;
`layout="NHWC"` retains the conventional Keras image layout.

**Model integration:** `src/models/CO2_multichannel_conv_network` accepts the
geographic and calendar arrays separately, embeds the three calendar values into
eight ReLU features, broadcasts them over the grid, and concatenates them with the
five geographic channels. Targets retain Tyler's x-major flattening. The random
test indices remain untouched during fitting and validation.

Canonical geographic inputs are float32 **`[N,90,180,5]`**, on a fixed global 2° grid.
Rows run south to north; columns run west to east.

| Channel | Meaning | Transformation |
|---|---|---|
| 0 | Previous week's observation-record count | Raw; no log1p |
| 1 | Current week's JMA surface CO₂, ppm | Day-weighted monthly maps, training-fitted min–max |
| 2 | Unused temperature | Exactly zero |
| 3 | x position, west→east | Fixed [-1,1] |
| 4 | y position, south→north | Fixed [-1,1] |

The separate float32 calendar array `[N,3]` is ISO year standardized with the
training-week mean/population standard deviation, `sin(2π(week)/53)`, and
`cos(2π(week)/53)`. Year is not clipped; the seasonal pair is not fitted or scaled.
CO₂ min–max parameters pool training weeks/cells. Future values can lie outside
[0,1]; they are not clipped. Zero-range CO₂ and constant-year fits use denominator 1.

Targets are float32 **`[N,16200]`**, current-week raw observation-record counts.
The lookup is **`pos = x * 90 + y`**. `flatten_maps`/`restore_maps` are reversible
between global maps and these positions. `tensor_to_df` returns one coordinate-enriched
map; `display_df` renders it without requiring a neural framework.

## Time alignment and fitted parameters

Use only complete bird weeks beginning on or after **2000-01-03** and overlapping
available monthly CO₂ values. The readers audit but exclude pre-cutoff eBird records,
and exclude JMA months before January 2000. No pre-2000 weeks enter prepared arrays. Keep the
longest continuous overlap and drop its first week when constructing lagged bird inputs.
A week with no reported
records is missing, not an all-zero map. Within a reported week, unreported cells
have zero counts. Dates/source hashes, coverage exclusions and audits are retained.

The default split randomly assigns 80% of paired weeks to development and 20% to
test with `random_state=42`. The selected indices are sorted by date for reporting.
Three expanding validation folds are formed chronologically within the randomly
selected development weeks. The default scaler fits development weeks only;
`fit_scaler(train_indices)` creates an independent training-only fold scaler.

This random test estimates performance on randomly withheld weeks from the same
observed period. It does **not** measure forecasting into future years. Weekly maps
are autocorrelated, seasonal patterns repeat, and adjacent weeks may land in both
development and test, so this split can give an optimistic estimate of future
forecast performance. The user's group selected random 80/20 for this project, and
the module implements that choice while retaining the limitation in the split metadata.

The uploaded weekly GPU experiment used the earlier full-period dataset
(1985–2024) and chronological split: 1,664 development weeks and 417 later test
weeks (January 2017–December 2024). Its validation-selected condition was
`c0-raw__c1-minmax__calendar-on`; validation MSE was 0.552784 versus persistence
0.597777. On that chronological test, the model's MSE was 11.4341 versus
persistence 12.4795, while persistence had lower MAE and spatial-distribution
error. Seven alternative conditions had low-mass test outputs; the selected model
passed its health check. These results are exploratory, and the test window
overlaps years inspected in earlier monthly Q1 work. **They do not validate the
2000-onward data range or the random 80/20 split.** The selected preprocessing
recipe is retained pending a GPU study on the revised sample; no new-protocol CNN
score is claimed.

The saved [reference scaler](../src/models/q1_preprocessing/reference_scaler.json)
documents selected-recipe parameters for the random seed-42 development subset
from the bundled weekly study after applying the 2000 cutoff. Use `fit_scaler` for
a fold or any different split; do not reuse these values for other species or data.

## Interpretation and limits

All weekly scores are single-seed exploratory results. Recipes were selected by
pooled validation MSE, not test rank. Test results do not establish stability.

This selection was tested on **Sandhill Crane only**; five-species transfer is
outstanding. Current-week CO₂ (aggregated from monthly source values) makes predictions
conditional, not advance forecasts.
Year may capture reporting effort. These results do not establish a causal CO₂ effect
or isolate CO₂'s incremental contribution beyond birds/calendar.

Verification uses synthetic tests for record counts, geographic orientation, weekly
time alignment, random split reproducibility, training-only scalers and adapters. No
CNN is executed locally.
Run `python -m unittest discover -s tests -p 'test_q1_preprocessing.py' -v`.
