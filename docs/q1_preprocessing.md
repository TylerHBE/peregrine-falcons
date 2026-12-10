# Q1: selected monthly CO₂ preprocessing

**Question:** Predict the latitudinal and longitudinal distribution of bird
population at a given time for a given species based on CO₂ levels.
The operational target is **reported observation records**, not a population census.

The selected recipe is **`c0-raw__c1-minmax__calendar-on`** with Tyler's convolutional
encoder/decoder structure, adapted to multichannel maps in PyTorch. It had the lowest
pooled validation MSE in the Sandhill Crane study. The persistence-correction model
did not improve the selected validation result.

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
Use `co2_surf`, monthly means in ppm, with `time`, `latitude` and `longitude` dimensions.
The source global grid is aligned using spherical-area-weighted geographic footprint
overlap with periodic longitude. Input files are never edited.

The export contains `geographic.npy`, `calendar.npy`, `targets.npy`, `dates.csv`,
`lookup.csv`, `splits.json`, `scaler.json` and `provenance.json`. Keep these generated
files outside the code commit. Preparation requires no GPU and runs no CNN.

## Python API and model contract

```python
from src.q1_preprocessing import CO2Preparation

prep = CO2Preparation(
    name="q1_co2",
    species_name="Antigone canadensis",
    ebird_csv="/path/to/sandhill_crane.csv",
    co2_netcdf="/path/to/jma_co2_monthly_global_198501-202412_v2026.nc",
).prepare()

X_train, y_train = prep.training_set()       # NHWC maps, raw-count targets
train_inputs = prep.model_inputs(prep.split["development"], layout="NCHW")
geographic = train_inputs["geographic"]      # [N,5,90,180] for PyTorch
calendar = train_inputs["calendar"]          # [N,3], supplied separately
X_test, y_test = prep.test_set()

# Use an independent scaler for each chronological validation fold.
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

**Current integration boundary:** `master` at `c48fbed` uses weekly calendar/heatmap
DataFrames. This contribution preserves the **monthly** temporal resolution used
in the validated Q1 experiment. It is not directly interchangeable with
`src/models/past_month_conv_network/Train.py`. A monthly multichannel model must accept
the geographic and calendar arrays separately, embed the three calendar values into
eight ReLU features, broadcast them over the grid, and concatenate them with the five
geographic channels before the existing convolutional structure. Targets retain
Tyler's x-major flattening. Weekly aggregation and its calendar period would require
a separate experiment; these scores do not apply to that change.

Canonical geographic inputs are float32 **`[N,90,180,5]`**, on a fixed global 2° grid.
Rows run south to north; columns run west to east.

| Channel | Meaning | Transformation |
|---|---|---|
| 0 | Previous month's observation-record count | Raw; no log1p |
| 1 | Current month's JMA surface CO₂, ppm | Training-fitted min–max |
| 2 | Unused temperature | Exactly zero |
| 3 | x position, west→east | Fixed [-1,1] |
| 4 | y position, south→north | Fixed [-1,1] |

The separate float32 calendar array `[N,3]` is target year standardized with the
training-month mean/population standard deviation, `sin(2π(month−1)/12)`, and
`cos(2π(month−1)/12)`. Year is not clipped; the seasonal pair is not fitted or scaled.
CO₂ min–max parameters pool training months/cells. Future values can lie outside
[0,1]; they are not clipped. Zero-range CO₂ and constant-year fits use denominator 1.

Targets are float32 **`[N,16200]`**, current-month raw observation-record counts.
The lookup is **`pos = x * 90 + y`**. `flatten_maps`/`restore_maps` are reversible
between global maps and these positions. `tensor_to_df` returns one coordinate-enriched
map; `display_df` renders it without requiring a neural framework.

## Time alignment and fitted parameters

Use the longest continuous overlap of bird reporting months and CO₂ months; drop
the first month when constructing lagged bird inputs. A month with no reported
records is missing, not an all-zero map. Within a reported month, unreported cells
have zero counts. Dates/source hashes, coverage exclusions and audits are retained.

The default split is chronological: earliest floor(80% × samples) for development,
latest 20% for testing. Three expanding folds lie entirely within development.
The default scaler fits only development months. `fit_scaler(train_indices)` creates
an independent training-only fold scaler and does not change the default scaler.

For the studied data: **479 target months, February 1985–December 2024**;
development **February 1985–December 2016 (383)**; test **January 2017–December 2024 (96)**.
The selected refit used 19 epochs, median of validation best epochs 19/5/24.

The saved [reference scaler](../src/q1_preprocessing/reference_scaler.json) reproduces
the selected full-development parameters: CO₂ minimum **327.2122497558594 ppm**,
maximum **437.50140380859375 ppm**; year mean **2000.5404699738904**, population
standard deviation **9.211061960616155**. Load it explicitly with `scaler_path=...`
only when reproducing that fitted model. For different data/training periods,
fit a new scaler on the appropriate training months.

## Evidence and limits

| Model / condition | Validation MSE | Follow-up test MSE |
|---|---:|---:|
| Selected Tyler CNN, raw birds / minmax CO₂ / calendar on | **7.476056** | **206.740238** |
| Correction CNN's validation winner | 9.154258 | 268.273824 |
| Persistence | 12.051105 | 428.592155 |

MSE uses original record-count² units. Recipes were selected by pooled chronological
validation MSE, not test rank. The initial final evaluation (MSE 270.173852) is preserved
separately. The broader follow-up used the same model initialization and a different
declared refit batch order; its 206.740238 score is exploratory because earlier test
outcomes were already inspected. Single-seed results do not establish stability.

This selection was tested on **Sandhill Crane only**; five-species transfer is
outstanding. Current-month CO₂ makes predictions conditional, not advance forecasts.
Year may capture reporting effort. These results do not establish a causal CO₂ effect
or isolate CO₂'s incremental contribution beyond birds/calendar.

Verification uses synthetic tests and an exact comparison to the studied raw arrays,
scaler parameters and transformed model inputs. No CNN is executed locally.
Run `python -m unittest discover -s tests -p 'test_q1_preprocessing.py' -v`.
