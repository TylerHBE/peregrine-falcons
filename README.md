# Peregrine Falcon team codebase

This repository contains code for both the models and the report website for our Data 3301 team.

## Using the models

To run the models, run "inv -l" in your command prompt in the base directory of the repository. This command will show you how to interact with the models

## Q1 monthly CO₂ preprocessing

[Selected Q1 preprocessing](src/q1_preprocessing/README.md) provides global 2° monthly
eBird/JMA inputs: raw previous-bird counts, training-fitted min–max CO₂ and target
year/month features. Start with `examples/prepare_q1.py` and `requirements-q1.txt`.
This monthly tensor interface is separate from the current weekly DataFrame models;
the integration contract and Sandhill Crane validation results are documented.
