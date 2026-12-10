# Q3 weekly preprocessing: methods and verified results

**Question:** Predict the latitudinal and longitudinal distribution of bird population given the previous week's distribution. The operational target is **reported eBird observation-record counts per ISO week**, not a population census.

The validation-selected condition is **`c0-raw__calendar-on`**:

- Previous-week bird maps: **raw observation-record counts**. No log, standardization, min–max or L2 transformation.
- Target-week calendar: **training-standardized ISO year**, `sin(2π × ISO week / 53)`, and `cos(2π × ISO week / 53)`.
- Geographic positions: fixed `[-1,1]`; both environmental channels stay zero.
- Targets: **unscaled current-week observation-record counts**.

This selection is for Sandhill Crane with the Softplus adaptation of Tyler's CNN. Other species and seeds have not been evaluated.

## Install and export

From the repository root, using Python 3.12:

```sh
python -m pip install -r requirements-q3.txt
python -m examples.prepare_q3 \
  --ebird-csv /path/to/sandhill_crane.csv \
  --cache-dir /path/outside/code/q3_cache \
  --output-dir /path/outside/code/q3_inputs
python -m unittest discover -s tests -p 'test_q3_preprocessing.py' -v
```

Only an eBird CSV is required. No temperature, CO₂, netCDF4, TensorFlow or PyTorch dependency is loaded by preparation. Matplotlib is used only for optional map display.

The CSV must contain `SCIENTIFIC NAME`, `GLOBAL UNIQUE IDENTIFIER`, `OBSERVATION DATE`, `LATITUDE`, `LONGITUDE`, and `OBSERVATION COUNT`. The default scientific name is `Antigone canadensis` (Sandhill Crane). Count every geographically/date-valid matching record once, including X reports; do not sum the numeric number of individual birds. Duplicate identifiers are retained and audited. Invalid dates/coordinates, missing identifiers, other species, incomplete boundary weeks and missing reporting weeks are audited. Original CSV files are never modified.

## Weekly aggregation and tensor contract

Aggregate daily records into **ISO Monday–Sunday weeks**, matching Tyler's temporal convention. ISO year may differ from Gregorian year near New Year; ISO week 53 is supported. Use the longest consecutive observed reporting run, preferring the most recent run on a length tie. Do not fill missing reporting weeks with zeros or pair across a gap. Zero cells within an existing reporting week mean no reported records in that cell.

Conservatively retain weeks fully contained within the first/last valid observation dates. For the study's source cutoff September 30, 2026, exclude the partial week starting September 28. Drop the first selected reporting week for lagging. Boundaries inferred from observed dates are a conservative audit rule, not independent proof of daily reporting completeness.

The study has **2,172 targets**, week starts February 11, 1985–September 21, 2026, after retaining 2,173 reporting weeks. The first input uses February 4–10, 1985. Weekly gaps shorten this span relative to the old monthly Q3 series.

| Array | Shape / meaning |
|---|---|
| Geographic | float32 `[N,90,180,5]`: `[previous_week_birds, zero_CO2, zero_temperature, x, y]` |
| Calendar | float32 `[N,3]`: `[ISO-year z-score, week sine, week cosine]` |
| Targets | float32 `[N,16200]`: raw current-week counts, x-major `pos=x*90+y` |

The global grid is 2°, latitude rows south→north and longitude columns west→east. `flatten_maps()` and `restore_maps()` reverse the map conversion. Source/target ISO keys, previous-week dates, geographic lookup, source hash, audits and chronological splits are exported. No environmental files are opened.

## API and model integration

```python
from src.q3_preprocessing import PreviousWeekPreparation

prep = PreviousWeekPreparation(
    ebird_csv="/path/to/sandhill_crane.csv",
    cache_dir="/path/to/q3_cache",
).prepare()

X_train, y_train = prep.training_set()  # raw NHWC maps; raw count targets
fold = prep.split["folds"][0]
fold_scaler = prep.fit_scaler(fold["train"])  # independent training-only ISO-year state
X_val, y_val = prep.as_numpy(fold["validation"], scaler=fold_scaler)
inputs = prep.model_inputs(fold["validation"], scaler=fold_scaler)
# geographic [B,5,90,180], calendar [B,3], calendar_enabled=True
X_test, y_test = prep.test_set()  # evaluate after fixing choices; never fit here
```

`prepare()` fits its default calendar state on the earliest 80% development weeks. Each validation fold needs its own `fit_scaler(fold['train'])`. `as_numpy()` preserves geographic maps and raw targets; `to_model_inputs()` explicitly converts NHWC to contiguous NCHW (or leaves NHWC on request). `tensor_to_df(tensor, year, week)` and `display_df()` support one x-major output map. Preparation imports no neural framework.

Enable the calendar branch when using `model_inputs()`. Fit only ISO-year mean and population standard deviation; leave sine/cosine unchanged. For constant training year use denominator one. Do not clip future standardized years, log-transform year or normalize the calendar vector.

**Integration boundary:** Tyler's current trainer consumes weekly DataFrames on its own grid and applies log1p internally. This module retains preparation method names but returns the **fixed-global-grid NumPy interface used in the GPU study**. It is not a drop-in replacement for that DataFrame trainer. Use a model adapter accepting the arrays above, with calendar enabled and raw-count MSE. Do not send these inputs through a second automatic bird log transformation. This contribution does not replace the existing trainer or publish neural weights.

`reference_scaler.json` records the study's 1,737-week development fit (1985-02-11–2018-05-21): ISO-year mean **2001.2602187679909**, population standard deviation **9.614156142905413**. It is reference evidence; the class refits from its supplied training data by default. `scaler_path` intentionally loads a saved fit. Refit for a different training interval/species rather than assume the reference parameters generalize.

## Validation and results

Development is the first 1,737 weeks through May 21, 2018; test is the last 435 weeks, May 28, 2018–September 21, 2026. Three expanding folds use 435/434, 869/434 and 1,303/434 train/validation weeks. Selection uses pooled validation MSE, then lexical condition identifier on an exact tie.

Fourteen conditions compare seven bird-scaling methods with calendar off/on. All 56 fit jobs succeeded in 71 attempts; 15 failed attempts were excluded and 13 jobs needed retries. Each fit tries Adam 0.001 → 0.0003 → 0.0001, taking the first healthy completed attempt from fresh weights/optimizer/batch order. The selected condition succeeded at 0.001 throughout. Its fold best epochs were 11, 7 and 8; the fixed full-development refit used their median, eight epochs, before test scoring.

The model retains Tyler's convolutional structure, with a Softplus output and training-only mean initialization to address collapsed predictions. Settings were float32, model seed 43, batch seed 42+fold (refit fold 3), batch eight, maximum 30 validation epochs and patience five. Preprocessing/model choices were informed by earlier Q2 results, so this is exploratory rather than an independent blind replication.

| Metric | Selected CNN | Weekly persistence |
|---|---:|---:|
| Validation MSE | 0.86903 | 0.93021 |
| Test MSE | 15.56462 | 17.56317 |
| Test MAE | 0.13220 | 0.12763 |
| Test weekly-total MAE | 1057.82162 | 762.01379 |
| Test spatial total variation | 0.21427 | 0.19191 |

Test MSE is **11.38% lower** than persistence, but persistence is stronger on several other metrics. The selected model passed its health checks with no all-zero weekly maps; predicted test mass was 80.51% of observed records. One alternative (`c0-minmax__calendar-on`) had negligible test mass, reported without reselection or retraining. Standard/calendar-on has nearly tied validation MSE; one seed does not establish universal superiority of raw inputs. Standard/calendar-off has lower observed test MSE, but test outcomes did not change the validation-selected winner.

See [module setup and API](../src/q3_preprocessing/README.md) and [compact study evidence](q3_results/). Weekly and monthly MSE are not directly comparable. Calendar can capture reporting trends and seasonality, not correct effort bias or establish population growth. Cross-species transfer remains untested. Large data, notebook outputs, prepared arrays, GPU checkpoints and returned ZIPs remain outside the code commit; Q1 and Q2 are separate.

## Study verification and provenance

The complete returned study was verified locally: all 56 terminal job statuses, retry order, train-only year/measurement fitting, checkpoint file hashes, fixed refit duration, frozen selection, and recomputed validation/test prediction metrics. No neural checkpoint was deserialized and no CNN executed locally. The public adapter was checked against every study input, raw target, week key, split index, fold/development year parameter and calendar value.

Weekly aggregation was implemented from the daily CSV, following ISO Monday–Sunday conventions inspected in Tyler’s master at `8c67696b403558d16190d48aa528c071bcea6785`. The global grid, longest continuous history, chronological split and scaling search remain the study protocol; Tyler’s separate date cutoff, adaptive grid, random split and fixed log1p are not imported.

The run key is `594d05a047175425858da064e32a3bfe6d73931108c43c2ec95d4d725465b810`; the weekly bundle fingerprint is `65329820c979c4cf1381b865d8c8dac38492082d12d70ee5f7787a81ddc7ada0`. The local Q3 notebook preserves initial weekly diagnostics/KNN results and adds verified CNN rankings, health audits, selected-calendar diagnostics and four evenly spaced illustrative test weeks. Those display weeks were chosen by calendar position after results, not by prediction error, and were not a selection criterion.
