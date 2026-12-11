# Peregrine Falcons

This repository contains the team’s modeling code, selected preprocessing modules,
and project website in `site/`.

## Using the models

Run `inv -l` from the repository root to see the available model commands.

## Selected weekly preprocessing

- **Q1 — CO₂:** [module and README](src/models/q1_preprocessing/README.md) prepare
  global 2° weekly eBird inputs from 2000 onward, with current-week JMA CO₂ and
  training-fitted min–max scaling. Start with `examples/prepare_q1.py` and
  `requirements-q1.txt`.
- **Q2 — Temperature:** [module and README](src/q2_weekly_preprocessing/README.md)
  prepare post-2000 weekly eBird inputs and day-weighted weekly ERA5 temperature
  on the global 2° grid. The selected recipe uses raw bird counts,
  training-fitted temperature standardization, and calendar inputs. See
  [Q2 weekly methods and historical GPU evidence](docs/q2_weekly_preprocessing.md),
  `examples/prepare_q2_weekly.py`, and `requirements-q2-weekly.txt`.
- **Q3 — Previous distribution:** [module and README](src/q3_preprocessing/README.md)
  prepare post-2000 weekly inputs with raw previous-week observation records and
  training-standardized ISO-year plus sine/cosine ISO-week features. See
  [methods and study limitations](docs/q3_preprocessing.md),
  `examples/prepare_q3.py`, and `requirements-q3.txt`.

All three selected recipes came from earlier GPU studies using a different
evaluation protocol. Their rankings have not been re-evaluated on the revised
post-2000 random 80/20 split. Large input data and GPU artifacts are kept outside
the code checkout.

## Bird data for visualizations

See the **[eBird species datasets](datasets/ebird_species/README.md)** for
downloadable CSV bundles, column definitions, extraction instructions, citation,
and Sandhill Crane verification results. The data cover American White Pelican,
Anna’s Hummingbird, Tree Swallow, Dark-eyed Junco, and a Sandhill Crane
verification dataset. Large CSVs are distributed through the linked GitHub
Release; code, documentation, checksums, and provenance are versioned here.
