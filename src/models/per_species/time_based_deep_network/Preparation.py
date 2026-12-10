"""
    Preparation.py

    This module contains the `Preparation` class for a model that predicts a specific species
    population distribution based on time. The class inherits from the `PreparationModule`
    abstract base class-> it also adds some initial required parameters to the constructor.
"""

from ..SpeciesPreparation import SpeciesPreparation
from src.heatmap_tools import long_hashmap, generate_wide, display_map

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split

class Preparation(SpeciesPreparation):
    def __init__(self, name: str, species_name: str):
        super().__init__(name, species_name)
        self.files = {
            "wide": f"{self.name}_wide.csv",
            "coordinate": f"{self.name}_coordinate.csv",
        }
        try:
            self.wide = pd.read_csv(f"{self.files['wide']}")  # Load CSV data into DataFrame
        except FileNotFoundError:
            self.wide = pd.DataFrame()  # Initialize an empty DataFrame if the file is not found
        try:
            self.coordinate = pd.read_csv(f"{self.files['coordinate']}")  # Load CSV data into DataFrame
        except FileNotFoundError:
            self.coordinate = pd.DataFrame()  # Initialize an empty DataFrame if the file is not found

    def prepare(self, rerun=False) -> pd.DataFrame:
        """
        Prepare the data for analysis. If rerun is True, reprocess the data even if it 
        has been processed before.

        :param rerun: Boolean flag to indicate whether to reprocess the data.
        :return: A pandas DataFrame containing the prepared data.
        """
        if (
            not self.wide.empty
            and not self.coordinate.empty
            and {"year", "week"}.issubset(self.wide.columns)
            and not rerun
        ):

            input_columns = ["year","week"]

            X = self.wide[input_columns]
            y = self.wide.drop(columns=(["Unnamed: 0"] + input_columns), errors='ignore')

            self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )

            return self.wide    # Return existing data if already prepared and rerun is False
                                # Wide is the default output as coordinate is only used internally

        mandatory_columns = ['GLOBAL UNIQUE IDENTIFIER', 'SCIENTIFIC NAME', 'OBSERVATION COUNT', 'LATITUDE', 'LONGITUDE', 'OBSERVATION DATE']

        # Load and process the data here
        ebird = self.get_csv(self.ebird, sep=',', usecols=mandatory_columns)  # Load CSV data into DataFrame

        # Clean data
        ebird = ebird.dropna(subset=mandatory_columns)  # Drop rows with missing mandatory columns
        ebird['OBSERVATION DATE'] = pd.to_datetime(
            ebird['OBSERVATION DATE'], errors='coerce'
        )
        ebird = ebird.loc[
            ebird["OBSERVATION DATE"] >= pd.Timestamp("2000-01-01")
        ].copy()
        ebird['OBSERVATION COUNT'] = pd.to_numeric(
            ebird['OBSERVATION COUNT'], errors='coerce'
        ).fillna(1)
        for col in ["LATITUDE", "LONGITUDE"]:
            ebird[col] = pd.to_numeric(ebird[col], errors="coerce")

        long, coordinate = long_hashmap(self.species_name, ebird, std_dev_split=4)
        wide = generate_wide(long, coordinate)

        wide.to_csv(path_or_buf=self.files['wide'], index=False)
        coordinate.rename_axis("pos").to_csv(path_or_buf=self.files['coordinate'], index=False)

        self.wide = wide  # Store the prepared wide DataFrame
        self.coordinate = coordinate  # Store the prepared coordinate DataFrame

        input_columns = ["year","week"]
        
        X = self.wide[input_columns]
        y = self.wide.drop(columns=(["Unnamed: 0"] + input_columns), errors='ignore')
        
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        return self.wide

    def tensor_to_df(self, tensor, year="", week="") -> pd.DataFrame:
        """
        Convert the output tensor to a pandas DataFrame.

        :param tensor: The output tensor to be converted.
        :return: A pandas DataFrame containing the converted data.
        """
        if self.coordinate.empty:
            raise ValueError("Coordinate data is not available. Call prepare() first.")
        
        df = pd.DataFrame(columns=self.wide.columns).drop(columns="Unnamed: 0", errors='ignore')
        df.loc[len(df)] = np.concatenate(([year, week], tensor))

        df = df.melt(id_vars=['year', 'week'],var_name='pos', value_name='Count')
        df['pos'] = pd.to_numeric(df['pos'], errors='raise').astype('int64')
        df = df.merge(self.coordinate, on="pos")

        return df

    def display_df(self, df: pd.DataFrame) -> str:
        """
        Display the contents of a pandas DataFrame as an html visualization.

        :param df: The pandas DataFrame to be displayed.
        :return: An html visualization of the DataFrame.
        """
        if df.empty:
            raise ValueError("DataFrame is empty. Cannot display.")
        
        return display_map(df)