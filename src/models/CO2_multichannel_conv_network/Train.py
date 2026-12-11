"""Keras training module for the weekly CO2 multichannel model."""

from typing import Optional

import keras
from keras import layers
import numpy as np

from src.TrainingModule import TrainingModule
from src.models.q1_preprocessing import CO2Preparation
from src.models.q1_preprocessing.geometry import HEIGHT, WIDTH
from src.models.q1_preprocessing.scaling import Q1Scaler


class Training(TrainingModule):
    """Train on the final expanding fold; keep the final test period untouched."""

    def __init__(
        self, name: str, prep: CO2Preparation, species_name: Optional[str] = None
    ):
        super().__init__(name, prep, species_name)
        if not self.prep.split["folds"]:
            raise ValueError("Q1 preparation must provide an expanding validation fold.")

        fold = self.prep.split["folds"][-1]
        self.train_indices = np.asarray(fold["train"], dtype=np.int64)
        self.validation_indices = np.asarray(fold["validation"], dtype=np.int64)
        self.scaler: Q1Scaler = self.prep.fit_scaler(self.train_indices)
        self.X_train = self.prep.model_inputs(
            self.train_indices, scaler=self.scaler, layout="NHWC"
        )
        self.y_train = np.asarray(self.prep.y[self.train_indices], dtype=np.float32)
        self.X_validation = self.prep.model_inputs(
            self.validation_indices, scaler=self.scaler, layout="NHWC"
        )
        self.y_validation = np.asarray(
            self.prep.y[self.validation_indices], dtype=np.float32
        )

    def build_model(self) -> keras.Model:
        """Build a CNN that learns corrections to the previous-week map."""
        geographic = layers.Input(
            shape=(HEIGHT, WIDTH, 5), name="geographic"
        )
        calendar = layers.Input(shape=(3,), name="calendar")

        calendar_map = layers.Dense(8, activation="relu", name="calendar_embedding")(
            calendar
        )
        calendar_map = layers.Reshape((1, 1, 8), name="calendar_map_seed")(
            calendar_map
        )
        calendar_map = layers.UpSampling2D(
            size=(HEIGHT, WIDTH), name="broadcast_calendar"
        )(calendar_map)

        x = layers.Concatenate(name="geographic_and_calendar")(
            [geographic, calendar_map]
        )
        x = layers.Conv2D(64, 3, padding="same", activation="relu", name="encoder")(
            x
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
        residual = layers.Conv2D(
            1,
            1,
            kernel_initializer="zeros",
            bias_initializer="zeros",
            name="heatmap_residual",
        )(x)

        baseline_kernel = np.zeros((1, 1, 5, 1), dtype=np.float32)
        baseline_kernel[0, 0, 0, 0] = 1.0
        baseline = layers.Conv2D(
            1,
            1,
            use_bias=False,
            trainable=False,
            kernel_initializer=keras.initializers.Constant(baseline_kernel),
            name="previous_week_baseline",
        )(geographic)
        x = layers.Add(name="baseline_plus_residual")([baseline, residual])
        x = layers.Activation("relu", name="nonnegative_heatmap")(x)
        x = layers.Permute((2, 1, 3), name="x_major_position_order")(x)
        output = layers.Flatten(name="flatten_heatmap")(x)

        self.model = keras.Model(
            inputs={"geographic": geographic, "calendar": calendar},
            outputs=output,
            name="co2_multichannel_conv_network",
        )
        return self.model

    def fetch_model(self) -> bool:
        """Reject checkpoints created before the persistence-residual architecture."""
        if not super().fetch_model():
            return False
        if "baseline_plus_residual" not in {
            layer.name for layer in self.model.layers
        }:
            self.model = None
            return False
        return True

    def train_model(
        self, verbose: bool = True, early_stopping: bool = False
    ) -> keras.Model:
        """Fit corrections, retaining persistence if validation does not improve."""
        self.model.compile(
            optimizer="adam",
            loss="mean_squared_error",
            metrics=[
                keras.metrics.MeanAbsoluteError(name="mae"),
                keras.metrics.RootMeanSquaredError(name="rmse"),
            ],
        )

        baseline_weights = self.model.get_weights()
        baseline_loss = self.model.evaluate(
            self.X_validation,
            self.y_validation,
            return_dict=True,
            verbose=0,
        )["loss"]

        callbacks = []
        if early_stopping:
            callbacks.append(
                keras.callbacks.EarlyStopping(
                    monitor="val_loss", patience=5, restore_best_weights=True
                )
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

        final_validation_loss = self.model.evaluate(
            self.X_validation,
            self.y_validation,
            return_dict=True,
            verbose=0,
        )["loss"]
        if final_validation_loss > baseline_loss:
            self.model.set_weights(baseline_weights)
            if verbose:
                print(
                    "Validation loss did not beat the previous-week baseline; "
                    "retaining baseline predictions."
                )
        return self.model
