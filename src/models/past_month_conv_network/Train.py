"""
    Train.py

    This module contains the `Training` class for a model that predicts a specific species
    population distribution from the previous week's heatmap. The class inherits from the
    `TrainingModule` abstract base class and performs the model training.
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
        self.input_columns = self.X_train.columns
        self.output_columns = self.y_train.columns
        self.calendar_columns = ["year_scaled", "week_sin", "week_cos"]
        self.heatmap_columns = [f"p_{column}" for column in self.output_columns]
        self.num_heatmap_cells = len(self.output_columns)

        expected_input_columns = self.calendar_columns + self.heatmap_columns
        if list(self.input_columns) != expected_input_columns:
            raise ValueError(
                "Input columns must contain calendar features followed by "
                "the previous-week heatmap cells."
            )
        self.grid_shape = self._get_grid_shape()

    def _get_grid_shape(self) -> tuple[int, int]:
        """Validate positional order and return the heatmap's (rows, columns)."""
        coordinate = self.prep.coordinate.sort_values("pos")
        if len(coordinate) != self.num_heatmap_cells:
            raise ValueError(
                "Coordinate grid size does not match the heatmap feature count."
            )
        if coordinate["pos"].tolist() != list(range(self.num_heatmap_cells)):
            raise ValueError("Coordinate positions must be contiguous and zero-based.")

        x_values = sorted(coordinate["x"].unique())
        y_values = sorted(coordinate["y"].unique())
        expected_positions = [
            (x_value, y_value)
            for x_value in x_values
            for y_value in y_values
        ]
        actual_positions = list(
            coordinate[["x", "y"]].itertuples(index=False, name=None)
        )
        if actual_positions != expected_positions:
            raise ValueError(
                "Coordinate positions must form a complete x-major rectangular grid."
            )

        # Wide heatmap columns are ordered x-major, then y; transpose into
        # conventional image orientation (latitude rows, longitude columns).
        return len(y_values), len(x_values)

    def build_model(self) -> keras.Model:
        """Build a compact convolutional encoder-decoder for heatmap prediction."""
        feature_input = layers.Input(
            shape=(len(self.input_columns),),
            name="previous_heatmap_and_calendar",
        )
        feature_sequence = layers.Reshape(
            (len(self.input_columns), 1),
            name="feature_sequence",
        )(feature_input)

        # Keep calendar features in a separate branch, then broadcast them over
        # the grid so convolutional filters can condition on the target week.
        calendar = layers.Cropping1D(
            cropping=(0, self.num_heatmap_cells),
            name="calendar_features",
        )(feature_sequence)
        calendar = layers.Flatten(name="calendar_vector")(calendar)
        calendar = layers.Dense(8, activation="relu", name="calendar_embedding")(
            calendar
        )
        calendar = layers.Reshape((1, 1, 8), name="calendar_map_seed")(calendar)
        calendar = layers.UpSampling2D(
            size=self.grid_shape,
            name="broadcast_calendar_over_grid",
        )(calendar)

        heatmap = layers.Cropping1D(
            cropping=(len(self.calendar_columns), 0),
            name="previous_heatmap_features",
        )(feature_sequence)
        heatmap = layers.Reshape(
            (self.grid_shape[1], self.grid_shape[0], 1),
            name="x_major_heatmap",
        )(heatmap)
        heatmap = layers.Permute((2, 1, 3), name="latitude_longitude_orientation")(
            heatmap
        )

        x = layers.Concatenate(axis=-1, name="heatmap_with_calendar")(
            [heatmap, calendar]
        )
        x = layers.Conv2D(
            16, kernel_size=3, padding="same", activation="relu", name="encoder_conv"
        )(x)
        skip = x
        x = layers.MaxPooling2D(
            pool_size=2, padding="same", name="spatial_downsampling"
        )(x)
        x = layers.Conv2D(
            32, kernel_size=3, padding="same", activation="relu", name="bottleneck_conv_1"
        )(x)
        x = layers.Conv2D(
            32, kernel_size=3, padding="same", activation="relu", name="bottleneck_conv_2"
        )(x)
        x = layers.UpSampling2D(size=2, name="spatial_upsampling")(x)

        pooled_rows = (self.grid_shape[0] + 1) // 2
        pooled_columns = (self.grid_shape[1] + 1) // 2
        crop_rows = pooled_rows * 2 - self.grid_shape[0]
        crop_columns = pooled_columns * 2 - self.grid_shape[1]
        if crop_rows or crop_columns:
            x = layers.Cropping2D(
                cropping=((0, crop_rows), (0, crop_columns)),
                name="align_upsampled_grid",
            )(x)

        x = layers.Concatenate(axis=-1, name="skip_connection")([x, skip])
        x = layers.Conv2D(
            16, kernel_size=3, padding="same", activation="relu", name="decoder_conv"
        )(x)
        x = layers.Conv2D(
            1, kernel_size=1, activation="relu", name="nonnegative_heatmap"
        )(x)
        x = layers.Permute((2, 1, 3), name="restore_position_order")(x)
        output = layers.Flatten(name="flatten_predicted_heatmap")(x)

        self.model = keras.Model(
            inputs=feature_input,
            outputs=output,
            name="past_month_heatmap_cnn",
        )
        return self.model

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