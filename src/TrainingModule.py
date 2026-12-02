from abc import ABC, abstractmethod
import os
import pandas as pd
import keras
import PreparationModule

# Training module base class for building and training models
class TrainingModule(ABC):

    def __init__(self, name: str, prep: PreparationModule):
        print(f"Initializing TrainingModule with name: {name}")
        self.name = name
        self.prep = prep
        self.model = self.model()  # Build the model using the abstract method

    def model(self, rerun: bool = False) -> keras.Model:
        """
        Return the Keras model built by the `build_model` method.

        :return: A Keras model.
        """
        model = keras.saving.load_model(f"{self.name}_model.keras")  # Load the model from file
        if model is not None and not rerun:
            return model  # Return the loaded model if it exists and rerun is False
        return self.build_model()  # Return the model built by the abstract method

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
        self.train_model(verbose=verbose, early_stopping=early_stopping)  # Train the model
        return self.save_model()  # Save and return the trained model