from abc import ABC, abstractmethod
import os
import pandas as pd
from dotenv import load_dotenv

# Load variables from the .env file into the system environment
load_dotenv()
data = os.getenv("DATA_PATH", "src/data") 

# Preparation module base class for data preparation
class PreparationModule(ABC):

    def __init__(self, name: str, species_name: str):
        if species_name is None:
            raise ValueError("species_name must be provided for PreparationModule.")
        print(f"Initializing PreparationModule with name: {name}")
        self.name = name + "_" + species_name
        self.species_name = species_name
        self.ebird = "annas/annas_hummingbird"
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None

    def get_csv(self, name: str, sep=',', usecols=None) -> pd.DataFrame:
        """
        Load a CSV file into a pandas DataFrame.

        :param name: The name of the CSV file (without extension).
        :param sep: The separator used in the CSV file.
        :param usecols: A list of columns to include in the DataFrame.
        :return: A pandas DataFrame containing the CSV data.
        """
        print(f"Loading CSV file: {os.getcwd()}\\{data}\\{name}.csv with separator '{sep}' and columns {usecols}")
        try:
            df = pd.read_csv(f"{data}/{name}.csv", sep=sep, usecols=usecols)
            print(f"CSV file loaded successfully: {df.shape[0]} rows, {df.shape[1]} columns")
            return df
        except FileNotFoundError:
            print(f"Error: CSV file not found: {data}/{name}.csv")
            raise
        except ValueError:
            print(f"Error: Invalid parameters for reading CSV file: {data}/{name}.csv")
            print("Could be an issue with the separator or the specified columns:")
            print("\t" + str(pd.read_csv(f"{data}/{name}.csv", nrows=0).columns.tolist()))
            raise

    @abstractmethod
    def prepare(self, rerun=False) -> pd.DataFrame:
        pass

    def training_set(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Return the training set from the prepared wide DataFrame.

        :return: A pandas DataFrame containing the training set.
        """
        print(f"Returning training set.")
        if not isinstance(self.X_train, pd.DataFrame) or self.X_train.empty or self.y_train.empty:
            raise ValueError("Data has not been prepared. Call prepare() first.")
        return self.X_train, self.y_train
    
    def test_set(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Return the test set from the prepared wide DataFrame.

        :return: A pandas DataFrame containing the test set.
        """
        print(f"Returning test set.")
        if self.X_test.empty or self.y_test.empty:
            raise ValueError("Data has not been prepared. Call prepare() first.")
        return self.X_test, self.y_test

    @abstractmethod
    def tensor_to_df(self, tensor, year="", week="") -> pd.DataFrame:
        """
        Convert the output tensor to a pandas DataFrame.

        (tensor): The output tensor to be converted.
        -> return: A pandas DataFrame containing the converted data.
        """
        pass

    @abstractmethod
    def display_df(self, df: pd.DataFrame) -> str:
        """
        Display the contents of a pandas DataFrame as an html visualization.

        (df: pd.DataFrame): The pandas DataFrame to be displayed.
        -> return: An html visualization of the DataFrame.
        """
        pass