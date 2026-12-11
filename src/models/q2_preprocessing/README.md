# Q2 weekly temperature preprocessing

**Question:** Predict the latitudinal and longitudinal distribution of bird population at a given time for a given species based on temperature. The operational target is **reported observation-record counts**, not a census of bird population.

eBird records are aggregated by ISO week. ERA5 temperature remains a monthly source, so each week uses the value for the month containing its Thursday; no weekly values are inferred. eBird observations before 1960 are excluded.

Selected weekly condition: **`c0-raw__c2-minmax__calendar-off__weekly`**. Calendar inputs are zeros and are omitted by the model architectures.

| Channel | Meaning | Selected transformation |
|---|---|---|
| 0 | Previous-week eBird observation records | Raw record counts, including valid X reports |
| 1 | CO₂ | Always zero in Q2 |
| 2 | Current-week ERA5 2 m temperature | Monthly value, Kelvin → Celsius, then training-only min–max |
| 3 | Longitude position | Fixed `[-1,1]` |
| 4 | Latitude position | Fixed `[-1,1]` |

Inputs are float32 `[N,90,180,5]` on a global 2° grid. Targets are **unscaled** current-week record counts, float32 `[N,16200]`, using `pos = x*90 + y`. Latitude rows run south to north; longitude columns run west to east. `flatten_maps()` and `restore_maps()` are reversible.

**Calendar is disabled.** The compatibility adapter returns zeros `[N,3]` and `calendar_enabled=False`. The new models omit the calendar branch. Do not activate year/week inputs for this selected condition.

## Install and run

From the repository root, using Python 3.12:

```sh
python -m pip install -r requirements-q2.txt
python -m examples.prepare_q2 \
  --ebird-csv /path/to/sandhill_crane.csv \
  --era5-netcdf /path/to/era5_t2m_monthly_global_194001-202611.nc \
  --output-dir /path/outside/code/q2_inputs \
  --cache-dir /path/outside/code/q2_cache
python -m unittest discover -s tests -p 'test_q2_preprocessing.py' -v
```

The CSV must contain `SCIENTIFIC NAME`, `OBSERVATION DATE`, `LATITUDE`, `LONGITUDE`, `GLOBAL UNIQUE IDENTIFIER`, and `OBSERVATION COUNT`. The default scientific name is `Antigone canadensis`. Each geographically/date-valid matching record from 1960 onward counts once, regardless of the reported number of birds; X records count too. Duplicate identifiers, invalid dates/coordinates, pre-1960 records and missing reporting weeks are audited. Repeated valid identifiers are counted, not silently deduplicated.

Use the unchanged ERA5 NetCDF from the project's [temperature release](https://github.com/TylerHBE/peregrine-falcons/releases/tag/era5-temperature-2026-12-08). The loader expects global monthly `t2m` in Kelvin with latitude/longitude coordinates and a `valid_time` or `time` dimension. It rejects masked/nonfinite measurements. It aligns geographic footprints by spherical-area-weighted overlap and converts the aligned float32 maps to Celsius. The raw source file is never edited. Source hashes, units, storage details and ERA5 experiment-version metadata remain in provenance.

Only eBird and temperature are loaded. Associate each ISO week with the monthly ERA5 value for the month containing its Thursday. Select the longest continuous common reporting interval, then drop its first week to construct lagged input/target pairs. Missing reporting weeks are not filled with zero maps. Zero cells represent no records within an existing reporting week.

## Python interface

```python
from src.models.q2_preprocessing import TemperaturePreparation

prep = TemperaturePreparation(
    ebird_csv="/path/to/sandhill_crane.csv",
    era5_netcdf="/path/to/era5.nc",
    cache_dir="/path/to/q2_cache",
).prepare()

X_train, y_train = prep.training_set()  # Scaled weekly NHWC, raw-count targets
fold = prep.split["folds"][0]
fold_scaler = prep.fit_scaler(fold["train"])  # Independent of default scaler
X_val, y_val = prep.as_numpy(fold["validation"], scaler=fold_scaler)
inputs = prep.model_inputs(fold["validation"], scaler=fold_scaler)
# inputs: geographic [B,5,90,180], zero calendar [B,3], calendar_enabled=False

X_test, y_test = prep.test_set()  # Evaluate after fixing choices; never fit here.
```

`prepare()` fits its default scaler on the earliest 80% development weeks. Each expanding fold needs its own `fit_scaler(fold['train'])`. `as_numpy()` returns a copy with raw targets; `to_model_inputs()` explicitly converts NHWC to contiguous NCHW without importing PyTorch. `tensor_to_df()` and `display_df()` support a single x-major map and use weekly labels.

**Model integration:** `src/models/heat_multichannel_deep_network` and `src/models/heat_multichannel_conv_network` accept the five-channel weekly maps and raw-count targets. Calendar inputs remain disabled and are omitted from both architectures. Training validates on the final expanding fold and keeps the final test period held out. No CNN code or weights are required to run the preparation export.

## Fitting and reference parameters

Fit temperature extrema on training weeks/cells only. Apply `(T_C - minimum) / (maximum - minimum)`, with denominator one for a constant training channel. Preserve raw birds, zero CO₂, and coordinates. Do not clip later temperatures outside `[0,1]`; do not scale targets.

`reference_scaler.json` contains the selected Sandhill development fit from the historical monthly study: **−71.54145812988281 °C to 40.787750244140625 °C**, March 1969–February 2015, 552 months. It is incompatible with the weekly scaler format and does not validate the weekly models. The class refits from its supplied training data by default. Refit for another species or training period rather than assume these extrema are universal.

## Evidence and limitations

The reported study below used monthly targets. It is historical evidence only and does not evaluate weekly aggregation or the new deep and convolutional models.

The GPU study ran 56 scaling/calendar conditions with three chronological folds and full-development refits: 224 successful jobs, 250 attempts, 26 failed attempts excluded. All selected model fits succeeded at Adam 0.001. Best fold epochs were 13, 12 and 20; the full-development refit used their median, 13 epochs. The CNN used a Softplus output and training-mean initialization; the older terminal-ReLU sweep had collapsed predictions and is not the basis for this choice.

| Metric | Selected CNN | Persistence |
|---|---:|---:|
| Validation MSE | 3.56326 | 4.26850 |
| Test MSE | 401.94661 | 489.15845 |
| Test MAE | 0.83553 | 0.67078 |
| Test spatial total variation | 0.35384 | 0.25619 |

The historical CNN improves the predeclared MSE objective; persistence is better on several other metrics. The selected model has no all-zero validation/test maps and passed its mass check. Five other conditions had negligible test mass, reported without changing selection. Earlier test inspection makes this an exploratory follow-up, not a fresh blind test. Results cover one species and one model seed. Current-week temperature, taken from the corresponding monthly source value, gives a conditional prediction, not an advance forecast or proof that temperature causes changes in bird population. Temperature's incremental contribution requires an ablation; the model also uses previous bird maps.

See [detailed methods and results](../../docs/q2_preprocessing.md) and [compact study evidence](../../docs/q2_results/). Large source data, prepared arrays, GPU checkpoints, failed-fit archives and training outputs are excluded from this code contribution. Q1 and Q3 remain separate.
