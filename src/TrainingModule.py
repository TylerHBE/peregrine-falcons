from .PreparationModule import PreparationModule

from abc import ABC, abstractmethod
import os
import pandas as pd
import keras
from typing import Optional

# Training module base class for building and training models
class TrainingModule(ABC):

    def __init__(
        self, name: str, prep: PreparationModule, species_name: Optional[str]
    ):
        if species_name is None:
            raise ValueError("species_name must be provided for TrainingModule.")
        print(f"Initializing TrainingModule with name: {name}")
        self.name = name + "_" + species_name
        self.species_name = species_name
        self.prep: PreparationModule = prep  # Initialize prep
        self.prep.prepare(rerun=False)  # Prepare the data
        self.model: keras.Model = None  # Initialize model to None

    def fetch_model(self) -> bool:
        """
        Return the Keras model built by the `build_model` method.

        :return: A Keras model.
        """
        try:
            self.model = keras.saving.load_model(f"{self.name}_model.keras")  # Load the model from file
        except:
            self.model = None
        if self.model is not None:
            return True  # Model exists, return True
        else:
            return False  # Model does not exist, return False

    @abstractmethod
    def build_model(self) -> keras.Model:
        """
        Build and return a Keras model. This method should be implemented by subclasses.

        :return: A Keras model.
        """
        pass

    @abstractmethod
    def train_model(self, verbose: bool = True, early_stopping: bool = False) -> keras.Model:
        """
        Train the model using the training data. This method should be implemented by subclasses.

        :return: A trained Keras model.
        """
        pass

    def save_model(self) -> keras.Model:
        """
        Save the trained model to a file.

        :return: The saved Keras model.
        """
        self.model.save(f"{self.name}_model.keras")  # Save the model to file
        return self.model  # Return the saved model

    def train_save_model(self, verbose: bool = True, early_stopping: bool = False) -> keras.Model:
        """
        Train the model and save it to a file.

        :return: The trained and saved Keras model.
        """
        print("Starting model training.")
        self.train_model(verbose=verbose, early_stopping=early_stopping)  # Train the model
        return self.save_model()  # Save and return the trained model