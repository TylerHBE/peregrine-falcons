# Q3 weekly preprocessing: methods and verified results

**Question:** Predict the latitudinal and longitudinal distribution of bird population given the previous week's distribution. The operational target is **reported eBird observation-record counts per ISO week**, not a population census.

The earlier full-history GPU study's validation-selected condition was **`c0-raw__calendar-on`**. It is retained as a starting recipe; that ranking has not been re-evaluated on the 2000-onward random-split data.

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

Use only valid records in ISO weeks beginning on or after **2000-01-03**. Pre-cutoff valid records are counted in a separate audit field but excluded before weekly maps are aggregated. Retain the longest consecutive complete reporting run after the cutoff, drop its first week for lag construction, and exclude the partial week starting September 28, 2026. With the current source this gives 1,394 targets, January 10, 2000–September 21, 2026. Other species or extracts may have different coverage. Boundaries inferred from observed dates are a conservative audit rule, not independent proof of daily reporting completeness.

The previous full-history study had 2,172 targets from 1985–2026. Those counts do not describe this 2000-onward module.

| Array | Shape / meaning |
|---|---|
| Geographic | float32 `[N,90,180,5]`: `[previous_week_birds, zero_CO2, zero_temperature, x, y]` |
| Calendar | float32 `[N,3]`: `[ISO-year z-score, week sine, week cosine]` |
| Targets | float32 `[N,16200]`: raw current-week counts, x-major `pos=x*90+y` |

The global grid is 2°, latitude rows south→north and longitude columns west→east. `flatten_maps()` and `restore_maps()` reverse the map conversion. Source/target ISO keys, previous-week dates, geographic lookup, source hash, audits and random split indices are exported. No environmental files are opened.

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

`prepare()` randomly assigns 80% of post-2000 weeks to development and 20% to test with seed 42. It sorts selected development weeks by date and forms three expanding chronological validation folds within that subset. This estimates within-period held-out-week performance, not future-year forecasting. Weekly records are serially and seasonally related; adjacent weeks may appear in both subsets, so random-split scores can be optimistic for forecasting. Each validation fold needs its own `fit_scaler(fold['train'])`. `as_numpy()` preserves geographic maps and raw targets; `to_model_inputs()` explicitly converts NHWC to contiguous NCHW (or leaves NHWC on request). Preparation imports no neural framework.

Enable the calendar branch when using `model_inputs()`. Fit only ISO-year mean and population standard deviation; leave sine/cosine unchanged. For constant training year use denominator one. Do not clip future standardized years, log-transform year or normalize the calendar vector.

**Integration boundary:** Tyler's current trainer consumes weekly DataFrames on its own grid and applies log1p internally. This module retains preparation method names but returns the **fixed-global-grid NumPy interface used in the GPU study**. It is not a drop-in replacement for that DataFrame trainer. Use a model adapter accepting the arrays above, with calendar enabled and raw-count MSE. Do not send these inputs through a second automatic bird log transformation. This contribution does not replace the existing trainer or publish neural weights.

`reference_scaler.json` records the seed-42 development fit for the post-2000 Sandhill series (1,115 weeks): ISO-year mean **2012.929147982063**, population standard deviation **7.789806072442545**. It is reference evidence; the class refits from supplied training data by default. `scaler_path` intentionally loads a saved fit. Refit for another interval/species.

## Earlier full-history results (not results for the current protocol)

The previous GPU study used the full 1985–2026 history and a chronological split: development was the first 1,737 weeks through May 21, 2018; test was the last 435 weeks through September 21, 2026. Its scores and preprocessing ranking do not validate this 2000-onward random-split module. A new GPU study is required to report results for the revised protocol. The raw-bird/calendar-on recipe is retained as a starting point, not as a winner proven on the revised sample.

The earlier study used three expanding folds of 435/434, 869/434 and 1,303/434 train/validation weeks. Selection used pooled validation MSE, then lexical condition identifier on an exact tie.

Fourteen conditions compare seven bird-scaling methods with calendar off/on. All 56 fit jobs succeeded in 71 attempts; 15 failed attempts were excluded and 13 jobs needed retries. Each fit tries Adam 0.001 → 0.0003 → 0.0001, taking the first healthy completed attempt from fresh weights/optimizer/batch order. The selected condition succeeded at 0.001 throughout. Its fold best epochs were 11, 7 and 8; the fixed full-development refit used their median, eight epochs, before test scoring.

The model retains Tyler's convolutional structure, with a Softplus output and training-only mean initialization to address collapsed predictions. Settings were float32, model seed 43, batch seed 42+fold (refit fold 3), batch eight, maximum 30 validation epochs and patience five. Preprocessing/model choices were informed by earlier Q2 results, so this is exploratory rather than an independent blind replication.

The following scores belong only to that earlier full-history chronological study;
they are retained as historical evidence and do not evaluate the revised range or
random split.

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

The earlier returned study was verified locally: all 56 terminal job statuses, retry order, train-only year fitting, checkpoint file hashes, fixed refit duration, frozen selection, and recomputed validation/test metrics. No neural checkpoint was deserialized and no CNN executed locally.

Weekly aggregation follows ISO Monday–Sunday conventions. The module now applies
the 2000 cutoff and random split described above; earlier study artifacts retain
their original full-history chronological protocol and are not rewritten.

The run key is `594d05a047175425858da064e32a3bfe6d73931108c43c2ec95d4d725465b810`; the weekly bundle fingerprint is `65329820c979c4cf1381b865d8c8dac38492082d12d70ee5f7787a81ddc7ada0`. The local Q3 notebook preserves initial weekly diagnostics/KNN results and adds verified CNN rankings, health audits, selected-calendar diagnostics and four evenly spaced illustrative test weeks. Those display weeks were chosen by calendar position after results, not by prediction error, and were not a selection criterion.
