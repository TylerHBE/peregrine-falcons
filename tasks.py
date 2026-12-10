from invoke import task
import subprocess

from src.models.time_based_deep_network.Evaluation import Evaluation as TimeBasedEvaluation
from src.models.past_month_deep_network.Evaluation import Evaluation as PastMonthEvaluation
from src.models.past_month_conv_network.Evaluation import Evaluation as ConvPastEvaluation
from src.models.CO2_multichannel_deep_network.Evaluation import Evaluation as CO2DeepEvaluationModule

models: dict = {
    "TimeBasedEvaluation": TimeBasedEvaluation,
    "PastMonthEvaluation": PastMonthEvaluation,
    "ConvPastEvaluation": ConvPastEvaluation,
    "CO2DeepEvaluationModule": CO2DeepEvaluationModule
}

@task
def eval(c, model, visualize=False):
    """
    Evaluate the model for a specific species population distribution prediction based on time.

    Args:
        c: The context object provided by Invoke.
        visualize: Generate and open test-set heatmap comparisons.
    """
    print("Running evaluation.")
    if model not in models.keys():
        print("Model must be one of the following: ", models.keys())
        raise KeyError("Incorrect model name")

    evaluation = models[model](name=model, species_name="Antigone canadensis")
    evaluation.test_model(
        rebuild=True,
        verbose=True,
        early_stopping=True,
        return_df=True,
        visualize=visualize,
    )

def run_tensorBoard():
    try:
        subprocess.Popen(
            ["tensorboard", "--logdir=./logs"],
        )

    except subprocess.CalledProcessError as e:
        print("Command failed with error:", e.stderr)
