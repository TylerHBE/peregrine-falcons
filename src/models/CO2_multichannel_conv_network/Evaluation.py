"""Evaluation module for the weekly CO2 multichannel model."""

from pathlib import Path
from typing import Optional

import numpy as np

from src.EvaluationModule import EvaluationModule
from src.models.q1_preprocessing import CO2Preparation
from .Train import Training


class Evaluation(EvaluationModule):
    def __init__(
        self,
        name: str = "CO2_multichannel_conv_network",
        species_name: str = "Antigone canadensis",
        *,
        ebird_csv: str | Path = "./src/data/annas/annas_hummingbird.csv",
        co2_netcdf: str | Path = "./src/data/jma_co2_monthly_global_198501-202412_v2026.nc",
        cache_dir: str | Path = ".cache/q1_preprocessing",
        scaler_path: Optional[str | Path] = None,
    ):
        super().__init__(name, species_name)
        self.prep = CO2Preparation(
            name=name,
            species_name=species_name,
            ebird_csv=ebird_csv,
            co2_netcdf=co2_netcdf,
            cache_dir=cache_dir,
            scaler_path=scaler_path,
        )
        self.training_module = Training(name, self.prep, species_name)

    def _get_test_set(self):
        indices = np.asarray(self.prep.split["final_test"], dtype=np.int64)
        inputs = self.prep.model_inputs(
            indices, scaler=self.training_module.scaler, layout="NHWC"
        )
        targets = np.asarray(self.prep.y[indices], dtype=np.float32)
        return inputs, targets
