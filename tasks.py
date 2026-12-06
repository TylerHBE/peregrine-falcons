from invoke import task

from src.models.per_species.time_based_hashmap_deep_network.Evaluation import Evaluation

@task
def eval(c):
    """
    Evaluate the model for a specific species population distribution prediction based on time.

    Args:
        c: The context object provided by Invoke.
    """
    evaluation = Evaluation(name="PeregrineFalconModel", species_name="Antigone canadensis")
    evaluation.test_model(rebuild=True, verbose=True, early_stopping=True)