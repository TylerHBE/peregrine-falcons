"""Keras convolutional training for weekly temperature-conditioned maps."""

from typing import Optional

import keras
from keras import layers
import numpy as np

from src.TrainingModule import TrainingModule
from src.models.q2_preprocessing import TemperaturePreparation
from src.models.q2_preprocessing.geometry import CELLS, HEIGHT, WIDTH
from src.models.q2_preprocessing.scaling import Q2Scaler


class Training(TrainingModule):
    """Train on the final expanding fold, keeping the final test period held out."""

    def __init__(
        self,
        name: str,
        prep: TemperaturePreparation,
        species_name: Optional[str] = None,
    ):
        super().__init__(name, prep, species_name)
        self.q2_prep = prep
        if not self.q2_prep.split["folds"]:
            raise ValueError("Q2 preparation must provide an expanding validation fold.")

        fold = self.q2_prep.split["folds"][-1]
        self.train_indices = np.asarray(fold["train"], dtype=np.int64)
        self.validation_indices = np.asarray(fold["validation"], dtype=np.int64)
        self.scaler: Q2Scaler = self.q2_prep.fit_scaler(self.train_indices)
        self.X_train = self.q2_prep.model_inputs(
            self.train_indices, scaler=self.scaler, layout="NHWC"
        )["geographic"]
        self.y_train = np.asarray(
            self.q2_prep.y[self.train_indices], dtype=np.float32
        )
        self.X_validation = self.q2_prep.model_inputs(
            self.validation_indices, scaler=self.scaler, layout="NHWC"
        )["geographic"]
        self.y_validation = np.asarray(
            self.q2_prep.y[self.validation_indices], dtype=np.float32
        )

    def build_model(self) -> keras.Model:
        """Build a convolutional encoder-decoder for the heatmap output."""
        geographic = layers.Input(
            shape=(HEIGHT, WIDTH, 5), name="geographic"
        )
        x = layers.Conv2D(64, 3, padding="same", activation="relu", name="encoder")(
            geographic
        )
        skip = x
        x = layers.MaxPooling2D(pool_size=2, padding="same", name="downsample")(x)
        x = layers.Conv2D(
            128, 3, padding="same", activation="relu", name="bottleneck_1"
        )(x)
        x = layers.Conv2D(
            128, 3, padding="same", activation="relu", name="bottleneck_2"
        )(x)
        x = layers.UpSampling2D(size=2, name="upsample")(x)
        x = layers.Concatenate(name="skip_connection")([x, skip])
        x = layers.Conv2D(
            64, 3, padding="same", activation="relu", name="decoder"
        )(x)
        x = layers.Conv2D(
            1, 1, activation="relu", name="nonnegative_heatmap"
        )(x)
        x = layers.Permute((2, 1, 3), name="x_major_position_order")(x)
        output = layers.Reshape((CELLS,), name="flatten_heatmap")(x)
        self.model = keras.Model(
            inputs=geographic,
            outputs=output,
            name="heat_multichannel_conv_network",
        )
        return self.model

    def train_model(
        self, verbose: bool = True, early_stopping: bool = False
    ) -> keras.Model:
        """Fit the convolutional model with expanding-fold validation."""
        self.model.compile(
            optimizer="adam",
            loss="mean_squared_error",
            metrics=[
                keras.metrics.MeanAbsoluteError(name="mae"),
                keras.metrics.RootMeanSquaredError(name="rmse"),
            ],
        )
        callbacks = []
        if early_stopping:
            callbacks.append(
                keras.callbacks.EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)
            )
        if verbose:
            callbacks.append(
                keras.callbacks.TensorBoard(log_dir=f"{self.name}_logs")
            )
        self.model.fit(
            self.X_train,
            self.y_train,
            epochs=100,
            batch_size=32,
            validation_data=(self.X_validation, self.y_validation),
            verbose=verbose,
            callbacks=callbacks,
        )
        return self.model
