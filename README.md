# Peregrine Falcon team codebase

This repository contains code for both the models and the report website for our Data 3301 team.

## Using the models

To run the models, run "inv -l" in your command prompt in the base directory of the repository. This command will show you how to interact with the models

## Previous-month baseline

Run `inv eval --model=PreviousMonthBaseline --species="Calypte anna"` to score a
deterministic baseline alongside the weekly models. For each target week, it copies
the latest available weekly heatmap whose Thursday falls in the preceding calendar
month, using the `PastMonthEvaluation` test split. It does not train or save a model.

## Q1 weekly CO₂ preprocessing

[Selected Q1 preprocessing](src/models/q1_preprocessing/README.md) provides global 2°
weekly eBird inputs from 2000 onward, a reproducible random 80/20 split, and calendar
features. Each weekly CO₂ map combines post-2000 monthly JMA maps in proportion to
the number of days that each month overlaps the week. Start with
`examples/prepare_q1.py` and `requirements-q1.txt`; the multichannel model is in
`src/models/CO2_multichannel_deep_network`.


## Q3: selected weekly previous-distribution preprocessing

The [Q3 module and README](src/q3_preprocessing/README.md) prepare global 2° weekly
inputs from 2000 onward, with a reproducible random 80/20 split: raw previous-week
observation records plus training-standardized ISO year and sine/cosine ISO week.
See [methods and study limitations](docs/q3_preprocessing.md) and
`requirements-q3.txt`. Explicit NumPy/model adapters document the integration
boundary with the existing DataFrame trainer. Large data and GPU artifacts are excluded.

## Q2: selected weekly temperature preprocessing

The [Q2 weekly module and README](src/q2_weekly_preprocessing/README.md) prepare
post-2000 weekly eBird inputs and day-weighted weekly ERA5 temperature on the global
2° grid. It applies the validation-selected raw-bird / standardized-temperature /
calendar-on recipe, with a reproducible random 80/20 split. See [Q2 weekly methods
and historical GPU evidence](docs/q2_weekly_preprocessing.md) and
`requirements-q2-weekly.txt`. The historical GPU ranking used a different,
full-history chronological split; a new GPU run is needed to evaluate this revised
protocol. Large data and GPU artifacts remain excluded.
