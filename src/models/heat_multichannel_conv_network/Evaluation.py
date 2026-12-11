"""Evaluation module for the weekly temperature convolutional network."""

from pathlib import Path
from typing import Optional

import numpy as np

from src.EvaluationModule import EvaluationModule
from src.models.q2_preprocessing import TemperaturePreparation
from .Train import Training


class Evaluation(EvaluationModule):
    def __init__(
        self,
        name: str = "heat_multichannel_conv_network",
        species_name: str = "Antigone canadensis",
        *,
        ebird_csv: str | Path = "./src/data/annas/annas_hummingbird.csv",
        era5_netcdf: str | Path = "./src/data/era5_t2m_monthly_global_194001-202611.nc",
        cache_dir: str | Path = ".cache/q2_preprocessing",
        scaler_path: Optional[str | Path] = None,
    ):
        super().__init__(name, species_name)
        self.q2_prep = TemperaturePreparation(
            name=name,
            species_name=species_name,
            ebird_csv=ebird_csv,
            era5_netcdf=era5_netcdf,
            cache_dir=cache_dir,
            scaler_path=scaler_path,
        )
        self.prep = self.q2_prep
        self.heat_training = Training(name, self.q2_prep, species_name)
        self.training_module = self.heat_training

    def _get_test_set(self):
        indices = np.asarray(self.q2_prep.split["final_test"], dtype=np.int64)
        inputs = self.q2_prep.model_inputs(
            indices, scaler=self.heat_training.scaler, layout="NHWC"
        )["geographic"]
        targets = np.asarray(self.q2_prep.y[indices], dtype=np.float32)
        return inputs, targets
