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
from warnings import simplefilter 

class Preparation(SpeciesPreparation):
    def __init__(self, name: str, species_name: str):
        super().__init__(name, species_name)
        self.files = {
            "wide": f"{self.name}_wide.csv",
            "coordinate": f"{self.name}_coordinate.csv",
            "prepared": f"{self.name}_prepared.csv",
        }
        try:
            self.wide = pd.read_csv(f"{self.files['wide']}")  # Load CSV data into DataFrame
        except FileNotFoundError:
            self.wide = pd.DataFrame()  # Initialize an empty DataFrame if the file is not found
        try:
            self.coordinate = pd.read_csv(f"{self.files['coordinate']}")  # Load CSV data into DataFrame
        except FileNotFoundError:
            self.coordinate = pd.DataFrame()  # Initialize an empty DataFrame if the file is not found
        if not self.coordinate.empty:
            self.coordinate = self._add_positions(self.coordinate)
        try:
            self.prepared = pd.read_csv(f"{self.files['prepared']}")
        except FileNotFoundError:
            self.prepared = pd.DataFrame()
        self.year_mean = None
        self.year_scale = None

    @staticmethod
    def _add_positions(coordinate: pd.DataFrame) -> pd.DataFrame:
        """Add the positional heatmap index used by the wide tensor columns."""
        coordinate = coordinate.copy()
        if "pos" not in coordinate.columns:
            coordinate.insert(0, "pos", coordinate.index)
        coordinate["pos"] = pd.to_numeric(
            coordinate["pos"], errors="raise"
        ).astype("int64")
        if coordinate["pos"].duplicated().any():
            raise ValueError("Coordinate positions must be unique.")
        return coordinate

    def _week_pairs(self) -> pd.DataFrame:
        date_columns = ["year", "week"]
        heatmap_columns = [
            column for column in self.wide.columns
            if column not in date_columns and column != "Unnamed: 0"
        ]
        if not heatmap_columns:
            raise ValueError("Wide heatmap data does not contain any position columns.")

        current = self.wide.drop(columns="Unnamed: 0", errors="ignore").copy()
        year_weeks = (
            pd.to_numeric(current["year"], errors="raise").astype(int).astype(str)
            + "-W"
            + pd.to_numeric(current["week"], errors="raise").astype(int)
            .astype(str)
            .str.zfill(2)
            + "-1"
        )
        week_keys = pd.to_datetime(
            year_weeks, format="%G-W%V-%u", errors="raise"
        ).dt.to_period("W-SUN")
        if week_keys.duplicated().any():
            raise ValueError("Wide heatmap data must contain one row per week.")

        current["_previous_week"] = week_keys - 1
        previous = current[date_columns + heatmap_columns].copy()
        previous["_week"] = week_keys
        previous = previous.rename(
            columns={column: f"p_{column}" for column in heatmap_columns}
        )

        paired = current.merge(
            previous.drop(columns=date_columns),
            left_on="_previous_week",
            right_on="_week",
            how="inner",
            validate="one_to_one",
        )
        paired = paired.drop(columns=["_previous_week", "_week"])
        input_columns = [f"p_{column}" for column in heatmap_columns]
        return paired[date_columns + input_columns + heatmap_columns]

    def _set_train_test(self, prepared: pd.DataFrame) -> None:
        date_columns = ["year", "week"]
        heatmap_columns = [
            column for column in self.wide.columns
            if column not in date_columns and column != "Unnamed: 0"
        ]
        input_columns = date_columns + [
            f"p_{column}" for column in heatmap_columns
        ]
        if prepared.empty:
            raise ValueError(
                "At least one pair of consecutive weekly heatmaps is required."
            )
        X_train, X_test, self.y_train, self.y_test = train_test_split(
            prepared[input_columns],
            prepared[heatmap_columns],
            test_size=0.2,
            random_state=42,
        )
        self.X_train = self._transform_inputs(X_train, fit=True)
        self.X_test = self._transform_inputs(X_test)

    def _transform_inputs(
        self, inputs: pd.DataFrame, fit: bool = False
    ) -> pd.DataFrame:
        years = pd.to_numeric(inputs["year"], errors="raise").astype(float)
        weeks = pd.to_numeric(inputs["week"], errors="raise").astype(float)
        if not weeks.between(1, 53).all():
            raise ValueError("Week values must be between 1 and 53.")

        if fit:
            self.year_mean = float(years.mean())
            self.year_scale = float(years.std(ddof=0))
            if not np.isfinite(self.year_scale) or self.year_scale == 0:
                self.year_scale = 1.0
        elif self.year_mean is None or self.year_scale is None:
            raise ValueError("Input scaling parameters have not been fitted.")

        transformed = pd.DataFrame(index=inputs.index)
        transformed["year_scaled"] = (years - self.year_mean) / self.year_scale
        week_radians = 2 * np.pi * weeks / 53
        transformed["week_sin"] = np.sin(week_radians)
        transformed["week_cos"] = np.cos(week_radians)

        heatmap_columns = [
            column for column in inputs.columns
            if column not in ["year", "week"]
        ]
        heatmap_values = inputs[heatmap_columns].apply(
            pd.to_numeric, errors="raise"
        )
        if (heatmap_values < 0).any().any():
            raise ValueError("Heatmap input counts cannot be negative.")
        simplefilter(action="ignore", category=pd.errors.PerformanceWarning) # The below line causes some warnings which may be safely ignored.
        transformed[heatmap_columns] = np.log1p(heatmap_values)
        return transformed

    def persistence_baseline_metrics(self) -> dict[str, float]:
        """Measure copying the previous week's heatmap on the test split."""
        if self.X_test is None or self.y_test is None:
            raise ValueError("Data has not been prepared. Call prepare() first.")

        previous_columns = [
            f"p_{column}" for column in self.y_test.columns
        ]
        predicted = np.expm1(self.X_test[previous_columns].to_numpy())
        actual = self.y_test.to_numpy()
        errors = predicted - actual
        return {
            "mae": float(np.mean(np.abs(errors))),
            "rmse": float(np.sqrt(np.mean(np.square(errors)))),
            "total_count_mae": float(
                np.mean(np.abs(predicted.sum(axis=1) - actual.sum(axis=1)))
            ),
        }

    def test_metadata(self) -> pd.DataFrame:
        """Return target ISO year/week aligned to the prepared test-set rows."""
        if self.y_test is None or self.prepared.empty:
            raise ValueError("Data has not been prepared. Call prepare() first.")
        return self.prepared.loc[self.y_test.index, ["year", "week"]]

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
            heatmap_columns = [
                column for column in self.wide.columns
                if column not in ["year", "week", "Unnamed: 0"]
            ]
            expected_columns = (
                ["year", "week"]
                + [f"p_{column}" for column in heatmap_columns]
                + heatmap_columns
            )
            if self.prepared.empty or list(self.prepared.columns) != expected_columns:
                self.prepared = self._week_pairs()
                self.prepared.to_csv(self.files["prepared"], index=False)
            self._set_train_test(self.prepared)
            return self.wide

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
        coordinate = self._add_positions(coordinate)
        coordinate.to_csv(path_or_buf=self.files['coordinate'], index=False)

        self.wide = wide  # Store the prepared wide DataFrame
        self.coordinate = coordinate  # Store the prepared coordinate DataFrame

        self.prepared = self._week_pairs()
        self.prepared.to_csv(self.files["prepared"], index=False)
        self._set_train_test(self.prepared)

        return self.wide

    def tensor_to_df(self, tensor, year="", week="") -> pd.DataFrame:
        """
        Convert a weekly output tensor to a coordinate-enriched DataFrame.

        :param tensor: The output tensor to be converted.
        :return: A pandas DataFrame containing the converted data.
        """
        if self.coordinate.empty or self.wide.empty:
            raise ValueError("Heatmap data is not available. Call prepare() first.")

        heatmap_columns = [
            column for column in self.wide.columns
            if column not in ["year", "week", "Unnamed: 0"]
        ]
        values = np.asarray(tensor).reshape(-1)
        if len(values) != len(heatmap_columns):
            raise ValueError(
                f"Expected {len(heatmap_columns)} heatmap values, got {len(values)}."
            )
        if set(self.coordinate["pos"]) != set(range(len(heatmap_columns))):
            raise ValueError(
                "Coordinate positions do not match the output heatmap positions."
            )

        df = pd.DataFrame([values], columns=heatmap_columns)
        df.insert(0, "week", week)
        df.insert(0, "year", year)
        df = df.melt(
            id_vars=["year", "week"],
            var_name="pos",
            value_name="Count",
        )
        df["pos"] = pd.to_numeric(df["pos"], errors="raise").astype("int64")
        return df.merge(self.coordinate, on="pos", validate="one_to_one")

    def display_df(self, df: pd.DataFrame) -> str:
        """
        Display the contents of a pandas DataFrame as an html visualization.

        :param df: The pandas DataFrame to be displayed.
        :return: An html visualization of the DataFrame.
        """
        if df.empty:
            raise ValueError("DataFrame is empty. Cannot display.")
        
        return display_map(df)