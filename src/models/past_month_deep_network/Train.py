"""
    Train.py

    This module contains the `Training` class for a model that predicts a specific species
    population distribution based on time. The class inherits from the `TrainingModule` 
    abstract base class and does the actual training.
"""

from src.TrainingModule import TrainingModule
from .Preparation import Preparation

from typing import Optional
import keras
from keras import layers

class Training(TrainingModule):
    def __init__(
        self, name: str, prep: Preparation, species_name: Optional[str] = None
    ):
        super().__init__(name, prep, species_name)
        self.X_train, self.y_train = self.prep.training_set()
        self.X_test, self.y_test = self.prep.test_set()
        self.input_columns = self.X_train.columns  # Get the input feature columns
        self.output_columns = self.y_train.columns  # Get the output target columns

    def build_model(self) -> keras.Model:
        """

        :return: A Keras model.
        """

        # Initialize a sequential model
        self.model = keras.Sequential([
            layers.Input(shape=(len(self.input_columns),)),
            layers.Dense(1028, activation="relu"),
            layers.Dense(1028, activation="relu"),
            # Output layer: 1 neuron with Sigmoid activation for binary probability (0 to 1)
            layers.Dense(len(self.output_columns), activation="relu")
        ])

        return self.model  # Return the constructed model

    def train_model(self, verbose: bool = True, early_stopping: bool = False) -> keras.Model:
        """
        Train the model using the training data.

        :param verbose: Boolean flag to control verbosity of training output.
            Use a TensorBoard dashboard if true, otherwise print training progress to console.
        :param early_stopping: Boolean flag to enable early stopping during training.
        :return: A trained Keras model.
        """

        self.model.compile(
            optimizer="adam",
            loss="mean_squared_error",
            metrics=[
                keras.metrics.MeanAbsoluteError(name="mae"),
                keras.metrics.RootMeanSquaredError(name="rmse"),
            ],
        )

        baseline = self.prep.persistence_baseline_metrics()
        if verbose:
            print(
                "Previous-week baseline (test set): "
                f"MAE={baseline['mae']:.4f}, "
                f"RMSE={baseline['rmse']:.4f}, "
                f"total-count MAE={baseline['total_count_mae']:.4f}"
            )

        # Set up early stopping if enabled
        callbacks = []
        if early_stopping:
            callbacks.append(keras.callbacks.EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True))

        if verbose:
            # Set up TensorBoard callback for logging training progress
            callbacks.append(keras.callbacks.TensorBoard(log_dir=f"{self.name}_logs"))

        # Train the model on the training data, validating on the test data
        self.model.fit(
            self.X_train, 
            self.y_train, 
            epochs=100, 
            batch_size=32, 
            validation_data=(self.X_test, self.y_test), 
            verbose=verbose, 
            callbacks=callbacks
        )

        return self.model  # Return the trained model