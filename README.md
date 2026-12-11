# Peregrine Falcon team codebase

This repository contains code for both the models and the report website for our Data 3301 team.

## Using the models

To run the models, run "inv -l" in your command prompt in the base directory of the repository. This command will show you how to interact with the models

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
