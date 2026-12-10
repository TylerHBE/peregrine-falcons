# Q1: weekly CO₂ preprocessing

Prepare weekly global eBird and JMA CO₂ inputs for the question:

> Predict the latitudinal and longitudinal distribution of bird population at a
> given time for a given species based on CO₂ levels.

The operational target is **reported observation records per cell**, not a census
of individual birds. eBird records are aggregated by ISO week. JMA CO₂ remains a
monthly source, so each week uses the value for the month containing that week's
Thursday; no weekly CO₂ measurements are inferred. The recipe is
**`c0-raw__c1-minmax__iso-week-calendar-on`**.

## Selected transformations

| Input | Preparation |
|---|---|
| Previous week's eBird map | Raw record counts; no log transformation |
| Current week's JMA surface CO₂ | Monthly value, min–max scaled on training weeks/cells |
| ISO target year | Standardized using training-week mean and population standard deviation |
| ISO target week | Fixed sine/cosine encoding over 53 weeks |
| Geographic positions | Fixed x/y channels in [-1,1] |
| Current-week targets | Raw record counts, unscaled |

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
from src.models.q1_preprocessing import CO2Preparation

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
  Associate each ISO week with the month containing its Thursday, use the longest
  continuous overlap, and drop its first week for lag construction. Missing reporting
  weeks are not imputed as zero maps. Raw files stay unchanged.

Canonical inputs are float32 **`[N,90,180,5]`**, ordered
`[previous birds, current CO₂, zero temperature, x, y]`. Calendar inputs are a
separate float32 **`[N,3]`** array. Targets are float32 **`[N,16200]`**, with
**`pos = x * 90 + y`**. `flatten_maps` and `restore_maps` reverse that conversion.

The export includes geographic inputs, calendar inputs, targets, dates, grid lookup,
chronological splits, fitted scalers and source/audit metadata. Generated data and
checkpoints remain outside the code commit.

**Model integration:** this module provides weekly multichannel inputs and preserves
the preparation method names. The model accepts the geographic/calendar arrays above.
See the
[full integration guide](../../docs/q1_preprocessing.md#python-api-and-model-contract).

## Validation and reproduction

The historical Sandhill Crane experiment used monthly targets. Its reported scores
below do **not** validate the weekly aggregation or the new weekly model. For the
weekly model, the final expanding fold is used for validation and the chronological
final-test period remains held out. The default preparation scaler fits development
weeks; training fits its own scaler on the selected fold's training weeks.
Future CO₂/year values are not clipped.

The legacy monthly condition's validation MSE was **7.476056**. Its follow-up test MSE was
**206.740238**, versus persistence **428.592155**. The follow-up is exploratory because
earlier test outcomes had been inspected. This is a single-species, single-seed result;
five-species transfer remains outstanding. It does not establish a causal CO₂ effect.

The [reference scaler](reference_scaler.json) is for that legacy monthly experiment
and is not compatible with the weekly scaler format. No CNN executes in this
preparation export.

```bash
python -m unittest discover -s tests -p 'test_q1_preprocessing.py' -v
```

See the [full Q1 guide](../../docs/q1_preprocessing.md) for API details, audit
policies, model integration, saved parameters and interpretation of the results.
