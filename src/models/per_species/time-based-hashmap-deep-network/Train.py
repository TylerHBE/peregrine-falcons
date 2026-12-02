"""
    Train.py

    This module contains the `Training` class for a model that predicts a specific species
    population distribution based on time. The class inherits from the `SpeciesTraining` 
    abstract base class and does the actual training.
"""

import keras
from keras import layers

from src.models.per_species.SpeciesTraining import SpeciesTraining
from Preparation import Preparation

class Training(SpeciesTraining):
    def __init__(self, name: str, species_name: str):
        super().__init__(name, Preparation(name, species_name), species_name)
        self.prep.prepare()  # Prepare the data using the preparation module
        self.X_train, self.y_train = self.prep.training_set()
        self.X_test, self.y_test = self.prep.testing_set()
        self.input_columns = self.X_train.columns  # Get the input feature columns
        self.output_columns = self.y_train.columns  # Get the output target columns

    def build_model(self) -> keras.Model:
        """

        :return: A Keras model.
        """

        # Initialize a sequential model
        model = keras.Sequential([
            # Input layer: expects an array of 20 features
            layers.Input(shape=(self.input_columns.__len__(),)), 
            # Hidden layer 1: 64 neurons, ReLU activation function
            layers.Dense(64, activation="relu"), 
            # Hidden layer 2: 128 neurons, ReLU activation function
            layers.Dense(128, activation="relu"), 
            # Hidden layer 3: 256 neurons, ReLU activation function
            layers.Dense(256, activation="relu"), 
            # Output layer: 1 neuron with Sigmoid activation for binary probability (0 to 1)
            layers.Dense(self.output_columns.__len__(), activation="relu") 
        ])

        return model  # Return the constructed model

    def train_model(self, verbose: bool = True, early_stopping: bool = False) -> keras.Model:
        """
        Train the model using the training data.

        :param verbose: Boolean flag to control verbosity of training output.
            Use a TensorBoard dashboard if true, otherwise print training progress to console.
        :param early_stopping: Boolean flag to enable early stopping during training.
        :return: A trained Keras model.
        """

        # Compile the model with Adam optimizer and Mean Squared Error loss function
        self.model.compile(optimizer="adam", loss="mean_squared_error")

        # Set up early stopping if enabled
        callbacks = []
        if early_stopping:
            callbacks.append(keras.callbacks.EarlyStopping(monitor='val_loss', patience=5))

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