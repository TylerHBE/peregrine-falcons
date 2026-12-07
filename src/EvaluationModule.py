from .PreparationModule import PreparationModule
from .TrainingModule import TrainingModule

from abc import ABC, abstractmethod
import os
import pandas as pd
import keras

# Evaluation module base class for building and training models
class EvaluationModule(ABC):

    def __init__(self, name: str):
        print(f"Initializing EvaluationModule with name: {name}")
        self.name = name
        self.prep: PreparationModule = None  # Initialize prep to None
        self.training_module: TrainingModule = None  # Initialize training_module to None

    def test_model(
        self,
        rebuild: bool = False,
        verbose: bool = True,
        early_stopping: bool = False,
    ) -> None:
        """
        Test the model using the testing data.

        Print output results.
        """
        if rebuild == False:
            if self.training_module.fetch_model() == False:
                print("Model not found. Please train the model first.")
                return
        self.training_module.build_model()
        self.training_module.train_save_model(verbose=verbose, early_stopping=early_stopping)
        # Evaluate model performance on validation data
        test_set = self.prep.test_set()
        model: keras.Model = self.training_module.model
        metrics = model.evaluate(test_set[0], test_set[1], return_dict=True)
        print(
            "Test metrics: "
            + ", ".join(f"{name}={value:.4f}" for name, value in metrics.items())
        )