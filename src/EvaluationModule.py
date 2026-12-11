from .PreparationModule import PreparationModule
from .TrainingModule import TrainingModule

from abc import ABC, abstractmethod
from html import escape
import numpy as np
import os
import pandas as pd
from pathlib import Path
import keras
import webbrowser
from typing import Optional

# Evaluation module base class for building and training models
class EvaluationModule(ABC):

    @staticmethod
    def _sequential_baseline_metrics(targets) -> tuple[float, float]:
        """Compare adjacent target rows positionally, not by pandas index labels."""
        values = np.asarray(targets, dtype=np.float64)
        if values.ndim == 1:
            values = values.reshape(-1, 1)
        if values.ndim != 2:
            raise ValueError("Baseline targets must be a 1D or 2D array.")
        if len(values) < 2:
            raise ValueError("At least two test weeks are required for the baseline.")

        errors = values[:-1] - values[1:]
        return (
            float(np.sqrt(np.mean(np.square(errors)))),
            float(np.mean(np.abs(errors))),
        )

    def __init__(self, name: str, species_name: Optional[str]):
        if species_name is None:
            raise ValueError("species_name must be provided for EvaluationModule.")
        print(f"Initializing EvaluationModule with name: {name}")
        self.name = name + "_" + species_name
        self.species_name = species_name
        self.prep: PreparationModule = None  # Initialize prep to None
        self.training_module: TrainingModule = None  # Initialize training_module to None

    def test_model(
        self,
        rebuild: bool = False,
        verbose: bool = True,
        early_stopping: bool = False,
        return_df: bool = False,
        visualize: bool = False,
    ) -> None:
        """
        Test the model using the testing data.

        Print output results.
        """
        if rebuild == False:
            if self.training_module.fetch_model() == False:
                print("Model not found. Please train the model first.")
                return
        else:
            print("Building model...")
            self.training_module.build_model()
            print("built model")

            self.training_module.train_save_model(verbose=verbose, early_stopping=early_stopping)
            print("Trained model")

        # Evaluate model performance on validation data
        test_set = self._get_test_set()
        model: keras.Model = self.training_module.model
        metrics = model.evaluate(test_set[0], test_set[1], return_dict=True)
        print(
            "Test metrics: "
            + ", ".join(f"{name}={value:.4f}" for name, value in metrics.items())
        )

        # Use the preparation's aligned previous-week maps when available.
        baseline_provider = getattr(self.prep, "persistence_baseline_metrics", None)
        if callable(baseline_provider):
            baseline = baseline_provider()
            rmse = baseline["rmse"]
            mae = baseline["mae"]
        else:
            rmse, mae = self._sequential_baseline_metrics(test_set[1])

        print("Metrics of baseline (past week guess).")
        # Combine into a summary DataFrame
        metrics = pd.DataFrame({'RMSE': [rmse], 'MAE': [mae]})
        print(metrics)

        if return_df == True:
            predicted_tensors = model.predict(test_set[0])
            actual_tensors = test_set[1]

            def apply_transformation(row : pd.DataFrame, i) -> pd.DataFrame:
                rows: pd.DataFrame = self.prep.tensor_to_df(row)
                rows["index"] = i
                return rows.drop(columns=["year", "week"])

            actual = pd.DataFrame()
            if isinstance(actual_tensors, pd.DataFrame):
                actual_rows = actual_tensors.itertuples(index=False)
            else:
                actual_rows = np.asarray(actual_tensors)
            for i, row in enumerate(actual_rows):
                records = apply_transformation(row, i)
                actual = pd.concat([actual, records])
                
            predicted = pd.DataFrame()
            for i, row in enumerate(predicted_tensors):
                records = apply_transformation(row, i)
                predicted = pd.concat([predicted, records])
            
            predicted.to_csv(path_or_buf=f"{self.name}_predicted.csv")
            actual.to_csv(path_or_buf=f"{self.name}_actual.csv")

        if visualize:
            self._visualize_test_set()

    def _get_test_set(self):
        """Return the model inputs and targets used by evaluation."""
        return self.prep.test_set()

    def _visualize_test_set(self) -> None:
        """Save actual/predicted maps for every test week and open one report."""
        X_test, y_test = self._get_test_set()
        total_test_weeks = len(y_test)
        if total_test_weeks == 0:
            raise ValueError("The test set is empty; no heatmaps can be generated.")
        print(
            f"Visualization progress: 0% (0/{total_test_weeks} test weeks)",
            flush=True,
        )
        predictions = self.training_module.model.predict(X_test, verbose=0)
        if len(predictions) != len(y_test):
            raise ValueError(
                "The model prediction count does not match the test-set size."
            )

        if isinstance(y_test, pd.DataFrame):
            y_values = y_test.to_numpy()
            if isinstance(X_test, pd.DataFrame) and {"year", "week"}.issubset(X_test.columns):
                metadata = X_test.loc[y_test.index, ["year", "week"]]
            else:
                metadata_provider = getattr(self.prep, "test_metadata", None)
                if metadata_provider is None:
                    raise ValueError(
                        "Preparation must provide test metadata for heatmap visualization."
                    )
                metadata = metadata_provider().loc[y_test.index]
            metadata_rows = [metadata.loc[index] for index in y_test.index]
        else:
            y_values = np.asarray(y_test)
            if y_values.ndim == 1:
                y_values = y_values.reshape(1, -1)
            if y_values.ndim != 2:
                raise ValueError("Test targets must be a 2D array of heatmap values.")
            metadata_provider = getattr(self.prep, "test_metadata", None)
            if metadata_provider is None:
                raise ValueError(
                    "Preparation must provide test metadata for heatmap visualization."
                )
            metadata = metadata_provider()
            if len(metadata) != len(y_values):
                raise ValueError(
                    "The test metadata count does not match the test-set size."
                )
            metadata_rows = [metadata.iloc[index] for index in range(len(metadata))]

        output_dir = (
            Path.cwd()
            / "model_visualizations"
            / f"{Path(self.name).name}_test_comparison"
        )
        output_dir.mkdir(parents=True, exist_ok=True)
        comparison_sections = []
        next_progress = 10

        for row_number, actual_values in enumerate(y_values):
            year = int(metadata_rows[row_number]["year"])
            week = int(metadata_rows[row_number]["week"])
            actual_file = f"actual_{row_number:04d}_{year}_W{week:02d}.html"
            predicted_file = f"predicted_{row_number:04d}_{year}_W{week:02d}.html"
            hidden = " hidden" if row_number else ""
            aria_hidden = "true" if row_number else "false"

            actual_df = self.prep.tensor_to_df(
                actual_values, year=year, week=week
            )
            predicted_df = self.prep.tensor_to_df(
                predictions[row_number], year=year, week=week
            )
            (output_dir / actual_file).write_text(
                self.prep.display_df(actual_df), encoding="utf-8"
            )
            (output_dir / predicted_file).write_text(
                self.prep.display_df(predicted_df), encoding="utf-8"
            )

            comparison_sections.append(
                f"""
                <section class="comparison-slide" data-week="{year}-W{week:02d}"
                    aria-hidden="{aria_hidden}"{hidden}>
                    <h2 class="week-title">{year}-W{week:02d}</h2>
                    <div class="maps">
                        <article class="map-card">
                            <h3>Actual</h3>
                            <iframe src="{escape(actual_file, quote=True)}"
                                title="Actual heatmap for {year}-W{week:02d}"
                                loading="lazy"></iframe>
                        </article>
                        <article class="map-card">
                            <h3>Predicted</h3>
                            <iframe src="{escape(predicted_file, quote=True)}"
                                title="Predicted heatmap for {year}-W{week:02d}"
                                loading="lazy"></iframe>
                        </article>
                    </div>
                </section>
                """
            )

            completed = row_number + 1
            completed_percent = completed * 100 // total_test_weeks
            progress_limit = min(completed_percent // 10 * 10, 90)
            while next_progress <= progress_limit:
                print(
                    f"Visualization progress: {next_progress}% "
                    f"({completed}/{total_test_weeks} test weeks)",
                    flush=True,
                )
                next_progress += 10

        first_date = metadata.iloc[0]
        first_week = f"{int(first_date['year'])}-W{int(first_date['week']):02d}"
        report = f"""<!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>{escape(self.name)} test heatmap comparison</title>
            <style>
                :root {{
                    color-scheme: light;
                    font-family: Inter, ui-sans-serif, system-ui, -apple-system,
                        BlinkMacSystemFont, "Segoe UI", sans-serif;
                    color: #17243b;
                    background: #f3f6fb;
                }}
                * {{ box-sizing: border-box; }}
                body {{ margin: 0; }}
                .page {{ max-width: 1600px; margin: 0 auto; padding: 2rem; }}
                .page-header {{ margin-bottom: 1.5rem; }}
                .eyebrow {{
                    color: #526887;
                    font-size: 0.78rem;
                    font-weight: 700;
                    letter-spacing: 0.12em;
                    margin: 0 0 0.5rem;
                    text-transform: uppercase;
                }}
                h1 {{ font-size: clamp(1.7rem, 3vw, 2.5rem); margin: 0; }}
                .subtitle {{ color: #61718a; margin: 0.6rem 0 0; }}
                .toolbar {{
                    align-items: center;
                    backdrop-filter: blur(12px);
                    background: rgba(255, 255, 255, 0.92);
                    border: 1px solid #dfe6f0;
                    border-radius: 16px;
                    box-shadow: 0 8px 24px rgba(32, 54, 86, 0.08);
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 1.25rem;
                    padding: 0.8rem;
                    position: sticky;
                    top: 0.75rem;
                    z-index: 2;
                }}
                button {{
                    background: #24466f;
                    border: 0;
                    border-radius: 10px;
                    color: #fff;
                    cursor: pointer;
                    font: inherit;
                    font-weight: 650;
                    min-width: 130px;
                    padding: 0.75rem 1rem;
                    transition: background 150ms ease, transform 150ms ease;
                }}
                button:hover:not(:disabled) {{
                    background: #183553;
                    transform: translateY(-1px);
                }}
                button:focus-visible {{
                    outline: 3px solid #78a9e3;
                    outline-offset: 3px;
                }}
                button:disabled {{ cursor: not-allowed; opacity: 0.45; }}
                .slide-status {{ text-align: center; }}
                .slide-count {{
                    color: #61718a;
                    display: block;
                    font-size: 0.8rem;
                    font-variant-numeric: tabular-nums;
                }}
                .slide-week {{ display: block; font-size: 1.05rem; font-weight: 700; }}
                .comparison-slide[hidden] {{ display: none; }}
                .week-title {{ font-size: 1.5rem; margin: 1.5rem 0 1rem; }}
                .maps {{ display: grid; gap: 1.25rem; grid-template-columns: 1fr 1fr; }}
                .map-card {{
                    background: #fff;
                    border: 1px solid #e0e7f0;
                    border-radius: 16px;
                    box-shadow: 0 10px 30px rgba(32, 54, 86, 0.07);
                    min-width: 0;
                    overflow: hidden;
                }}
                .map-card h3 {{ font-size: 1rem; margin: 0; padding: 1rem 1.1rem 0.5rem; }}
                iframe {{
                    background: #eef2f7;
                    border: 0;
                    display: block;
                    height: min(68vh, 760px);
                    min-height: 480px;
                    width: 100%;
                }}
                @media (max-width: 800px) {{
                    .page {{ padding: 1rem; }}
                    .maps {{ grid-template-columns: 1fr; }}
                    button {{ min-width: auto; padding: 0.7rem; }}
                    .toolbar {{ gap: 0.5rem; }}
                }}
            </style>
        </head>
        <body>
            <main class="page">
                <header class="page-header">
                    <p class="eyebrow">Model evaluation</p>
                    <h1>{escape(self.name)}</h1>
                    <p class="subtitle">Actual and predicted heatmaps for each test week.</p>
                </header>
                <nav class="toolbar" aria-label="Test week navigation">
                    <button id="previous-week" type="button" aria-label="Previous test week"
                        disabled>&larr; Previous</button>
                    <div class="slide-status" aria-live="polite">
                        <span id="slide-count" class="slide-count">1 / {len(comparison_sections)}</span>
                        <span id="slide-week" class="slide-week">{first_week}</span>
                    </div>
                    <button id="next-week" type="button" aria-label="Next test week">
                        Next &rarr;</button>
                </nav>
                <!-- Keep one pair visible at a time; each map loads only as it is visited. -->
                {''.join(comparison_sections)}
            </main>
            <script>
                const slides = Array.from(
                    document.querySelectorAll(".comparison-slide")
                );
                const previousButton = document.getElementById("previous-week");
                const nextButton = document.getElementById("next-week");
                const slideCount = document.getElementById("slide-count");
                const slideWeek = document.getElementById("slide-week");
                let activeSlide = 0;

                function showSlide(index) {{
                    activeSlide = Math.max(0, Math.min(index, slides.length - 1));
                    slides.forEach((slide, slideIndex) => {{
                        const isActive = slideIndex === activeSlide;
                        slide.hidden = !isActive;
                        slide.setAttribute("aria-hidden", String(!isActive));
                    }});
                    slideCount.textContent =
                        (activeSlide + 1) + " / " + slides.length;
                    slideWeek.textContent = slides[activeSlide].dataset.week;
                    previousButton.disabled = activeSlide === 0;
                    nextButton.disabled = activeSlide === slides.length - 1;
                }}

                previousButton.addEventListener("click", () => showSlide(activeSlide - 1));
                nextButton.addEventListener("click", () => showSlide(activeSlide + 1));
                document.addEventListener("keydown", (event) => {{
                    if (event.key === "ArrowLeft") showSlide(activeSlide - 1);
                    if (event.key === "ArrowRight") showSlide(activeSlide + 1);
                }});
                showSlide(0);
            </script>
        </body>
        </html>
        """
        report_path = output_dir / "comparison.html"
        report_path.write_text(report, encoding="utf-8")
        if not webbrowser.open(report_path.resolve().as_uri()):
            raise RuntimeError(f"Could not open heatmap comparison: {report_path}")
        print(
            f"Visualization progress: 100% "
            f"({total_test_weeks}/{total_test_weeks} test weeks)",
            flush=True,
        )
