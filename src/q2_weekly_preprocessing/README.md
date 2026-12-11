# Q2 selected weekly temperature preprocessing

**Question:** Predict the latitudinal and longitudinal distribution of reported Sandhill Crane observations in a given week from previous-week bird observations, current-week temperature, and target-week calendar inputs.

The validation-selected recipe from the earlier weekly GPU study is **`c0-raw__c2-standard__calendar-on`**. It carries forward as the selected preprocessing recipe for the revised data window; its historical ranking has not been re-evaluated on the new split.

| Channel | Meaning | Selected treatment |
|---|---|---|
| 0 | Previous ISO week eBird records | Raw record counts; includes valid `X` records |
| 1 | CO₂ | Zero (unused in Q2) |
| 2 | Current ISO week ERA5 2 m temperature | Kelvin converted to Celsius; training-only population z-score |
| 3–4 | Longitude and latitude positions | Fixed coordinate maps in `[-1,1]` |

Geographic inputs are float32 `[N,90,180,5]`; separate calendar inputs are float32 `[N,3]` containing training-standardized target ISO year and fixed sine/cosine of ISO week. Targets are unscaled weekly observation-record counts `[N,16200]`. The global 2° map is latitude-row/longitude-column; Tyler-compatible flattening is `pos=x*90+y`. `flatten_maps()` and `restore_maps()` are reversible.

## Revised study period and split

Use only valid eBird reports in ISO weeks beginning **2000-01-03 or later**. The first qualifying week supplies lagged birds; current targets begin the following week. Do not fill missing reporting weeks or pair across gaps. ERA5 is monthly and is mapped to each Monday–Sunday week by weighting its monthly maps by the number of days in each month that overlap the week. Environmental spatial footprints are aligned to the global grid with spherical-area-weighted overlap.

Split eligible weeks randomly into 80% development and 20% final test using seed 42. Three expanding chronological validation folds are formed within the date-sorted development subset. This estimates within-period held-out-week performance, not future-year forecasting; nearby weeks can fall on opposite sides of the random split. Fit temperature and year parameters using only each training subset. Do not fit on the test period.

## Install and prepare

From repository root (Python 3.12):

```sh
python -m pip install -r requirements-q2-weekly.txt
python -m examples.prepare_q2_weekly \
  --ebird-csv /path/to/sandhill_crane.csv \
  --era5-netcdf /path/to/era5_t2m_monthly_global.nc \
  --cache-dir /path/outside/code/q2_weekly_cache \
  --output-dir /path/outside/code/q2_weekly_inputs
```

The eBird CSV needs `SCIENTIFIC NAME`, `GLOBAL UNIQUE IDENTIFIER`, `OBSERVATION DATE`, `LATITUDE`, `LONGITUDE`, and `OBSERVATION COUNT`. Each valid record counts once, regardless of the reported number of birds. Duplicate identifiers are audited but every valid record is counted. Invalid dates/coordinates, X records, missing reporting weeks, partial boundaries and excluded pre-cutoff records are recorded in provenance. The source CSV and ERA5 file remain unchanged.

ERA5 must contain monthly global `t2m` in Kelvin with `latitude`, `longitude`, and `time` or `valid_time` dimensions. The downloader/regridding code reads only the 2000-onward time range into its processed cache. Missing or masked environmental cells are rejected rather than silently filled. Only eBird and temperature are loaded; CO₂ is not required.

## Python interface

```python
from src.q2_weekly_preprocessing import TemperatureWeekPreparation

prep = TemperatureWeekPreparation(
    ebird_csv="/path/to/sandhill_crane.csv",
    era5_netcdf="/path/to/era5.nc",
    cache_dir="/path/to/q2_weekly_cache",
).prepare()

fold = prep.split["folds"][0]
fold_scaler = prep.fit_scaler(fold["train"])
X_val, y_val = prep.as_numpy(fold["validation"], scaler=fold_scaler)
inputs = prep.model_inputs(fold["validation"], scaler=fold_scaler)
# geographic [B,5,90,180], calendar [B,3], calendar_enabled=True
X_test, y_test = prep.test_set()  # score only after choices are frozen
```

The NumPy preparation code imports no PyTorch or TensorFlow. `training_set()` and `test_set()` preserve raw targets. `as_numpy()` applies the supplied (or development-fitted default) scaler to input channel 2 only. `to_model_inputs()` explicitly converts NHWC to NCHW or leaves NHWC. Use a model interface that accepts separate geographic and calendar inputs; do not apply an additional automatic bird log transform.

## Historical selection evidence and limitations

The earlier weekly GPU study used the full 1985–2026 history and a chronological split, not the revised 2000-onward random split. Its validation-selected condition was `c0-raw__c2-standard__calendar-on`; it scored validation MSE 0.85260 versus 0.93021 for persistence. On that earlier test split, CNN MSE/RMSE were 15.7794/3.9723 versus persistence 17.5632/4.1908. Persistence had lower MAE and spatial-distribution error, while weekly-total MAE was nearly tied. The selected model passed its test mass health check. One alternative collapsed to almost zero mass and another refit exhausted retries. This was exploratory and its scores are **not** evaluation of the revised random split. A new GPU run is required for that claim.

The model predicts reported sightings conditional on previous-week bird records and contemporaneous temperature. This does not establish temperature causality, remove reporting-effort bias, or forecast future weeks. Evidence covers one species and one model seed. See [Q2 weekly methods and results](../../../../docs/q2_weekly_preprocessing.md). Large datasets, caches, prepared arrays, checkpoints and GPU outputs are not part of the code contribution.
