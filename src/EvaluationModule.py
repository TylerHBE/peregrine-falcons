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
        return_df: bool = False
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

        if return_df == True:
            predicted_tensors = model.predict(test_set[0])
            actual_tensors = test_set[1]

            def apply_transformation(row : pd.DataFrame, i) -> pd.DataFrame:
                rows: pd.DataFrame = self.prep.tensor_to_df(row)
                rows["index"] = i
                return rows.drop(columns=["year", "week"])

            actual = pd.DataFrame()
            for i, row in enumerate(actual_tensors.itertuples(index=False)):
                records = apply_transformation(row, i)
                actual = pd.concat([actual, records])
                
            predicted = pd.DataFrame()
            for i, row in enumerate(predicted_tensors):
                records = apply_transformation(row, i)
                predicted = pd.concat([predicted, records])
            
            predicted.to_csv(path_or_buf=f"{self.name}_predicted.csv")
            actual.to_csv(path_or_buf=f"{self.name}_actual.csv")