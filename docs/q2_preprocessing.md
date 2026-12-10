# Selected Q2 preprocessing: Sandhill Crane

**Question:** Predict the latitudinal and longitudinal distribution of bird population at a given time for a given species based on temperature. The operational target is reported eBird observation records, not a population census.

The verified Q2 v3 study selected **`c0-raw__c2-minmax__calendar-off`** by pooled chronological validation MSE. This selection applies to the Softplus adaptation of Tyler's CNN and the Sandhill Crane dataset. Other species have not been evaluated, and earlier Q2 test inspection makes this an exploratory follow-up.

## Input and fitting contract

Use float32 geographic inputs `[N,90,180,5]` on the existing global 2° grid, ordered `[previous_birds, CO2, temperature, x, y]`. The first channel contains the previous month's raw observation-record count, including valid X reports. Count records rather than the reported number of individual birds. Drop the first aligned month to construct the lag.

CO₂ remains zero for Q2. Use current-month ERA5 2 m temperature, converted from Kelvin to Celsius and aligned by area-weighted geographic overlap. Fit temperature min–max parameters on training months and grid cells only. Leave x/y at fixed `[-1,1]` positions. Calendar is off: the optional calendar embedding is masked to zero, including its bias. Do not activate target year or seasonal features for this selected condition.

Targets remain raw current-month counts `[N,16200]`, flattened in x-major order `pos = x*90 + y`. Preserve lineage and missing-reporting-month audits. No target `log1p`, bird log transformation, bird standardization or L2 normalization is selected.

For the reference development interval, the temperature transform is:

```text
T_C = T_K - 273.15
T_scaled = (T_C - (-71.54145812988281)) / (40.787750244140625 - (-71.54145812988281))
```

These extrema come from 552 development months (March 1969–February 2015), not the test. Each validation fold used its own training extrema. Do not clip future values to `[0,1]`. Refit on the appropriate training interval when changing species, dates, or data; the reference extrema are not universal climate limits. The public `src.q2_preprocessing.TemperaturePreparation` adapter applies this selected recipe, with independent fold scalers from `fit_scaler(training_indices)`. Targets are returned separately and unchanged. See [setup and API](../src/q2_preprocessing/README.md).

## Validation, model and results

The study compared 28 bird/temperature scaling recipes with calendar off/on, for 56 conditions. Three expanding folds used 138/138, 276/138 and 414/138 train/validation months. Rank by pooled validation MSE, not test error. The latest 139 months (March 2015–September 2026) were excluded from training and selection.

The model retains Tyler's convolutional trunk, replaces terminal ReLU with Softplus, and initializes the output to the training interval's mean target count. Every fit attempts Adam 0.001, 0.0003, then 0.0001, accepting the first healthy completed attempt. Retries restart initialization, optimizer and batch order. Seed 43, batch seed 42 + fold, batch eight, float32, maximum 30 validation epochs, patience five and strict improvement are fixed.

All 224 jobs completed: 250 attempts, 26 failed attempts excluded, 20 jobs requiring retries. The selected condition completed all folds at 0.001 with best epochs 13, 12 and 20; the fixed full-development refit used their median, 13 epochs, at 0.001. Selection was frozen before test scoring; no higher-ranked refit was unavailable.

| Metric | Validation CNN | Validation persistence | Test CNN | Test persistence |
|---|---:|---:|---:|---:|
| MSE | 3.56326 | 4.26850 | 401.94661 | 489.15845 |
| RMSE | 1.88766 | 2.06603 | 20.04861 | 22.11693 |
| MAE | 0.05032 | 0.04130 | 0.83553 | 0.67078 |
| Occupied-cell MAE | 8.12928 | 7.99776 | 48.24424 | 46.99818 |
| Monthly-total MAE | 214.29960 | 223.65942 | 5649.52114 | 5095.81295 |
| Spatial total variation | 0.65521 | 0.48010 | 0.35384 | 0.25619 |

MSE improved by 16.52% on validation and 17.83% on test relative to persistence. Persistence remains better on several other metrics, including test MAE, monthly totals and spatial distribution. This is an MSE-based choice, not dominance across all objectives. A temperature ablation is needed to isolate temperature's predictive contribution, since the CNN also receives previous bird maps.

The selected model has no all-zero validation/test maps and passed the mass gate. Test predicted mass was 82.39% of observed mass. Five other conditions produced negligible test mass; the study-wide test-health flag is false for that reason. Those outcomes were reported without test-driven retraining or reselection. Passing a numerical gate is not proof of strong predictive skill.

## Evidence and reproduction

Install and run the standalone preparation example as described in [the module README](../src/q2_preprocessing/README.md). The public adapter preserves Tyler's method names and provides explicit monthly NumPy/NCHW adapters. Tyler's current trainer is weekly; this is a documented monthly model integration boundary, not a replacement weekly trainer.

The local study independently verified all 224 job statuses, checkpoint file hashes, training-only fitting, fold predictions and test prediction metrics without deserializing neural checkpoints. The saved local Q2 notebook preserves earlier experiments and adds the v3 results, matched scaling diagnostics and predefined test maps. It reads GPU exports; no CNN ran locally.

Compact evidence is included in [q2_results](q2_results/): the full validation ranking, all test scores ordered by validation rank, and the selected recipe/scaler/health summary. Large data, notebook outputs, prepared tensors, checkpoints and archives are kept outside this code commit.

The run key is `5492527653928e332e797128f1c0580376b4342f8c16fa5a9c38dbf4e4341454`; the bundle fingerprint is `0befc7b809bb13dfe1171c4eaf015e9b870c45d565c6e4f97dba1fe6b87d3da1`. These identify the exact local/GPU experiment. Cross-species transfer and temperature ablation remain untested. Q1 and Q3 are separate contributions.
