# Peregrine Falcon team codebase

This repository contains code for both the models and the report website for our Data 3301 team.

## Using the models

To run the models, run "inv -l" in your command prompt in the base directory of the repository. This command will show you how to interact with the models

## Q2: selected monthly temperature preprocessing

The [Q2 module and README](src/q2_preprocessing/README.md) prepare global 2° monthly
inputs: raw previous bird observation counts, training-fitted temperature min–max,
and calendar off. See [methods and verified results](docs/q2_preprocessing.md) and
`requirements-q2.txt`. This monthly NumPy interface requires a compatible model;
the existing weekly trainer remains separate. Large data and GPU artifacts are excluded.
