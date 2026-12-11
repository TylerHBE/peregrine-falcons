from invoke import task
import subprocess

from src.models.time_based_deep_network.Evaluation import Evaluation as TimeBasedEvaluation
from src.models.past_month_deep_network.Evaluation import Evaluation as PastMonthEvaluation
from src.models.past_month_conv_network.Evaluation import Evaluation as ConvPastEvaluation
from src.models.CO2_multichannel_conv_network.Evaluation import Evaluation as CO2ConvEvaluationModule
from src.models.heat_multichannel_deep_network.Evaluation import Evaluation as HeatDeepEvaluation
from src.models.heat_multichannel_conv_network.Evaluation import Evaluation as HeatConvEvaluation
from src.models.previous_month_baseline.Evaluation import Evaluation as PreviousMonthBaselineEvaluation

models: dict = {
    "TimeBasedEvaluation": TimeBasedEvaluation,
    "PastMonthEvaluation": PastMonthEvaluation,
    "ConvPastEvaluation": ConvPastEvaluation,
    "CO2_multichannel_conv_network": CO2ConvEvaluationModule,
    "heat_multichannel_deep_network": HeatDeepEvaluation,
    "heat_multichannel_conv_network": HeatConvEvaluation,
    "PreviousMonthBaseline": PreviousMonthBaselineEvaluation,
}

@task
def eval(c, model, rebuild=True, verbose=True, early_stopping=True, return_df=True, visualize=False, species="Calypte anna"):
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

    evaluation = models[model](name=model, species_name=species)
    evaluation.test_model(
        rebuild=rebuild,
        verbose=verbose,
        early_stopping=early_stopping,
        return_df=return_df,
        visualize=visualize,
    )

@task
def run_tensorBoard(c):
    try:
        subprocess.Popen(
            ["tensorboard", "--logdir=./logs"],
        )

    except subprocess.CalledProcessError as e:
        print("Command failed with error:", e.stderr)
