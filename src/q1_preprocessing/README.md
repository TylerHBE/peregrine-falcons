# Q1: monthly CO₂ preprocessing

Prepare monthly global eBird and JMA CO₂ inputs for the question:

> Predict the latitudinal and longitudinal distribution of bird population at a
> given time for a given species based on CO₂ levels.

The operational target is **reported observation records per cell**, not a census
of individual birds. The selected recipe is **`c0-raw__c1-minmax__calendar-on`**.
It achieved the lowest pooled validation MSE in our Sandhill Crane study with
Tyler's convolutional structure adapted to multichannel inputs in PyTorch.

## Selected transformations

| Input | Preparation |
|---|---|
| Previous month's eBird map | Raw record counts; no log transformation |
| Current month's JMA surface CO₂ | Min–max scaling fitted on training months/cells |
| Target year | Standardized using training-month mean and population standard deviation |
| Target month | Fixed sine/cosine encoding, `2π(month−1)/12` |
| Geographic positions | Fixed x/y channels in [-1,1] |
| Current-month targets | Raw record counts, unscaled |

## Setup and quick start

Run from the repository root using Python 3.12:

```bash
python -m pip install -r requirements-q1.txt
python -m examples.prepare_q1 \
  --ebird-csv /path/to/sandhill_crane.csv \
  --co2-netcdf /path/to/jma_co2_monthly_global_198501-202412_v2026.nc \
  --output-dir /path/to/prepared_q1
```

Dependencies are NumPy, pandas, SciPy, netCDF4, python-dotenv and Matplotlib.
Preparation requires no GPU and imports no neural framework.

```python
from src.q1_preprocessing import CO2Preparation

prep = CO2Preparation(
    species_name="Antigone canadensis",
    ebird_csv="/path/to/sandhill_crane.csv",
    co2_netcdf="/path/to/jma_co2_monthly_global_198501-202412_v2026.nc",
).prepare()

X_train, y_train = prep.training_set()
inputs = prep.model_inputs(prep.split["development"], layout="NCHW")
# inputs["geographic"]: [N,5,90,180]
# inputs["calendar"]:   [N,3]
```

## Data and tensor contract

- **eBird:** CSV containing scientific name, record identifier, observation count,
  latitude, longitude and observation date. Filter by scientific name and count
  valid records, including `X`; audit repeated identifiers, invalid dates and coordinates.
- **JMA:** monthly global `co2_surf` in ppm. Use the combined NetCDF and acquisition
  instructions from the project's
  [JMA release](https://github.com/TylerHBE/peregrine-falcons/releases/tag/jma-co2-2026-12-09).
- Align CO₂ using spherical-area-weighted geographic overlap on a global 2° grid.
  Use the longest continuous overlap and drop its first month for lag construction.
  Missing reporting months are not imputed as zero maps. Raw files stay unchanged.

Canonical inputs are float32 **`[N,90,180,5]`**, ordered
`[previous birds, current CO₂, zero temperature, x, y]`. Calendar inputs are a
separate float32 **`[N,3]`** array. Targets are float32 **`[N,16200]`**, with
**`pos = x * 90 + y`**. `flatten_maps` and `restore_maps` reverse that conversion.

The export includes geographic inputs, calendar inputs, targets, dates, grid lookup,
chronological splits, fitted scalers and source/audit metadata. Generated data and
checkpoints remain outside the code commit.

**Model integration:** the current repository trainer uses weekly DataFrames.
This module provides the **monthly multichannel inputs** used in our Q1 study.
It preserves preparation method names but requires a model that accepts the
geographic/calendar arrays above. See the
[full integration guide](../../docs/q1_preprocessing.md#python-api-and-model-contract).

## Validation and reproduction

The studied target period is **February 1985–December 2024**: 383 development months
through December 2016 and 96 test months from January 2017. Three expanding folds
within development select preprocessing by pooled MSE in raw record-count² units.
Fit a separate scaler for each fold with `prep.fit_scaler(fold["train"])`.
The default scaler fits all development months only; future CO₂/year values are not clipped.

The selected condition's validation MSE is **7.476056**. Its follow-up test MSE is
**206.740238**, versus persistence **428.592155**. The follow-up is exploratory because
earlier test outcomes had been inspected. This is a single-species, single-seed result;
five-species transfer remains outstanding. It does not establish a causal CO₂ effect.

Use [reference_scaler.json](reference_scaler.json) only to reproduce the studied
fitted model; fit new parameters for a different training interval or dataset.
All 479 studied samples were checked for exact agreement with the original raw and
transformed arrays. No CNN executes locally.

```bash
python -m unittest discover -s tests -p 'test_q1_preprocessing.py' -v
```

See the [full Q1 guide](../../docs/q1_preprocessing.md) for API details, audit
policies, model integration, saved parameters and interpretation of the results.
