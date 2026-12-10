from invoke import task
import subprocess

from src.models.per_species.time_based_deep_network.Evaluation import Evaluation as TimeBasedEvaluation
from src.models.per_species.past_month_deep_network.Evaluation import Evaluation as PastMonthEvaluation

@task
def eval(c, visualize=False):
    """
    Evaluate the model for a specific species population distribution prediction based on time.

    Args:
        c: The context object provided by Invoke.
        visualize: Generate and open test-set heatmap comparisons.
    """
    print("Running evaluation.")
    evaluation = PastMonthEvaluation(name="prev_based_hashmap_deep_network", species_name="Antigone canadensis")
    if visualize == True:
        run_tensorBoard()
    evaluation.test_model(
        rebuild=True,
        verbose=True,
        early_stopping=True,
        return_df=True,
        visualize=visualize,
    )

def run_tensorBoard():
    try:
        result = subprocess.run(
            ["tensorboard", "--logdir=./logs"],
            capture_output=True,  # Captures stdout and stderr
            text=True,            # Returns output as a string instead of bytes
            check=True            # Raises CalledProcessError if the command fails
        )

        print("Output:", result.stdout.strip())

    except subprocess.CalledProcessError as e:
        print("Command failed with error:", e.stderr)
