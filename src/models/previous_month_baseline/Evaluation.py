from typing import Optional

import numpy as np

from src.EvaluationModule import EvaluationModule
from src.models.past_month_conv_network.Preparation import Preparation
from .Model import previous_calendar_month_predictions


class _FixedPredictionModel:
    """Identity adapter so the deterministic forecast uses the shared evaluator."""

    def evaluate(self, predictions, targets, return_dict=True):
        predicted = np.asarray(predictions, dtype=np.float64)
        actual = np.asarray(targets, dtype=np.float64)
        if predicted.shape != actual.shape:
            raise ValueError("Baseline predictions must match target dimensions.")
        if predicted.ndim != 2 or not len(predicted):
            raise ValueError("Baseline evaluation requires nonempty 2D maps.")
        errors = predicted - actual
        metrics = {
            "loss": float(np.mean(np.square(errors))),
            "mae": float(np.mean(np.abs(errors))),
            "rmse": float(np.sqrt(np.mean(np.square(errors)))),
        }
        if return_dict:
            return metrics
        return tuple(metrics.values())

    @staticmethod
    def predict(predictions, verbose=0):
        del verbose
        return np.asarray(predictions, dtype=np.float32)


class _FixedPredictionTraining:
    def __init__(self):
        self.model = _FixedPredictionModel()

    def fetch_model(self) -> bool:
        return True

    def build_model(self):
        return self.model

    def train_save_model(self, verbose=True, early_stopping=False):
        del verbose, early_stopping
        return self.model


class Evaluation(EvaluationModule):
    """Evaluate the latest prior-calendar-month weekly map as a baseline."""

    def __init__(
        self,
        name: str = "PreviousMonthBaseline",
        species_name: Optional[str] = "Calypte anna",
    ):
        super().__init__(name, species_name)
        self.prep = Preparation(
            name="PastMonthEvaluation",
            species_name=species_name,
        )
        self.prep.prepare(rerun=False)
        _, self.targets = self.prep.test_set()
        metadata = self.prep.test_metadata()
        heatmap_columns = list(self.targets.columns)
        self.predictions = previous_calendar_month_predictions(
            self.prep.wide,
            metadata,
            heatmap_columns,
        )
        if self.predictions.shape != self.targets.shape:
            raise ValueError("Baseline predictions do not match the test targets.")
        self.training_module = _FixedPredictionTraining()

    def _get_test_set(self):
        return self.predictions, self.targets

    def test_model(
        self,
        rebuild: bool = False,
        verbose: bool = True,
        early_stopping: bool = False,
        return_df: bool = False,
        visualize: bool = False,
    ) -> None:
        if rebuild and verbose:
            print("Previous-month baseline is deterministic; no training is required.")
        super().test_model(
            rebuild=False,
            verbose=verbose,
            early_stopping=early_stopping,
            return_df=return_df,
            visualize=visualize,
        )
